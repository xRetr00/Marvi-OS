from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import os
import socket
import threading
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse
from uuid import uuid4

import anyio
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import Response, StreamingResponse
from livekit import api
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from . import audiocapture as audiocapture_module
from . import automations as automations_module
from . import (
    auxiliary,
    breadcrumb,
    calendarview,
    context_policy,
    continuity,
    conversation,
    delegate,
    distil,
    latency,
    localauth,
    mcp_store,
    observations,
    openai_api,
    parent,
    paths,
    reading,
    remembering,
    selfaware,
    standing,
    subagents,
    threadwatch,
    toolsearch,
    upgrade,
    voiceactivity,
    watchdog,
    worldnow,
)
from . import (
    connected as connected_accounts,
)
from . import doctor as doctor_module
from . import meetings as meetings_module
from . import plugins as plugins_module
from . import room as room_module
from . import runs as runs_module
from . import schedule as schedule_module
from . import setup as setup_module
from .account_triggers import AccountTriggerIngest
from .accounts import (
    NATIVE_MEMORY_TOOLKITS,
    PENDING_STATUSES,
    TOOLKIT_LABELS,
    ComposioAccounts,
    register_account_tools,
)
from .activity import ActivityWatch, register_activity_tools
from .announce import Announcer, announce_enabled, output_devices
from .browser import browser_enabled
from .browser_api import browser_router, register_workspace_browser_tools
from .browser_workspace import BrowserWorkspace
from .chat import Chat, ChatStore, ChatTurn, schemas_from_registry
from .clarify import register_clarify_tool
from .cognition import CognitionHarness
from .computer import ComputerUse, computer_router, register_computer_tools
from .credentials import register_secret_tool
from .curiosity import Curiosity, seed_identity
from .deliberate import deliberator_from_env
from .dictation import CHUNK_BYTES, DictationError, DictationManager
from .identity import IdentityFiles, plan_warning, register_identity_tools
from .ingest import AccountIngest
from .initiative import Initiative
from .journal import EventJournal
from .location import LocationService, location_router, register_location_tools
from .logs import available as available_logs
from .logs import configure as configure_logging
from .logs import get_logger, install_asyncio_handler, logs_dir, redactor, tail
from .mcp_bridge import McpBridge, register_mcp_tools
from .memory import MemoryStore, SecretInMemoryError, register_memory_tools
from .memory_providers import MemoryRuntime
from .mind import Mind
from .policy import InitiativeSettings
from .providers import ProviderClient, ProviderError, all_profiles
from .providers import all_profiles as provider_all
from .providers import config as provider_config
from .providers import get as provider_get
from .providers.oauth import OAuthError, broker
from .providers.usage import collect_accounts
from .room import RoomSidecar, RoomUnavailableError, register_room_tools, sleep_guard
from .runtime import (
    ANNOUNCING,
    HOLD_ANNOUNCEMENT_SECONDS,
    AnnouncementState,
    ArgumentsMutatedError,
    AuditPage,
    ComponentStatus,
    ConfirmationDecision,
    ModelSummary,
    ModeUpdate,
    ResourceMode,
    RuntimeStatus,
    RuntimeStore,
    TokenRejectedError,
)
from .screen import register_screen_tools
from .telegram import (
    TOKEN_SETTING as TELEGRAM_TOKEN,
)
from .telegram import (
    TelegramBridge,
    TelegramDelivery,
    TelegramUnavailableError,
    register_telegram_tools,
)
from .tools import InvalidArgumentsError, ToolRegistry, ToolSpec, UnknownToolError
from .web import WEB_FETCHER_SETTING, WEB_FETCHERS, WebTools, register_web_tools
from .workspace import Workspace, register_workspace_tools

# Long enough for a loopback connect, short enough that a page listing a dozen
# dead local endpoints still renders immediately.
LOCAL_PROBE_TIMEOUT = 0.4

#: Live download progress by component name, while an install is in flight.
#: Module level because the install request and the polling request are
#: different requests; it is a readout, not state anything depends on.
_install_progress: dict[str, dict[str, Any]] = {}

REPO_ROOT = Path(__file__).resolve().parents[4]


# Request bodies live at module scope, all of them.
#
# Not a style preference. This module is `from __future__ import annotations`,
# so every annotation is a string and FastAPI resolves it with the module's
# globals. A model declared inside `create_app` is not in them: the name does
# not resolve, the parameter stops looking like a body, and FastAPI falls back
# to reading it as a query parameter. The route then answers every correct
# request with 422 "field required in query".
#
# `POST /llm` and `POST /voice/transcript` were both declared in there and both
# did exactly that -- 198 rejected transcript posts in one evening, and the
# single seam every surface is supposed to reach a model through answering
# nothing at all.


class LlmTurn(BaseModel):
    messages: list[dict[str, Any]]
    #: Which job this turn is, so the right model and later the right
    #: auxiliary slot is chosen. Not a provider name: callers say what they
    #: are doing and the Gateway decides who does it.
    job: str = "main"
    surface: str = "unknown"
    max_tokens: int | None = None
    effort: str | None = None
    temperature: float | None = None
    tools: list[dict[str, Any]] | None = None


class Transcript(BaseModel):
    heard: str = ""
    spoken: str = ""


class QuestionAnswer(BaseModel):
    """Which question was answered, and with what.

    The id is optional so a surface that has lost track can still clear the
    card, and checked when it is given so a late press on a question that has
    already moved on cannot take down its replacement.
    """

    id: str = ""
    answer: str = ""


class SecretAnswer(BaseModel):
    """A credential on its way to the settings store, and nowhere else.

    Deliberately not a `RuntimeStatus` response: the runtime is polled, cached
    and rendered in several places, and a value that rode back on it would be
    in three windows before anybody noticed.
    """

    id: str = ""
    name: str
    #: Empty means the user dismissed the field. Saving nothing is a real
    #: answer -- "I would rather do this myself" -- and must not be an error.
    value: str = ""


class ProposalDecision(BaseModel):
    """Whether a skill Marvi proposed gets written."""

    accept: bool = False


class MemorySettings(BaseModel):
    """Where embeddings come from, when memory starts using them.

    `None` means leave it alone, so changing the source does not blank the
    endpoint somebody typed a moment earlier.
    """

    source: str | None = None
    model: str | None = None
    url: str | None = None
    key: str | None = None
    provider: str | None = None
    provider_url: str | None = None
    #: Whether a model reads the memories and answers, or the search results go
    #: to the caller as they are. See `reading.py`.
    reader: bool | None = None
    provider_key: str | None = None
    user_id: str | None = None
    workspace: str | None = None
    #: Whether to give memories the words they would be asked for. A model call
    #: per memory, so it is a choice rather than a default.
    rephrase: bool | None = None


class ObservedTurn(BaseModel):
    """One finished exchange, handed to the memory worker.

    Both halves, because what is worth remembering is often in neither alone:
    "yes, that one" means nothing without the question it answered.
    """

    user: str = ""
    assistant: str = ""


class LanguageUpdate(BaseModel):
    """A change to what Marvi listens for, or what she answers in.

    Optional and `None` means "leave it alone", so the two pickers on the page
    cannot overwrite each other.
    """

    understand: str | None = None
    speak: str | None = None


class WorkspaceUpdate(BaseModel):
    """A change to where the file tools may reach.

    Every field optional and `None` meaning "leave it alone", so the page can
    send one switch without having to send the whole policy back -- and so two
    panels editing different parts of it cannot overwrite each other.
    """

    root: str | None = None
    read_scope: str | None = None
    write_scope: str | None = None
    blacklist: list[str] | None = None
    #: off / masked / full. What Marvi may do with a file that holds credentials.
    secret_access: str | None = None


class LiveKitConnection(BaseModel):
    url: str
    room: str
    token: str


class ReadAloudRequest(BaseModel):
    voice: str = Field(default="", max_length=128)
    text: str = Field(min_length=1, max_length=12_000)


class VoiceSessionState(BaseModel):
    active: bool


class VoiceActivity(BaseModel):
    """One line of what the voice worker is doing. See `voiceactivity`."""

    tool: str = ""
    arguments: dict[str, Any] = Field(default_factory=dict)
    call_id: str = ""
    outcome: str = ""
    detail: str = ""
    used: int = 0
    window: int = 0
    turns: int = 0
    cleared: bool = False


class SpeechResult(BaseModel):
    played: bool = False
    cancelled: bool = False
    seconds: float = 0.0
    error: str = ""


class ToolCall(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = None


class ToolInvocation(BaseModel):
    status: Literal["executed", "confirmation_required", "denied", "failed"]
    tool: str
    token: str | None = None
    result: Any = None
    error: str | None = None
    deduplicated: bool = False
    runtime: RuntimeStatus | None = None


class ToolDescription(BaseModel):
    name: str
    description: str
    sensitive: bool
    arguments: list[str]
    optional: list[str]
    input_schema: dict[str, Any] = Field(default_factory=dict)
    #: Whether a surface should load this one up front rather than wait for
    #: `tool_search` to find it.
    core: bool = False


class ToolCatalog(BaseModel):
    tools: list[ToolDescription]


class RoomEventPage(BaseModel):
    events: list[dict[str, Any]]


class VisitPhotosSeen(BaseModel):
    photos: list[str] = Field(default_factory=list, max_length=50)


class MemoryPage(BaseModel):
    total: int
    entries: list[dict[str, Any]]
    summary: dict[str, Any]


class MemoryGraphPage(BaseModel):
    mode: Literal["tree", "contacts"]
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


class IngestResult(BaseModel):
    ingested: list[str]
    skipped: int
    errors: list[str]


class ReflectResult(BaseModel):
    considered: int
    promoted: list[str]


class ConsolidateResult(BaseModel):
    forgotten: int
    orphan_entities: int


class MemoryExport(BaseModel):
    entries: list[dict[str, Any]]


class InitiativeUpdate(BaseModel):
    # All optional: the page sends only what changed. Every one of these
    # changes how often Marvi speaks, so none of them belongs in a constant.
    paused: bool | None = None
    quiet_enabled: bool | None = None
    #: Whether repeated events are dropped for six hours. See `journal`.
    dedupe_events: bool | None = None
    quiet_start: int | None = Field(default=None, ge=0, le=23)
    quiet_end: int | None = Field(default=None, ge=0, le=23)
    cooldown_seconds: int | None = Field(default=None, ge=0, le=86_400)
    daily_token_budget: int | None = Field(default=None, ge=0)
    speak_when_away: bool | None = None


class InitiativeStatus(BaseModel):
    paused: bool
    running: bool
    pending_events: int
    last_runs: dict[str, str]
    last_errors: dict[str, str]
    settings: dict[str, Any]
    #: Why she would not speak right now, or empty if she would. The question
    #: everybody actually opens the Mind page with.
    quiet_because: str = ""
    #: What is held until it can be said. See `pending`.
    waiting: list[dict[str, Any]] = []
    #: What can put something in front of her, and whether it is doing so.
    feeders: list[dict[str, Any]] = []


class ProviderRow(BaseModel):
    name: str
    label: str
    access_path: str
    api_mode: str
    auth_type: str
    configured: bool
    base_url: str
    models: dict[str, str]
    # The variables this provider reads, so the GUI edits exactly those rather
    # than deriving names from the provider's own and getting them wrong.
    env: dict[str, str]
    limits: dict[str, Any]
    usage: dict[str, int]
    cooldown: dict[str, Any] | None
    # Sign-in state for OAuth providers; None for everything else.
    oauth: dict[str, Any] | None
    warning: str | None
    # Local providers only: is something listening on the endpoint right now?
    # None means "not probed" — a remote API is not pinged just to draw a page.
    reachable: bool | None = None


class ProviderPage(BaseModel):
    providers: list[ProviderRow]
    selected: str | None
    settings: dict[str, str]
    totals: dict[str, int]


class UsagePage(BaseModel):
    """The one public usage contract: durable Marvi work plus provider accounts."""

    totals: dict[str, int]
    providers: list[dict[str, Any]]
    #: What each model cost, most expensive first, each with its own daily
    #: breakdown. Added after a bill named a model nobody had chosen and the
    #: ledger could not say which one Marvi had used.
    models: list[dict[str, Any]]
    daily: list[dict[str, Any]]
    hourly: list[dict[str, Any]]
    account: dict[str, dict[str, Any]]
    updated_at: str | None


class UsageRecord(BaseModel):
    provider: str
    input: int = 0
    output: int = 0
    cached_input: int = 0
    reasoning: int = 0
    #: Which model answered. Optional, because an older voice worker does not
    #: send it and losing the counters over a missing label would be worse than
    #: an unattributed row.
    model: str = ""


class OAuthStart(BaseModel):
    """Where to send the user. Marvi never renders the provider's login itself."""

    url: str
    redirect_uri: str


class ProviderSettingsUpdate(BaseModel):
    # Plain environment variable names, so the GUI edits exactly what the
    # registry reads. An empty value clears the setting and disconnects.
    values: dict[str, str]


class VoiceProvider(BaseModel):
    """What the Agent worker needs to build its LLM. Loopback only."""

    provider: str
    base_url: str
    model: str
    api_key: str
    #: Provider-documented app attribution passed to the direct LiveKit call.
    #: Authentication is kept in `api_key`; this contains no credential.
    headers: dict[str, str] = Field(default_factory=dict)
    #: What the provider says this model can hold, from its own model list.
    #: Zero when it did not say. The Agent sizes a reply against this rather
    #: than letting the plugin ask for the whole context -- which is what made
    #: OpenRouter reserve credit for 65,536 tokens and refuse every turn.
    context: int = 0
    #: The upstream routing this provider was configured for on the voice job.
    #:
    #: Sent rather than invented on the far side. The Agent was hardcoding
    #: `sort: latency`, which duplicated this policy, ignored the setting the
    #: user can change, and pinned a constraint the measurements do not support.
    route: dict[str, Any] = {}


class IdentityStatus(BaseModel):
    soul: str
    user: str
    tokens: int
    budget: int
    truncated: bool
    directory: str


class IdentityUpdate(BaseModel):
    soul: str | None = None
    user: str | None = None


class ChatMessage(BaseModel):
    message: str
    # Set by the composer's picker, for this turn only. Absent means "whatever
    # is configured", which is what every other caller sends.
    provider: str | None = None
    model: str | None = None
    effort: str | None = None
    thread_id: str = "default"
    attachment_ids: list[str] = Field(default_factory=list)
    edit_message_id: int | None = None
    regenerate_message_id: int | None = None
    #: A sub-agent job this conversation handed off, now finished: the turn is
    #: Marvi reporting it, and `message` is empty.
    resume_job: str | None = None


class ChatThreadCreate(BaseModel):
    title: str = "New conversation"


class ChatThreadUpdate(BaseModel):
    title: str | None = None
    archived: bool | None = None


class ChatThreadModel(BaseModel):
    provider: str = ""
    model: str = ""
    effort: str = ""


class ChatAttachmentUpload(BaseModel):
    thread_id: str
    name: str
    media_type: str
    data: str


class ChatDictationStart(BaseModel):
    hands_free: bool = False
    language: str = "en-US"


class ChatDictationAudio(BaseModel):
    pcm16: str
    reference: str = Field(default="", max_length=174764)


class ChatReply(BaseModel):
    reply: str
    tools_used: list[str]
    # Set when a sensitive action was requested: the same token the Island and
    # the voice path resolve, so no surface has a private way to say yes.
    pending_confirmation: dict[str, Any] | None
    tokens: int
    provider: str
    error: str


class ChatHistory(BaseModel):
    messages: list[dict[str, Any]]
    available: bool
    threads: list[dict[str, Any]] = Field(default_factory=list)
    active_thread: str = "default"
    context: dict[str, Any] = Field(default_factory=dict)


class DoctorReport(BaseModel):
    findings: list[dict[str, Any]]
    summary: dict[str, int]
    healthy: bool


class HealRequest(BaseModel):
    # Automatic remedies always run. Anything that spends money, takes real
    # time, or touches another process needs this set.
    include_confirmed: bool = False


class HealResult(BaseModel):
    applied: list[dict[str, Any]]
    report: DoctorReport


class ComponentRow(BaseModel):
    name: str
    kind: str
    title: str
    why: str
    needed_for: list[str]
    bytes_total: int
    installed: bool
    detail: str
    #: Bytes fetched so far while an install is running, else None. The install
    #: endpoint blocks for as long as the download takes, so this is what the
    #: page polls to show anything at all during it.
    progress: dict[str, Any] | None = None


class SetupPage(BaseModel):
    components: list[ComponentRow]
    plan: dict[str, Any]
    install_root: str
    disk_ok: bool
    disk_detail: str


class ScheduleRow(BaseModel):
    id: int
    name: str
    action: str
    kind: str
    expression: str
    message: str
    enabled: bool
    created_at: str
    insist: bool
    mode: Literal["action", "agent"] = "action"
    prompt: str = ""
    provider: str = ""
    model: str = ""
    effort: str = ""
    tool_names: list[str] = Field(default_factory=list)
    delivery: str = "local"
    repeat_count: int | None = None
    completed_runs: int = 0
    next_run: str | None = None
    last_run: str | None = None
    last_error: str | None = None
    last_output: str | None = None
    last_provider: str | None = None
    last_model: str | None = None
    last_tokens: int = 0
    last_delivery: str | None = None


class SchedulePage(BaseModel):
    schedules: list[ScheduleRow]
    #: What a schedule may trigger, so the page can offer exactly those.
    actions: dict[str, str]
    running: bool
    tools: list[str] = Field(default_factory=list)
    delivery_targets: list[dict[str, Any]] = Field(default_factory=list)
    efforts: list[str] = Field(default_factory=list)


class NewSchedule(BaseModel):
    name: str
    when: str
    message: str = ""
    action: str = "remind"
    insist: bool = False
    mode: Literal["action", "agent"] = "action"
    prompt: str = ""
    provider: str = ""
    model: str = ""
    effort: str = ""
    tool_names: list[str] = Field(default_factory=list)
    delivery: str = "local"
    repeat_count: int | None = None


class ScheduleUpdate(BaseModel):
    updates: dict[str, Any]


class PluginRow(BaseModel):
    name: str
    title: str
    why: str
    repo: str
    ref: str
    installed: bool
    version: str
    commit: str
    tools: list[str]
    detail: str
    supported: bool
    #: Loaded and live in this Gateway, as opposed to merely present on disk.
    #: A plugin whose import failed, or one updated since the Gateway started,
    #: is installed and doing nothing.
    running: bool = True


class PluginPage(BaseModel):
    plugins: list[PluginRow]
    #: Where checkouts live and where plugin data lives, shown because a plugin
    #: is a thing on disk the user may want to look at.
    install_root: str
    data_root: str


class GpuAnswer(BaseModel):
    use_gpu: bool


class McpPrepare(BaseModel):
    name: str
    command: str
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)


class McpApprove(BaseModel):
    token: str


class SkillInstall(BaseModel):
    repo: str
    path: str


class SkillConfirm(BaseModel):
    staged: str


class SkillPin(BaseModel):
    pinned: bool


class MemoryRevision(BaseModel):
    subject: str = ""
    body: str = ""


class EntityEdit(BaseModel):
    name: str
    rename_to: str = ""
    #: True takes it out of the graph entirely, with every edge it had.
    remove: bool = False


class MemoryImport(BaseModel):
    #: Files the user chose in the native picker. Absolute paths; the renderer
    #: never reads them itself.
    paths: list[str] = []
    #: `honcho` or `mem0` to read over the network instead. Everything after
    #: the read is the same pipeline either way.
    provider: str = ""
    #: Which Honcho workspace, or which Mem0 user.
    scope: str = ""


class LogPage(BaseModel):
    subsystem: str
    lines: list[str]
    available: list[str]
    directory: str


class DecisionPage(BaseModel):
    decisions: list[dict[str, Any]]
    events: list[dict[str, Any]]


class MindResult(BaseModel):
    considered: int
    decisions: list[dict[str, Any]]
    surfaced: list[dict[str, Any]]


class AccountRow(BaseModel):
    id: str = ""
    toolkit: str
    status: str
    connected: bool
    needs_reconnect: bool
    alias: str = ""
    scope: Literal["read", "write", "admin"] = "read"
    sync_enabled: bool = True


class AccountPage(BaseModel):
    available: bool
    detail: str
    accounts: list[AccountRow]
    sync: dict[str, Any] = Field(default_factory=dict)
    triggers: dict[str, Any] = Field(default_factory=dict)


class AccountConnect(BaseModel):
    toolkit: str = Field(min_length=1, max_length=100)


class AccountConfigure(BaseModel):
    api_key: str = Field(min_length=8, max_length=500)


class AccountPolicyUpdate(BaseModel):
    scope: Literal["read", "write", "admin"] | None = None
    sync_enabled: bool | None = None


class AccountEnabledUpdate(BaseModel):
    enabled: bool


class AccountSyncRequest(BaseModel):
    toolkit: str | None = None
    connection_id: str | None = None


class ConnectorPlaces(BaseModel):
    """Which of the four places (RFC-NATIVE-CONNECTORS) this connector reaches.

    `profile` is always `False` today: there is no automatic
    personalization surface a connected account feeds. `identity.py`'s
    USER.md is user-authored, and `note_about_user` is a tool the model
    calls deliberately, not something ingest or triggers write to. Reported
    honestly rather than claimed.
    """

    tool: bool
    memory: bool
    profile: bool
    triggers: bool


class ConnectorRow(BaseModel):
    slug: str
    name: str
    status: Literal["connected", "connecting", "expired", "disconnected", "preview"]
    connection_id: str = ""
    scope: Literal["read", "write", "admin"] = "read"
    connections: int = 0
    error: str = ""
    #: How many memories this connector has produced -- shown before a
    #: disconnect so the confirmation can say how much is about to be
    #: retracted, rather than deleting silently.
    memory_items: int = 0
    places: ConnectorPlaces


class ConnectorPage(BaseModel):
    available: bool
    connectors: list[ConnectorRow]


class ConnectorScopeUpdate(BaseModel):
    scope: Literal["read", "write", "admin"]


class McpServerRow(BaseModel):
    id: str
    name: str
    status: str
    tools: int
    source: Literal["installed"] = "installed"


class McpServersPage(BaseModel):
    servers: list[McpServerRow]


class RegistryServerRow(BaseModel):
    qualified_name: str
    name: str
    description: str
    author: str = ""
    source: Literal["registry"] = "registry"


class McpRegistryPage(BaseModel):
    servers: list[RegistryServerRow]
    total_pages: int
    stale: bool = False


class McpInstall(BaseModel):
    qualified_name: str = Field(min_length=1, max_length=200)
    env: dict[str, str] = Field(default_factory=dict)


class TelegramToken(BaseModel):
    token: str = Field(min_length=1, max_length=200)


class TelegramSettings(BaseModel):
    when_away: bool | None = None
    voice_replies: bool | None = None


def livekit_is_ready(host: str = "127.0.0.1", port: int = 7880) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.05):
            return True
    except OSError:
        return False


def read_version(root: Path = REPO_ROOT) -> str:
    return (root / "VERSION").read_text(encoding="utf-8").strip()


def load_installed_plugins() -> list[plugins_module.LoadedPlugin]:
    """Import every installed plugin. A broken one is skipped, not fatal.

    A plugin failing to load is a Marvi with less in it, not a Marvi that
    cannot start — and the Doctor page is a better place to explain that than a
    Gateway which refuses to boot.
    """
    found = []
    for row in plugins_module.status(REPO_ROOT):
        if not row["installed"] or not row["supported"]:
            continue
        try:
            found.append(plugins_module.load(row["name"]))
            plugins_module.note_loaded(row["name"])
        except plugins_module.PluginError as exc:
            plugins_module.note_not_running(row["name"], str(exc)[:300])
            get_logger("plugins").error(
                "plugin failed to load",
                extra={"marvi_plugin": row["name"], "marvi_error": str(exc)[:300]},
            )
    return found


PLUGIN_UPDATE_INTERVAL_SECONDS = 30 * 60


def plugin_update_interval() -> float:
    try:
        return max(60.0, float(os.environ.get("MARVI_PLUGIN_UPDATE_INTERVAL_SECONDS", "")))
    except ValueError:
        return float(PLUGIN_UPDATE_INTERVAL_SECONDS)


#: The context blocks, least likely to change first.
#:
#: The order used to be whatever order the code happened to add to the dict,
#: and that got two things backwards at once.
#:
#: These blocks are appended after the agent's instructions, so the last one
#: sits closest to the conversation. That slot went to the skills catalogue --
#: 1,788 characters of names that do not change from one turn to the next --
#: while "what is happening right now", the block that says whether the light
#: is on, sat four places earlier in the middle, which is where long-context
#: models retrieve worst.
#:
#: It broke prompt caching in the same move. A cache hit is a matching
#: *prefix*, so a volatile block early in the list invalidates every static
#: block after it: the room light changing re-sent two kilobytes of unchanged
#: skill names and soul.
SETTLED_FIRST: tuple[str, ...] = (
    # Never change while Marvi is running.
    "skills",
    "soul",
    "situation",
    "accounts",
    # Change between sessions, or when the store moves under them.
    "user",
    "standing",
    "continuity",
    # Changes minute to minute, so it goes nearest the question.
    "world",
)


def ordered_context_blocks(blocks: dict[str, str]) -> list[str]:
    """Static first, volatile last. Empty blocks are dropped.

    A block nobody has ranked travels after the ranked ones: unranked is more
    likely to mean new and volatile than old and settled, and the cost of
    guessing wrong that way is a shorter cache prefix rather than a stale fact
    sitting where the model reads best.
    """
    ordered = [blocks[name] for name in SETTLED_FIRST if blocks.get(name)]
    ordered += [text for name, text in blocks.items() if name not in SETTLED_FIRST and text]
    return ordered


def _really_present(sidecar: Any) -> bool:
    """Whether anybody is there to hear this, from every signal that has a view.

    Falls back to the raw sensor, and then to True, because the failure that
    matters here is going silent: an assistant that says nothing because a
    sensor is down is indistinguishable from one that is broken.
    """
    from . import presence

    try:
        state = (sidecar.state() or {}).get("state") or {}
    except Exception:
        state = {}
    if state:
        with contextlib.suppress(Exception):
            # No client: a model call on every mind tick is exactly the cost
            # `presence` warns about. Without one it answers by arithmetic,
            # which is the path that decides almost every case anyway.
            return bool(presence.read(state).present)
    try:
        return bool(((sidecar.snapshot() or {}).get("presence") or {}).get("detected", True))
    except Exception:
        return True


def _room_state_now(sidecar: Any) -> dict[str, Any]:
    """The room's full state, or empty when the plugin cannot be read."""
    try:
        return dict((sidecar.state() or {}).get("state") or {})
    except Exception:
        return {}


def _room_asleep(sidecar: Any) -> bool:
    """Whether the person has put the room to sleep.

    Unknown reads as awake. The write rule in `room.read_sleep_state` fails
    closed because a wrong write turns the light on over a sleeper; here the
    wrong answer only decides between the island and the speaker, and going
    silent because the room plugin is down is the worse of the two.
    """
    from .room import _sleep_mode_on

    try:
        return _sleep_mode_on({"state": (sidecar.state() or {}).get("state") or {}})
    except Exception:
        return False


def _somewhere_else(sidecar: Any) -> bool | None:
    """Is the person away from home, as far as the room knows.

    `None` rather than a guess: told that somebody is in the room, Marvi says
    something reassuring or something alarming, and being wrong in the alarming
    direction is the one that matters.
    """
    try:
        location = ((sidecar.snapshot() or {}).get("location")) or {}
        at_home = location.get("home")
        return (not at_home) if at_home is not None else None
    except Exception:
        return None


def gateway_detail(fallback: str = "") -> str:
    """What the Gateway is doing, when that is the answer to "why is it slow".

    `Gateway unavailable` is true of a crash, a restart, a busy loop and a
    model loading, and those are four different situations for the person
    reading it. When something is dragging, say what.
    """
    from . import condition

    if busy := condition.dragging():
        return f"busy: {busy}"
    if (strain := condition.recent()) is not None:
        return strain.sentence()
    return fallback


#: How long the optional memory "reading" may take before recall answers with
#: the search alone. See `recall_memory`.
READING_BUDGET_SECONDS = 2.5

#: How long a calendar answer for the Voice page is reused. See `calendar_upcoming`.
CALENDAR_CACHE_SECONDS = 300.0


def voice_state(
    *, worker_ready: bool, detail: str, in_a_call: bool, blocked: bool = False
) -> ComponentStatus:
    """Voice, once LiveKit and the models are known to be in place.

    Its own function, at module level, because the interesting case is
    unreachable from a test otherwise: on a machine without the speech models
    installed `voice_status` answers "pending" long before it reaches here, so
    a test written against the endpoint passed whether this logic was right or
    absent entirely. It was written that way first and passed both times.

    The readiness flag answers one question -- would a *new* call be answered
    right now -- and during a call the honest answer is no: the warm process
    was taken and its replacement waits for the GPU until the call ends.
    Reporting that as the state of *voice* put

        WARMING UP  Loading the speech models

    across the top of a working conversation, for the whole five minutes of it.
    That is not a slow start being reported; it is the wrong question answered
    loudly.

    Voice demonstrably works while a session is running, so that is what is
    said. The pool's state still reaches the UI as the detail, for the one
    thing it is good for: knowing the next join will be slower.
    """
    if worker_ready:
        return ComponentStatus(state="ready", detail="LiveKit up, worker registered")
    if in_a_call:
        return ComponentStatus(
            state="ready", detail="in a call; the spare process warms up when it ends"
        )
    if blocked:
        # Something is missing or broken and waiting will not fix it. Said as
        # an error with the reason, rather than a fourth minute of WARMING UP.
        return ComponentStatus(
            state="error", detail=detail or "the voice worker could not start"
        )
    return ComponentStatus(
        state="starting", detail=detail or "the voice worker is still starting"
    )


def create_app(
    version: str | None = None,
    runtime: RuntimeStore | None = None,
    tools: ToolRegistry | None = None,
    account_service: ComposioAccounts | None = None,
    announcer_service: Announcer | None = None,
    browser_service: BrowserWorkspace | None = None,
    desktop_chat: bool = False,
) -> FastAPI:
    product_version = version or read_version()
    # Before anything opens a database or a log: move whatever is still in the
    # old space-named folder. Someone's memory and identity live in there, and
    # silently starting fresh would look exactly like data loss.
    moved = [] if desktop_chat else paths.migrate_legacy()
    # Saved GUI settings become environment variables before anything reads
    # them, so the registry still has exactly one source of truth.
    provider_config.load_into_environ()
    # Logging first, and after the settings load so the redactor already knows
    # every credential before a single line can be written.
    configure_logging()
    redactor().refresh()
    # Say once that last time ended badly, then forget it. A crash nobody is
    # told about is a pattern nobody spots.
    if moved:
        configure_logging()
        get_logger("setup").info(
            "moved %d item(s) out of the old folder",
            len(moved),
            extra={"marvi_moved": ", ".join(moved)},
        )
    # What an install from before the speech engine changed still carries: a
    # setting naming a voice that no longer exists, and two gigabytes of model
    # nothing loads. The first is rewritten, the second only reported -- see
    # `upgrade`.
    for note in upgrade.run():
        get_logger("setup").info("upgrade: %s", note)

    breadcrumb.install("gateway")
    last_crashes = breadcrumb.report_and_clear()
    provider_client = ProviderClient()
    identity = IdentityFiles()
    # Ship the default soul on first run. Seeded once and never overwritten:
    # an update that replaced the user's edited SOUL.md would be the worst
    # possible behaviour for a file describing who Marvi is.
    seed_identity(identity, REPO_ROOT)
    curiosity = Curiosity(identity=identity)
    dictation = DictationManager()
    mac_speech = None
    if desktop_chat:
        from .mac_voice import MacSpeech

        mac_speech = MacSpeech()
    chat: Chat | None = None
    runtime_store = runtime or RuntimeStore()
    # Explicit Read Aloud is available even when unprompted announcements are
    # disabled. MARVI_ANNOUNCE governs initiative, not a button the user pressed.
    one_shot = announcer_service or Announcer()
    resource_mode_lock = threading.Lock()
    resource_mode_active = False
    full_resource_mode_active = False

    def resource_state() -> dict[str, Any]:
        if focus is None:
            return {
                "low_resource": False,
                "because": "",
                "app": "",
                "by_hand": False,
                "automatic": False,
                "full_low_resource": False,
            }
        return focus.as_dict()

    def set_room_runtime_suspended(suspended: bool) -> None:
        """Stop or restore the plugin-owned Smart Room process.

        The lifecycle hook is the process-owner boundary: it stops the crash
        supervisor before terminating the runtime, so the process cannot be
        immediately respawned. A postcondition check prevents the UI from
        claiming the room and vision models are closed while the child lives.
        """
        plugin = next(
            (item for item in loaded_plugins if item.name == room_module.PLUGIN_NAME),
            None,
        )
        if plugin is None:
            return
        event = "on_gateway_stop" if suspended else "on_gateway_start"
        problems = plugins_module.fire(plugin, event)
        if problems:
            raise RuntimeError("; ".join(problems))
        manager = getattr(plugin.module, "process_manager", None)
        status = getattr(manager, "status", None)
        if suspended and callable(status):
            current = status()
            if current.get("alive"):
                raise RuntimeError(
                    f"Smart Room runtime process {current.get('pid', 'unknown')} did not stop"
                )

    def sync_resource_mode(state: dict[str, Any] | None = None) -> dict[str, Any]:
        """Apply the voice resource boundary once per low-resource transition."""
        nonlocal resource_mode_active, full_resource_mode_active
        current = state or resource_state()
        low = bool(current.get("low_resource"))
        full = bool(current.get("full_low_resource"))
        with resource_mode_lock:
            changed = low != resource_mode_active
            full_changed = full != full_resource_mode_active
            resource_mode_active = low
            full_resource_mode_active = full
        if full_changed:
            set_room_runtime_suspended(full)
            get_logger("plugins").info(
                "Smart Room %s for full low-resource mode",
                "stopped" if full else "restored",
            )
        if not changed:
            return current
        if low:
            # These are the voice processes owned by the Gateway itself. The
            # desktop independently stops LiveKit and the Agent worker.
            dictation.close()
            release = getattr(one_shot, "release", None)
            if callable(release):
                release()
            else:
                one_shot.stop()
            conversation.reset()
            get_logger("voice").info("voice disabled for low-resource mode")
        elif announce_enabled() and callable(getattr(one_shot, "warm", None)):
            threading.Thread(
                target=one_shot.warm, name="marvi-voice-rewarm", daemon=True
            ).start()
        return current

    def require_voice_available() -> None:
        state = sync_resource_mode()
        if state.get("low_resource"):
            raise HTTPException(
                status_code=503,
                detail="Voice not working in low-resource mode",
            )

    dictation.enabled = lambda: not resource_state()["low_resource"]
    if hasattr(one_shot, "enabled"):
        one_shot.enabled = lambda: announce_enabled() and not resource_state()["low_resource"]

    #: The timer that will clear a held announcement, so a second one cancels
    #: the first rather than being wiped by it a moment later.
    clearing: list[threading.Timer] = []

    def _announcing(
        on: bool,
        text: str = "",
        source: str = "marvi",
        announcement_id: str = "",
    ) -> None:
        """Publish proactive speech, then retain it without owning the phase.

        `speaking` is her half of a conversation the user started; this is the
        announcer. They used to look identical, which meant the only way to
        tell whether you had been asked something was to listen to the words.

        During playback the live phase is `announcing`. Afterward the assistant
        returns to ready while the announcement channel remains available for
        hover recall until its bounded expiry.
        """
        books.told(phase="announcing" if on else "ready")
        if on:
            while clearing:
                clearing.pop().cancel()
            now = datetime.now(UTC)
            announcement = AnnouncementState(
                id=announcement_id or uuid4().hex,
                text=text[:400] or "Marvi has something to share.",
                source=source[:80] or "marvi",
                at=now.isoformat(),
                active=True,
            )
            runtime_store.assistant = runtime_store.assistant.model_copy(
                update={
                    **ANNOUNCING,
                    "caption": announcement.text,
                    "detail": None,
                    "announcement": announcement,
                }
            )
            return

        current = runtime_store.assistant.announcement
        if current is None or (announcement_id and current.id != announcement_id):
            return

        expires = datetime.now(UTC) + timedelta(seconds=HOLD_ANNOUNCEMENT_SECONDS)
        held = current.model_copy(update={"active": False, "expires_at": expires.isoformat()})
        update: dict[str, Any] = {"announcement": held}
        if runtime_store.assistant.phase == "announcing":
            update.update({"phase": "ready", "caption": "Say Marvi", "detail": None})
        runtime_store.assistant = runtime_store.assistant.model_copy(update=update)

        def release() -> None:
            # Only clear our retained channel. A newer announcement or a live
            # voice phase is never overwritten by an older timer.
            retained = runtime_store.assistant.announcement
            if retained is not None and retained.id == held.id and not retained.active:
                runtime_store.assistant = runtime_store.assistant.model_copy(
                    update={"announcement": None}
                )

        timer = threading.Timer(HOLD_ANNOUNCEMENT_SECONDS, release)
        timer.daemon = True
        timer.start()
        clearing.append(timer)

    one_shot.on_air = _announcing

    # What she costs, and what she was doing at the time. See `accounting`:
    # every number needed to explain the game stutter existed the whole time
    # and nothing was writing any of it down.
    from .accounting import Accountant
    from .accounting import plain as _plain_reading

    books = Accountant(paths.root() / "resources.jsonl")
    # Asked at the moment of every reading, so the timer's readings carry a
    # phase too rather than the fifteen-of-twenty-seven `unknown` the first
    # live ledger recorded.
    books.reads_phase = lambda: runtime_store.assistant.phase
    books.told(moment="starting")

    sidecar: RoomSidecar | None = None
    accounts: ComposioAccounts | None = None
    memory: MemoryRuntime | None = None
    memory_summarise: Any = None
    ingest: AccountIngest | None = None
    journal: EventJournal | None = None
    initiative: Initiative | None = None
    focus: Any = None
    account_triggers: AccountTriggerIngest | None = None
    mcp: McpBridge | None = None
    loaded_plugins: list[plugins_module.LoadedPlugin] = []
    plugin_update_lock = asyncio.Lock()
    context_settings_lock = asyncio.Lock()

    def restart_plugin(name: str) -> None:
        plugin = next((item for item in loaded_plugins if item.name == name), None)
        if plugin is None:
            return
        plugins_module.fire(plugin, "on_gateway_stop")
        problems = plugins_module.fire(plugin, "on_gateway_start")
        if problems:
            get_logger("plugins").warning(
                "updated plugin restarted with hook errors",
                extra={"marvi_plugin": name, "marvi_errors": "; ".join(problems)},
            )
        plugins_module.note_loaded(name)
        get_logger("plugins").info("restarted updated plugin", extra={"marvi_plugin": name})
    #: Highest room event id already journaled. None until the first poll sets a
    #: baseline, so a restart does not replay the log into the mind.
    room_cursor: int | None = None
    scheduler: schedule_module.Scheduler | None = None
    telegram_bridge: TelegramBridge | None = None
    # None when a caller supplied its own tools -- a test, mostly. The memory
    # routes answer honestly rather than pretending, because a Gateway built
    # without the tool stack has no worker to hand a turn to.
    rememberer: remembering.Rememberer | None = None
    location_service = LocationService()
    from .jobs import JobsStore

    jobs_store = JobsStore()
    # A card that says "running" when nothing is running is the most misleading
    # thing a board can show, and a crash leaves exactly that.
    jobs_store.recover()
    rules = automations_module.Automations()
    meetings = meetings_module.Meetings()
    # Same correction, and a sharper one: a meeting that still says "recording"
    # after a restart is not recording, and leaving it saying so would make the
    # indicator a lie in the one direction that matters.
    meetings.recover()
    meetings.board = jobs_store
    if desktop_chat:
        tools = ToolRegistry()
        chat = Chat(store=ChatStore(), client=provider_client, identity=identity, text_only=True)
    if tools is not None:
        tool_registry = tools
    else:
        tool_registry = ToolRegistry()
        register_location_tools(tool_registry, location_service)
        sidecar = RoomSidecar()
        register_room_tools(tool_registry, sidecar)
        # Installed plugins, after the built-in tools: a plugin cannot replace a
        # tool Marvi already registered, only add to the set. `load` imports and
        # collects; nothing is started until the lifespan opens.
        scheduler = schedule_module.Scheduler(schedule_module.ScheduleStore())
        schedule_module.register_schedule_tools(tool_registry, scheduler)
        # Read lazily so tools registered later in startup are available to a
        # cron job without rebuilding the scheduler or maintaining a second
        # catalogue.
        scheduler.available_tools = lambda: [spec.name for spec in tool_registry]
        # Reading her own logs, and reading a skill she was told exists.
        selfaware.register_self_tools(tool_registry)
        selfaware.register_skill_tools(tool_registry)
        selfaware.register_store_tools(tool_registry)
        delegate.register_delegate_tools(tool_registry)
        loaded_plugins.extend(load_installed_plugins())
        for plugin in loaded_plugins:
            plugins_module.bridge_hooks(tool_registry, plugin)
            # The guard is Marvi's, not the plugin's. The room plugin's own
            # handlers know nothing about the sleep rule, so bridging them
            # without it would open a second path to the light that skips the
            # guard the built-in tools apply.
            plugins_module.bridge_tools(
                tool_registry,
                plugin,
                guard=sleep_guard(sidecar) if plugin.name == room_module.PLUGIN_NAME else None,
                read_only=(
                    room_module.UNCONFIRMED_PLUGIN_TOOLS
                    if plugin.name == room_module.PLUGIN_NAME
                    else frozenset()
                ),
                skip=(
                    room_module.DUPLICATE_PLUGIN_TOOLS
                    if plugin.name == room_module.PLUGIN_NAME
                    else frozenset()
                ),
            )
        accounts = account_service or ComposioAccounts()
        register_account_tools(tool_registry, accounts)
        memory = MemoryRuntime()
        # Standing facts about the user go where every prompt reads them,
        # rather than into a store that only surfaces on a matching search.
        register_identity_tools(tool_registry, identity)
        ingest = AccountIngest(accounts, memory)
        register_web_tools(tool_registry, WebTools())
        register_clarify_tool(tool_registry, runtime_store)
        register_secret_tool(tool_registry, runtime_store)
        register_screen_tools(tool_registry, provider_client)
        from .desk import register_desk_tools

        register_desk_tools(tool_registry, provider_client)
        from .imagery import register_image_tools

        register_image_tools(tool_registry, provider_client)
        from .jobs import register_job_tools
        from .sandbox import register_sandbox_tools

        register_job_tools(tool_registry, jobs_store)
        meetings_module.register_meeting_tools(tool_registry, meetings)
        register_sandbox_tools(tool_registry)
        from .trimming import register_more_tool

        register_more_tool(tool_registry)
        # Registered last so it can see everything registered before it, and
        # given the builder rather than a snapshot: plugins and MCP servers add
        # tools after this line, and a search that could not find them would be
        # worse than no search at all.
        toolsearch.register_tool_search(tool_registry, lambda: tool_catalogue())
        workspace = Workspace()
        # Registered whether or not a root is configured. They used to appear
        # only when one was, so an unset root did not produce a refusal that
        # said what to do -- it produced an assistant with no file tools, who
        # could only say she was unable to. The policy refuses by name now, and
        # names the settings page while it does it.
        register_workspace_tools(tool_registry, workspace)
        cognition = CognitionHarness(provider_client, identity=identity, tools=tool_registry)
        # Given to ingest after the fact because the harness is built later in
        # this function than the ingest is. Without it `gatekeeping` keeps
        # everything, which is the safe direction but not the useful one.
        ingest.cognition = cognition
        meetings.client = cognition
        # So a summary can say "Shereef" rather than "the user". Read once at
        # startup: it changes about as often as the person does.
        with contextlib.suppress(Exception):
            from . import voicing as _voicing

            ingest.speaking_to = _voicing.name_of(
                identity.user_path.read_text(encoding="utf-8")
            )

        def memory_summarise(groups: list[dict[str, Any]]) -> list[tuple[str, str]]:
            return distil.summarise_memories(cognition, groups)

        # `cognition` is the gate on the last unguarded door into the store:
        # the tool a model calls mid-sentence. See `gatekeeping`.
        register_memory_tools(
            tool_registry, memory, summarise=memory_summarise, cognition=cognition
        )
        # Decides what to keep from a finished turn, on a worker thread. The
        # model used to do this by hand, mid-conversation, and could only add --
        # which is how five spellings of one name ended up as five memories.
        def observe_local(user: str, assistant: str) -> None:
            # The memory worker owns this connection. Sharing the Gateway's
            # SQLite connection across its thread caused native crashes even
            # with ``check_same_thread=False``.
            own = MemoryStore(memory.local.store.path)
            try:
                remembering.extract(own, cognition, user, assistant)
            finally:
                own.close()

        memory.bind_local_observer(observe_local)
        rememberer = remembering.Rememberer(
            memory,
            cognition,
            observe_callback=memory.observe,
        )
        activity = ActivityWatch()
        if activity.available():
            register_activity_tools(tool_registry, activity)
        # Watches the foreground app: stands Marvi down off the GPU while a
        # game is running, and says so. See `focus`.
        from .focus import Focus

        focus = Focus(activity if activity.available() else None)
        journal = EventJournal()
        account_triggers = AccountTriggerIngest(accounts, memory, journal, ingest)
        from .paths import root as _state_root
        from .pending import WaitingRoom

        # On disk: the commonest reason to be holding something is that nobody
        # is home, and the second commonest is that the machine is off.
        waiting_room = WaitingRoom(_state_root() / "state" / "waiting.json")
        initiative = Initiative(
            Mind(
                journal,
                memory=memory,
                settings=InitiativeSettings.from_env(),
                deliberate=deliberator_from_env(
                    client=provider_client,
                    identity=identity,
                    tools=tool_registry,
                    harness=cognition,
                ),
                announcer=one_shot,
                identity=identity,
                # Whether they are out, so "someone is in the room" can be the
                # warning it should be rather than a pleasantry. `None` when
                # nothing knows, which keeps the pleasant reading.
                presence=lambda: _somewhere_else(sidecar) if context_policy.room_allowed("mind") else None,
            ),
            journal,
            waiting=waiting_room,
            ingest=ingest,
            memory=memory,
            memory_summarise=memory_summarise,
            # The same model the after-turn worker uses. Dreaming is the other
            # half of that job: one decides what to keep from a turn, this
            # reads across what was kept.
            auxiliary_client=cognition,
            activity=activity if activity.available() else None,
            room_state=(
                lambda: {
                    # The fused reading, not the raw mmWave bit.
                    #
                    # `presence` weighs four sources that routinely disagree --
                    # mmWave, the camera, OwnTracks and Bluetooth -- and asks a
                    # model only when they conflict. All of that was reachable
                    # at `GET /room/presence` and through a tool, and the one
                    # decision it exists for, whether Marvi should speak into
                    # the room, read `snapshot().presence.detected` instead. So
                    # OwnTracks saying the phone is at the bakery never reached
                    # the question "is anybody there to hear this".
                    "present": _really_present(sidecar),
                    "conversation_active": conversation.active(),
                    "asleep": _room_asleep(sidecar),
                    # The whole room, for the jobs that read more than these
                    # three answers. `run_quiet_feeds` reads it and found
                    # nothing here, so it returned early on every run: the
                    # phone went three days without a word and nothing said so.
                    "state": _room_state_now(sidecar),
                }
            )
            if sidecar is not None
            else None,
        )
        # Rain, snow, heat: warned about through the same mind as everything else.
        initiative.weather = location_service
        chat = Chat(
            rememberer=rememberer,
            store=ChatStore(),
            client=provider_client,
            identity=identity,
            memory=memory,
            curiosity=curiosity,
            # Their context lines reach the prompt. The room's carries what its
            # engine already knows, including its own vision block, which Marvi
            # was collecting and never reading.
            plugins=loaded_plugins,
            # `@notes.md` and `@https://...` in a typed message are read
            # through the same workspace policy and web adapter as the tools.
            workspace=workspace,
            web=WebTools(),
        )
        from .chat import register_chat_search_tool

        register_chat_search_tool(tool_registry, chat.store)
        mcp = McpBridge()
        if mcp.available():
            # Routed here rather than attached to the Agent so MCP tools
            # inherit confirmation, audit, and idempotency (ADR-016).
            register_mcp_tools(tool_registry, mcp)

    # The native browser is a supervised descendant of Gateway. Keep its
    # explicit owner for graceful profile flush before Electron's tree cleanup.
    browser_holder = [browser_service]
    computer_service = ComputerUse(provider_client)
    register_computer_tools(tool_registry, computer_service)

    from .alarms import Alarms

    alarm_bell = Alarms(one_shot)

    # Questions Marvi puts on screen, and the follow-up when nobody answers.
    from . import inline_ask
    from .asking import Asking, asking_router, register_asking_tools

    asking_store = Asking()
    register_asking_tools(tool_registry, asking_store)

    def _file_curiosity_answer(one: Any) -> None:
        """An answer to one of Marvi's own questions goes into USER.md."""
        from .asking import ANSWERED, DECLINED
        from .curiosity import GAPS, Curiosity

        if one.about not in {gap.key for gap in GAPS} or one.state not in (ANSWERED, DECLINED):
            return
        wondering = Curiosity()
        try:
            if one.state == ANSWERED and one.answer:
                wondering.learn(one.about, one.answer)
            elif one.state == DECLINED:
                wondering.decline(one.about)
        finally:
            wondering.close()

    asking_store.on_settled = _file_curiosity_answer
    if initiative is not None:
        initiative.mind.asker = lambda question, event: bool(
            asking_store.ask(
                question,
                about=str((event.get("payload") or {}).get("key") or ""),
                placeholder=str((event.get("payload") or {}).get("placeholder") or ""),
            )
        )
    browser_lock = threading.Lock()

    def get_browser() -> BrowserWorkspace:
        with browser_lock:
            if browser_holder[0] is None:
                browser_holder[0] = BrowserWorkspace(workspace=Workspace())
            return browser_holder[0]

    if not desktop_chat and (browser_enabled() or browser_service is not None):
        register_workspace_browser_tools(tool_registry, get_browser, provider_client)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if desktop_chat:
            parent.watch()
            try:
                yield
            finally:
                dictation.close()
                if mac_speech:
                    mac_speech.stop()
            return
        # The background mind starts with the Gateway and stops with it, so a
        # restart never leaves an orphaned scheduler ticking.
        # asyncio reports unretrieved task exceptions to a stderr nobody reads.
        install_asyncio_handler(asyncio.get_running_loop())
        # Notice when the loop stops answering, whatever the cause.
        #
        # This is the general answer to "everything shows as Gateway
        # unavailable": nothing had to be predicted or wrapped for ten seconds
        # of embedding load to be reported as ten seconds of blocked loop. See
        # `watchdog`.
        stop_watching = asyncio.Event()
        watching = asyncio.create_task(watchdog.watch_the_loop(stop_watching))
        # Load the embedding model now, while nothing is waiting on it. It was
        # already warmed on a thread, but only once something first *asked* for
        # memory -- which is the first turn of a call, which is why the loop
        # was blocked for 11.7s in the middle of answering /voice/activity.
        # Started here, the twelve seconds happen against an idle Gateway.
        from . import embedding

        if embedding.source() == embedding.LOCAL:
            embedding.shared()
        # And the voice, for the same reason and a worse symptom: the first
        # announcement after a start cost 140 seconds of CPU loading a 438MB
        # model, and the first thing worth announcing turned out to be that a
        # game had begun. See `Announcer.warm`.
        if announce_enabled():
            threading.Thread(
                target=one_shot.warm, name="marvi-voice-warm", daemon=True
            ).start()
        # Die when the desktop does, however it goes. A clean quit already
        # stops us; what leaves a Gateway holding port 8765 overnight is the
        # desktop being killed, and then nothing runs the code that would have
        # stopped anything.
        parent.watch()
        books.told(moment="")
        if initiative is not None:
            initiative.focus = focus
            initiative.books = books
            # A provider going quiet is something Marvi should say, not
            # something to find in a log afterwards. `system:model_resting` is
            # in `policy.MUST_BE_SAID`, so deliberation cannot talk her out
            # of it. See `providers.client.stand_down`.
            if journal is not None:

                def _say_resting(sentence: str, seconds: float) -> None:
                    journal.append(
                        "system",
                        "model_resting",
                        sentence,
                        {"seconds": round(seconds)},
                        trusted=True,
                        # Each outage is its own news, and the sentence is the
                        # same one every time.
                        dedupe=False,
                    )

                from .providers import client as provider_module

                provider_module.on_cooldown = _say_resting
            if sidecar is not None:
                room = sidecar
                initiative.pace_the_room = lambda easy: room.call(
                    "set_low_power", {"low_power": bool(easy)}
                )
            initiative.start()
        if context_policy.event_allowed("accounts") and account_triggers is not None and accounts is not None and accounts.available():
            account_triggers.start()
        if scheduler is not None:
            # The journal and initiative are wired in here rather than at
            # construction, because the tools are registered before either
            # exists and a reminder needs the journal to fire into.
            scheduler.journal = journal
            scheduler.initiative = initiative
            scheduler.start()
        if telegram_bridge is not None:
            # Connects in the background; an offline network or a missing token
            # is a status on the Channels page, never a slower start.
            await telegram_bridge.start()
        if memory is not None:
            # Off the request path and off the event loop. Nothing waits for
            # it: a recall that arrives before this finishes still works, it
            # just pays the load itself, which is what happened on every first
            # turn until now.
            async def warm_memory() -> None:
                import contextlib

                with contextlib.suppress(Exception):
                    if await anyio.to_thread.run_sync(memory.warm):
                        get_logger("gateway").info("memory embeddings warmed")

            asyncio.get_running_loop().create_task(warm_memory())

        # A plugin's backend is a child process it starts itself, on a worker
        # thread because starting one is blocking work and the event loop is
        # serving the health endpoint the shell polls every two seconds.
        for plugin in loaded_plugins:
            await anyio.to_thread.run_sync(
                lambda p=plugin: plugins_module.fire(p, "on_gateway_start")
            )

        async def update_plugins() -> None:
            """Keep installed trusted plugins current without touching Marvi itself."""
            while True:
                for source in plugins_module.sources(REPO_ROOT):
                    if not source.trusted or not plugins_module.installed(source.name):
                        continue
                    try:
                        async with plugin_update_lock:
                            await anyio.to_thread.run_sync(
                                lambda s=source: plugins_module.update(
                                    s.name,
                                    REPO_ROOT,
                                    on_updated=lambda: restart_plugin(s.name),
                                )
                            )
                    except Exception as exc:
                        get_logger("plugins").warning(
                            "automatic plugin update failed",
                            extra={"marvi_plugin": source.name, "marvi_error": str(exc)[:300]},
                        )
                await asyncio.sleep(plugin_update_interval())

        plugin_updates = asyncio.create_task(update_plugins())
        try:
            yield
        finally:
            plugin_updates.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await plugin_updates
            # Before anything is torn down, so the last line in the ledger says
            # what she was holding when she went -- which is the line somebody
            # goes looking for after a machine locks up.
            with contextlib.suppress(Exception):
                books.told(moment="closing")
            # The loop watcher first: it is the one thing that would otherwise
            # go on logging about a Gateway that is already shutting down.
            stop_watching.set()
            with contextlib.suppress(Exception):
                await watching
            dictation.close()
            one_shot.close()
            conversation.reset()
            if browser_holder[0] is not None:
                await anyio.to_thread.run_sync(browser_holder[0].close)
            await anyio.to_thread.run_sync(computer_service.close)
            if initiative is not None:
                initiative.stop()
            if account_triggers is not None:
                account_triggers.stop()
            if scheduler is not None:
                scheduler.stop()
            if telegram_bridge is not None:
                with contextlib.suppress(Exception):
                    await telegram_bridge.stop()
            # Stopped in reverse, and never allowed to raise: a plugin that
            # cannot shut down cleanly must not leave the rest of the shutdown
            # undone, or its child process outlives the Gateway and holds the
            # port the next one needs.
            for plugin in reversed(loaded_plugins):
                plugins_module.fire(plugin, "on_gateway_stop")

    app = FastAPI(
        title="Marvi Gateway",
        version=product_version,
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.include_router(browser_router(get_browser, runtime_store.audit,
        lambda: register_workspace_browser_tools(tool_registry, get_browser, provider_client)))
    app.include_router(computer_router(computer_service, runtime_store.audit))
    app.include_router(asking_router(asking_store, runtime_store.audit))
    app.include_router(inline_ask.inline_router(inline_ask.ASKS))
    app.include_router(location_router(location_service, runtime_store.audit))
    # Reachable from outside, so a proposal can be placed and settled without a
    # model in the loop -- and so a test of what happens to a proposal tests
    # that, rather than the extraction that produced it.
    # Every request, timed. No endpoint had to be nominated in advance: the
    # slow one never is.
    watchdog.slow_requests(app)

    app.state.rememberer = rememberer
    app.state.location = location_service
    # Published for the same reason, and to let a test check that the scheduler
    # was handed a client it can actually call. That was wrong for the whole
    # first day the after-turn worker existed.
    app.state.initiative = initiative if tools is None else None
    app.state.focus = focus

    def accounts_status() -> ComponentStatus:
        if accounts is None or not accounts.available():
            return ComponentStatus(state="pending", detail="no Composio API key configured")
        try:
            rows = accounts.cached_connections()
        except Exception as exc:
            return ComponentStatus(state="error", detail=str(exc)[:120])
        live = sum(1 for row in rows if row["connected"])
        stale = sum(1 for row in rows if row["needs_reconnect"])
        if not rows:
            return ComponentStatus(state="pending", detail="no accounts connected")
        detail = f"{live} connected" + (f", {stale} need reconnect" if stale else "")
        return ComponentStatus(state="ready" if live else "error", detail=detail)

    def room_status() -> ComponentStatus:
        if resource_state().get("full_low_resource"):
            return ComponentStatus(
                state="offline",
                detail="Smart Room closed by full low-resource mode",
            )
        if sidecar is None:
            return ComponentStatus(state="offline", detail="sidecar not connected")
        state, detail = sidecar.status()
        # The sidecar is started by the room plugin's `on_gateway_start`, so a
        # plugin that never loaded means a sidecar that was never asked to run.
        # "sidecar not connected" is true and useless in that case; the reason
        # is one level up and the user can act on it.
        if state == "offline" and (why := plugins_module.not_running(room_module.PLUGIN_NAME)):
            return ComponentStatus(state="offline", detail=why)
        # A supervisor that died takes the room with it, quietly.
        #
        # The plugin's crash monitor is the only thing that restarts the room
        # runtime, and its liveness check ends in `sock.recv` -- which raises
        # when the runtime restarts, and which the plugin catches around the
        # restart but not around the check. It died twice; the Gateway stayed
        # up; this endpoint went on saying the room was fine. The next thing
        # to go wrong would have been a light that does not come on, with
        # nothing anywhere connecting the two.
        if gone := [name for name in threadwatch.degraded() if name.startswith("smart_room")]:
            return ComponentStatus(
                state="error",
                detail=f"the room supervisor stopped ({gone[0]}); restart Marvi",
            )
        return ComponentStatus(state=state, detail=detail)  # type: ignore[arg-type]

    def vision_status() -> ComponentStatus:
        """Report the camera state published by the Smart Room sidecar."""
        if resource_state().get("full_low_resource"):
            return ComponentStatus(
                state="offline",
                detail="Vision closed by full low-resource mode",
            )
        if sidecar is None:
            return ComponentStatus(state="offline", detail="Smart Room sidecar not connected")
        snapshot = sidecar.snapshot() or {}
        vision_state = snapshot.get("vision") or {}
        if not vision_state.get("enabled"):
            return ComponentStatus(state="pending", detail="enable Smart Room vision")
        if vision_state.get("error") and not vision_state.get("camera_open"):
            return ComponentStatus(state="error", detail=str(vision_state["error"])[:120])
        if vision_state.get("camera_open") and not vision_state.get("stale", True):
            count = int(vision_state.get("person_count") or 0)
            owner = "owner visible" if vision_state.get("owner_visible") else "owner not visible"
            return ComponentStatus(
                state="ready",
                detail=f"Smart Room camera online, {count} visible, {owner}",
            )
        if vision_state.get("running"):
            return ComponentStatus(state="starting", detail="Smart Room camera connecting")
        return ComponentStatus(state="pending", detail="Smart Room vision is not running")

    def overall_state(components: dict[str, ComponentStatus]) -> str:
        """The single light the shell waits on.

        This used to be hardcoded to "starting", so the connecting overlay
        waited for a `ready` that could never arrive and the app hung on the
        connecting page forever — in packaged builds and in dev alike.
        """
        if components["gateway"].state != "ready":
            return "starting"
        # Optional subsystems are allowed to be absent; the Gateway being up is
        # what "ready" means. Anything erroring downgrades to degraded so the
        # status bar can say so without blocking the app.
        if any(c.state == "error" for c in components.values()):
            return "degraded"
        return "ready"

    def voice_status(livekit_ready: bool) -> ComponentStatus:
        """Whether a voice session could actually happen, and if not, why.

        This was pinned at `starting` with the detail "native streaming worker
        available" — permanently, whatever the truth was. A status that never
        changes is not a status, and it was the source of the meaningless
        `VOICE STARTING` in the status bar.

        The Gateway cannot see the agent worker directly, so it reports the two
        things it *can* check, and says which one is missing rather than
        implying it knows more than it does.
        """
        if resource_state()["low_resource"]:
            return ComponentStatus(
                state="offline", detail="Voice not working in low-resource mode"
            )
        if not livekit_ready:
            return ComponentStatus(state="pending", detail="no LiveKit server to carry the session")
        missing = [
            component.title
            for component in setup_module.for_capability(REPO_ROOT, "voice")
            # Shallow: this runs on every health poll, and hashing the voice
            # models took 2.4 seconds a time — which is what made the Gateway
            # unavailable while one of them was downloading.
            if not setup_module.state_of(component, REPO_ROOT, deep=False)["installed"]
        ]
        if missing:
            return ComponentStatus(
                state="pending",
                detail=f"not installed: {', '.join(missing[:3])} — run `marvi setup voice`",
            )
        # The worker itself, which the Gateway could not see until the Agent
        # started telling it.
        #
        # This is the difference between "voice can happen" and "voice can
        # happen right now". A job is dispatched when the room is created, so a
        # Join pressed before the worker has registered gets no agent -- and
        # LiveKit does not go back and dispatch one when it turns up eighteen
        # seconds later. The session simply sits there with nobody in it.
        from . import agent_ready

        live = agent_ready.status()
        return voice_state(
            worker_ready=bool(live["ready"]),
            detail=str(live["detail"] or ""),
            in_a_call=conversation.active(),
            blocked=bool(live.get("blocked")),
        )

    def drain_room_events() -> dict[str, Any] | None:
        """Journal every room event since the last poll. Returns the newest.

        Two bugs lived here. It read *one* event per poll, so a second notable
        thing in the same interval was lost; and it re-appended whatever the
        newest event was on every poll, so the journal's six-hour dedupe window
        was the only thing stopping a light change from yesterday re-entering the
        mind's queue forever — which it did, every six hours.

        The cursor fixes both: only genuinely new events are journaled, and all
        of them are.
        """
        nonlocal room_cursor
        if sidecar is None:
            return None
        try:
            fresh = sidecar.events_since(room_cursor)
        except RoomUnavailableError:
            # The room being down is not a Gateway problem; the component status
            # says so, and the poll must not fail because of it.
            return None
        if room_cursor is None:
            # First poll establishes a baseline. Whatever is already in the log
            # happened before Marvi was running and is not news.
            latest = sidecar.latest_notable_event()
            if latest is not None:
                room_cursor = int(latest.get("id", 0))
            return latest
        for event in fresh:
            room_cursor = max(room_cursor, int(event.get("id", 0)))
            if journal is not None:
                # A room transition is a world event the mind may reason about.
                journal.append(
                    "room",
                    str(event.get("type", "event")),
                    str(event.get("summary", "room event")),
                    # The event's own fields, not just its id.
                    #
                    # The id alone is enough to say *that* something happened
                    # and nothing about what, so everything the sidecar worked
                    # out -- who it decided was in the room, why it decided
                    # that, the photographs it took -- was dropped on the floor
                    # here, and `voicing` could only ever produce a generic
                    # line. A named set rather than the whole row, because a
                    # journal payload is read on every mind tick.
                    {
                        key: event[key]
                        for key in (
                            "id", "classification", "identity_reason", "owner_phone_home",
                            "entry_at", "photos", "lit", "entries", "component", "device",
                        )
                        if key in event
                    },
                    trusted=True,
                )
        return fresh[-1] if fresh else None

    def voice_candidates() -> list[Any]:
        """Providers that could actually answer a spoken turn.

        One definition, used by both the resolver the Agent asks and the
        readout the Voice page shows. They used to differ: the readout took the
        first configured provider with no further checks, so it named LM Studio
        -- merely configured, not running, no model set -- while the Agent was
        being handed OpenRouter. The page said one thing and the turn used
        another, and the only reason it ever looked right was LM Studio being
        in cooldown at that moment.
        """
        return [
            p
            for p in provider_client.candidates()
            if p.api_mode == "chat_completions"
            and p.model_for("main")
            and provider_client.reachable(p)
        ]

    def model_summary() -> ModelSummary:
        """Which model each part of the voice path is using, by name."""
        chosen = voice_candidates()
        llm = ""
        if chosen:
            llm = f"{chosen[0].label()} / {chosen[0].model_for('main')}"
        voice_models = setup_module.voice_model_names(REPO_ROOT)
        return ModelSummary(
            llm=llm,
            stt=voice_models.get("stt", ""),
            tts=voice_models.get("tts", ""),
        )

    def current_status() -> RuntimeStatus:
        # Polling the authoritative runtime is enough to expire confirmations
        # and collapse terminal results; no second user action is required.
        runtime_store.expire_transients()
        if sidecar is not None:
            runtime_store.observe_room_event(drain_room_events())
        if desktop_chat:
            return RuntimeStatus(
                version=product_version,
                pid=os.getpid(),
                state="degraded",
                components={
                    "gateway": ComponentStatus(state="ready", detail="Chat Gateway online"),
                    "mac_voice": (
                        ComponentStatus(state="ready", detail="Whisper Base · Metal · macOS speech")
                        if dictation.available()
                        else ComponentStatus(state="offline", detail="Run npm run voice:mac to install speech recognition.")
                    ),
                    **{
                        name: ComponentStatus(state="offline", detail="Unavailable on macOS")
                        for name in ("livekit", "voice", "vision", "accounts", "room")
                    },
                },
                assistant=runtime_store.assistant.model_copy(update={
                    "caption": "Chat and Voice",
                    "detail": "Open Voice to speak or Chat to type. The microphone starts on request.",
                }),
            )
        resources = sync_resource_mode()
        livekit_ready = False if resources["low_resource"] else livekit_is_ready()
        components = {
            "gateway": ComponentStatus(state="ready", detail="local facade online"),
            "livekit": ComponentStatus(
                state="offline" if resources["low_resource"] else ("ready" if livekit_ready else "pending"),
                detail=(
                    "Voice not working in low-resource mode"
                    if resources["low_resource"]
                    else ("local server online" if livekit_ready else "local server not running")
                ),
            ),
            "voice": voice_status(livekit_ready),
            "vision": vision_status(),
            "accounts": accounts_status(),
            "room": room_status(),
        }
        # Anything newly broken gets said out loud, once. The announcer is
        # the part that still works when the rest does not, and until now the
        # failures nobody could miss went only to a log file. See `alarms`.
        alarm_bell.check(components)

        from . import signature

        return RuntimeStatus(
            product="Marvi OS",
            version=product_version,
            # Which build this is, so a desktop finding it on the port can
            # tell "mine" from "someone else's" -- see `signature`.
            build=signature.build(),
            pid=os.getpid(),
            stamp=signature.stamp("gateway"),
            state=overall_state(components),
            components=components,
            assistant=runtime_store.assistant,
            model=model_summary(),
            resources=ResourceMode(**resources),
        )

    @app.get("/health", response_model=RuntimeStatus)
    async def health() -> RuntimeStatus:
        return current_status()

    @app.get("/runtime", response_model=RuntimeStatus)
    async def runtime_status() -> RuntimeStatus:
        return current_status()

    @app.post("/livekit/session", response_model=LiveKitConnection)
    async def livekit_session() -> LiveKitConnection:
        require_voice_available()
        url = os.environ.get("LIVEKIT_URL", "ws://127.0.0.1:7880")
        key = os.environ.get("LIVEKIT_API_KEY", "devkey")
        secret = os.environ.get("LIVEKIT_API_SECRET", "secret")
        # A new room every time, and this is why the agent sometimes did not
        # turn up at all.
        #
        # Marvi uses automatic dispatch: LiveKit sends the job when the *room
        # is created*. `marvi-os-local` was a fixed name, and an empty room
        # lingers for its `empty_timeout` -- five minutes by default. Join
        # again inside that window and the room already exists, so nothing is
        # created, so no job is dispatched, and the desktop sits connected to a
        # room with nobody in it. LiveKit's own writing on join latency names
        # this one directly: use a unique room name for each interaction.
        #
        # The identity was already unique per session. The room was not, and
        # the room is the half that dispatch keys on.
        room = os.environ.get("MARVI_LIVEKIT_ROOM", "") or f"marvi-os-{uuid4().hex[:12]}"
        identity = f"marvi-desktop-{uuid4().hex[:10]}"
        token = (
            api.AccessToken(key, secret)
            .with_identity(identity)
            .with_name("Marvi OS Desktop")
            .with_grants(
                api.VideoGrants(room_join=True, room=room, can_publish=True, can_subscribe=True)
            )
            .to_jwt()
        )
        return LiveKitConnection(url=url, room=room, token=token)

    if mac_speech:
        @app.post("/speech/render")
        async def render_speech(request: ReadAloudRequest) -> Response:
            require_voice_available()
            audio = await anyio.to_thread.run_sync(mac_speech.render, request.text, request.voice)
            if not audio:
                raise HTTPException(status_code=409, detail="Speech rendering stopped")
            return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    @app.post("/speech/read-aloud", response_model=SpeechResult)
    async def read_aloud(request: ReadAloudRequest) -> SpeechResult:
        require_voice_available()
        if mac_speech:
            return SpeechResult(**await anyio.to_thread.run_sync(mac_speech.speak, request.text, None, request.voice))
        outcome = await anyio.to_thread.run_sync(
            lambda: one_shot.speak(request.text, purpose="read_aloud")
        )
        return SpeechResult(**outcome)

    @app.get("/voice/activity")
    async def read_voice_activity() -> dict[str, Any]:
        """What Marvi is doing, for the Voice page. See `voiceactivity`."""
        return voiceactivity.live.state()

    @app.post("/voice/activity")
    async def write_voice_activity(update: VoiceActivity) -> dict[str, Any]:
        """The Agent reporting a call starting, finishing, or the context size.

        One endpoint for all three because they are one stream: the page needs
        them interleaved, and three endpoints would be three round trips from
        the latency-critical process.
        """
        if update.cleared:
            voiceactivity.live.cleared()
            return {"ok": True}
        if update.used or update.window:
            voiceactivity.live.counted(update.used, update.window, update.turns)
        if update.tool:
            return {
                "call_id": voiceactivity.live.began(
                    update.tool, update.arguments, update.call_id
                )
            }
        if update.call_id:
            voiceactivity.live.ended(update.call_id, update.outcome or "ok", update.detail)
        return {"ok": True}

    calendar_cache: dict[int, tuple[float, dict[str, Any]]] = {}

    @app.get("/calendar/upcoming")
    async def calendar_upcoming(limit: int = 8) -> dict[str, Any]:
        """The next few events, for the Voice page's calendar card.

        Served rather than left to the tool path because a page is not a model:
        it wants the same events every few seconds without a confirmation flow,
        an audit line, or an external-data envelope wrapped round them.

        Cached for five minutes. The card asks every minute, each ask was a
        Google Calendar call through Composio, and Google's per-minute quota
        for that project was being exceeded -- which then failed the memory
        sync that shares it. A calendar does not change minute to minute; a
        stale answer is served if a fresh one fails.
        """
        now = time.monotonic()
        cached = calendar_cache.get(limit)
        if cached and now - cached[0] < CALENDAR_CACHE_SECONDS:
            return cached[1]
        try:
            spec = tool_registry.get("calendar_events")
        except Exception:
            return {"connected": False, "events": [], "reason": "no calendar tool"}
        try:
            payload = await anyio.to_thread.run_sync(
                lambda: spec.handler(limit=max(1, min(limit, 25)))
            )
        except Exception as exc:
            if cached:
                return cached[1]
            return {"connected": False, "events": [], "reason": str(exc)[:160]}
        answer = {"connected": True, "events": calendarview.upcoming(payload, limit)}
        calendar_cache[limit] = (now, answer)
        return answer

    @app.get("/resources")
    async def resources() -> dict[str, Any]:
        """Whether something else should have the GPU right now.

        Asked by the agent before it prewarms: loading a speech model during a
        game costs frames and adds heat for nobody's benefit, because nobody is
        talking to her while she is playing. See `focus`.
        """
        if focus is None:
            return {"low_resource": False, "because": "", "app": ""}
        return focus.as_dict()

    @app.get("/resources/now")
    async def resources_now() -> dict[str, Any]:
        """A reading taken this second, per process, including video memory.

        The expensive one. Reading per-process video memory means a PowerShell
        performance counter, so this is the button, not the timer.
        """
        return _plain_reading(await run_in_threadpool(books.look, True))

    @app.get("/resources/history")
    async def resources_history(limit: int = 240) -> dict[str, Any]:
        """What she has cost, and what she was doing each time."""
        return {"readings": books.history(limit), "summary": books.summary()}

    @app.post("/resources")
    async def hold_resources(request: Request) -> dict[str, Any]:
        """Turn low-resource mode on or off by hand.

        `is_heavy` recognises a fullscreen window or a card under load, which
        catches games and misses a long export, a compile, or a model being
        trained in a terminal. Rather than grow a list of things Marvi cannot
        see, this lets it be said.
        """
        if focus is None:
            return {"low_resource": False, "because": "", "app": ""}
        body = await request.json()
        previous = focus.as_dict()
        state = focus.hold(
            bool(body.get("low_resource")),
            shutdown_room=bool(body.get("shutdown_room")),
        )
        try:
            await run_in_threadpool(sync_resource_mode, state)
        except Exception as exc:
            # Do not advertise the full tier unless its process boundary was
            # actually satisfied. Restore the prior manual selection too.
            focus.hold(
                bool(previous.get("by_hand")),
                shutdown_room=bool(previous.get("full_low_resource")),
            )
            await run_in_threadpool(sync_resource_mode, previous)
            raise HTTPException(
                status_code=503,
                detail=f"Could not close Smart Room and Vision: {str(exc)[:200]}",
            ) from exc
        books.told(low_resource=state["low_resource"], busy_with=state.get("because", ""))
        # The room is told directly. It is paced on focus *transitions*, and a
        # hand-held mode is not one -- so without this the camera would carry
        # on at full rate through exactly the thing the switch was pressed for.
        if initiative is not None and getattr(initiative, "pace_the_room", None) is not None:
            try:
                await run_in_threadpool(initiative.pace_the_room, state["low_resource"])
            except Exception as exc:
                get_logger("mind").info("could not pace the room (%s)", str(exc)[:160])
        return state

    @app.post("/voice/session-state")
    async def voice_session_state(update: VoiceSessionState) -> dict[str, bool]:
        books.told(in_call=bool(update.active), phase="listening" if update.active else "ready")
        active = conversation.report(update.active)
        get_logger("mind").info(
            "foreground voice session state changed",
            extra={"marvi_active": active, "marvi_session_active": update.active},
        )
        return {"conversation_active": active}

    @app.post("/speech/stop")
    async def stop_speech() -> dict[str, bool]:
        return {"stopped": mac_speech.stop() if mac_speech else one_shot.stop()}

    @app.get("/speech/status")
    async def speech_status() -> dict[str, Any]:
        low = resource_state()["low_resource"]
        return {
            "enabled": not low,
            "proactive": announce_enabled() and not low,
            "voice": one_shot.voice,
            "device": os.environ.get("MARVI_ANNOUNCE_DEVICE", ""),
            "device_setting": "MARVI_ANNOUNCE_DEVICE",
            "devices": output_devices(),
        }

    @app.put("/runtime/mode", response_model=RuntimeStatus)
    async def set_mode(update: ModeUpdate) -> RuntimeStatus:
        if update.yolo is not None:
            runtime_store.set_yolo(update.yolo)
        if update.privacy is not None:
            runtime_store.set_privacy(update.privacy)
        return current_status()

    async def run_tool_off_the_loop(
        spec: ToolSpec, arguments: dict[str, Any], write_key: str | None = None
    ) -> ToolInvocation:
        """Run a tool without stopping the Gateway.

        Handlers are ordinary blocking functions -- a web search is nine HTTP
        round trips, `terminal_run` may take a minute, a room call waits on a
        sidecar -- and they were invoked directly from the async route. So the
        event loop sat inside them: `/health` and `/runtime` stopped answering,
        the shell declared "Gateway unavailable" over a Gateway that was
        perfectly alive and merely busy, and asking Marvi to browse the skills
        store looked exactly like a crash.

        The chat surface keeps the synchronous entry point below, because it
        calls from a worker thread already.
        """
        return await anyio.to_thread.run_sync(lambda: run_tool(spec, arguments, write_key))

    def run_tool(
        spec: ToolSpec, arguments: dict[str, Any], write_key: str | None = None
    ) -> ToolInvocation:
        try:
            result = tool_registry.execute(spec, arguments)
        except Exception as exc:  # a sidecar failure must never take down voice
            # A failed write is not a completed write: leave it retryable.
            runtime_store.audit("failed", spec.name, arguments, detail=str(exc))
            return ToolInvocation(
                status="failed", tool=spec.name, error=str(exc), runtime=current_status()
            )
        if write_key is not None:
            runtime_store.record_external_write(write_key, result)
        runtime_store.audit("executed", spec.name, arguments)
        return ToolInvocation(
            status="executed", tool=spec.name, result=result, runtime=current_status()
        )

    def dispatch_for_chat(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a tool for chat through exactly the path voice uses.

        Chat gets no private door: an unknown tool, bad arguments, and a
        sensitive action all behave here the way they do over HTTP.
        """
        try:
            spec = tool_registry.get(name)
            checked = tool_registry.validate(spec, arguments)
        except (UnknownToolError, InvalidArgumentsError) as exc:
            return {"status": "failed", "error": str(exc)}

        runtime_store.audit("requested", spec.name, checked, detail="via chat")
        write_key = (
            runtime_store.external_write_key(spec.name, checked, None)
            if spec.is_external(checked)
            else None
        )
        if spec.is_sensitive(checked) and not runtime_store.assistant.yolo:
            request = runtime_store.issue_confirmation(
                tool=spec.name,
                arguments=checked,
                action=spec.description,
                detail=spec.summary(checked),
                write_key=write_key,
            )
            runtime_store.audit("confirmation_required", spec.name, checked)
            return {"status": "confirmation_required", "token": request.token}
        return run_tool(spec, checked, write_key).model_dump()

    def dispatch_granted(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """A Harvi fix job's workspace edit or command, under the approval that started it.

        `delegate` with `mode=fix` is the confirmation, exactly as approving
        `codex --sandbox workspace-write` was. `subagents.GRANTED` is the whole
        list; validation, the workspace policy and the audit line still apply.
        """
        try:
            spec = tool_registry.get(name)
            checked = tool_registry.validate(spec, arguments)
        except (UnknownToolError, InvalidArgumentsError) as exc:
            return {"status": "failed", "error": str(exc)}
        runtime_store.audit("requested", spec.name, checked, detail="under an approved Harvi fix job")
        return run_tool(spec, checked).model_dump()

    subagent_runner = subagents.Runner(
        provider_client,
        lambda: schemas_from_registry(tool_registry),
        dispatch_for_chat,
        pending=lambda token: runtime_store.pending_arguments(token) is not None,
        # Late-bound: defined below, and only ever called after startup.
        settle=lambda token, approve: settle_for_channel(token, approve, via="delegate_approve"),
        granted=dispatch_granted,
        # Cards outlive the process; the registry inside the runner does not.
        board=jobs_store if tools is None else None,
    )
    app.state.subagents = subagent_runner
    if chat is not None:
        # So a finished job can be reported back into the conversation that asked.
        chat.job_status = subagent_runner.status

    # The desktop's view of the sub-agents: the status-bar roster, the chat
    # and voice cards, and a job's live transcript. Guarded like `/computer`,
    # because a transcript says what an agent is doing on this machine.
    @app.get("/agents")
    async def agents_feed(
        http_request: Request, after: int | None = Query(default=None, ge=0)
    ) -> dict[str, Any]:
        localauth.guard(http_request)
        return await anyio.to_thread.run_sync(lambda: subagent_runner.watch(after))

    @app.get("/agents/jobs/{job_id}")
    async def agent_job(job_id: str, http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        found = subagent_runner.job(job_id)
        if found is None:
            raise HTTPException(status_code=404, detail=f"no job {job_id!r}")
        return found

    @app.post("/agents/jobs/{job_id}/stop")
    async def stop_agent_job(job_id: str, http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        runtime_store.audit("requested", "delegate_stop", {"job": job_id}, detail="via desktop")
        return subagent_runner.stop(job_id)

    # "Jarvi is using the computer" rather than Marvi, when it is Jarvi.
    computer_service.actor = lambda: subagent_runner.acting("jarvi")
    if tools is None:
        # After `delegate.register_delegate_tools`, so the combined
        # `delegated_status` replaces the coder-only one.
        subagents.register_subagent_tools(tool_registry, subagent_runner)

    if chat is not None and not desktop_chat:
        chat.dispatch = dispatch_for_chat
        chat.tool_schemas = lambda: schemas_from_registry(
            tool_registry,
            deferred=os.environ.get("MARVI_DEFER_TOOLS", "").strip().lower() == "lazy",
        )
    if scheduler is not None:
        # Cron gets an isolated, transcript-free agent loop, but it calls the
        # exact provider and audited tool paths used by Chat and Voice.
        def dispatch_for_schedule(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
            if name.startswith(("browser_", "computer_")):
                return {"status": "failed", "error": "Visible browser tasks require an interactive user session."}
            return dispatch_for_chat(name, arguments)

        scheduler.executor = schedule_module.CronAgentExecutor(
            provider_client,
            lambda: schemas_from_registry(tool_registry),
            dispatch_for_schedule,
        )

    def settle_for_channel(token: str, approve: bool, via: str = "telegram") -> dict[str, Any]:
        """A confirmation answered without the arguments in hand.

        A messaging channel's tap, or Marvi relaying a spoken answer to a
        waiting sub-agent. The same token path as `POST /confirmations`: the
        token is consumed once, only for the arguments it was issued for.
        """
        arguments = runtime_store.pending_arguments(token)
        if arguments is None:
            return {"status": "expired"}
        try:
            pending = runtime_store.take_confirmation(token, arguments)
        except (TokenRejectedError, ArgumentsMutatedError):
            return {"status": "expired"}
        subagent_runner.settling(token)
        spec = tool_registry.get(pending.tool)
        facts = {"tool": pending.tool, "arguments": pending.arguments}
        if not approve:
            runtime_store.audit("denied", pending.tool, pending.arguments, detail=f"via {via}")
            runtime_store.settle_confirmation(token, caption="Action denied", action=spec.description)
            subagent_runner.settled(token, {"status": "denied"})
            return {"status": "denied", **facts}
        runtime_store.audit("approved", pending.tool, pending.arguments, detail=f"via {via}")
        runtime_store.settle_confirmation(token, caption="Action approved", action=spec.description)
        ran = run_tool(spec, pending.arguments, pending.write_key).model_dump(exclude={"runtime"})
        subagent_runner.settled(token, ran)
        return {**ran, **facts}

    def transcribe_for_channel(pcm: bytes) -> str:
        """A voice note, or one window of a meeting, through the local recogniser.

        This used to be written up as two limits of the `nemotron-3.5`
        runtime: that it could not take a 64 KiB chunk, and that it died on
        flush past about twelve seconds. Neither is real. Both were the
        Gateway failing to read the worker's stderr, so the pipe filled and
        the worker went silent mid-session; see `WORKER_STDERR_LINES` in
        `dictation`. Drained, the same host flushes thirty seconds in 0.1 s at
        either chunk size.

        The partials are still kept as they arrive, and flush is still asked
        for first. Flush does a final pass the partials have not had, and each
        partial is the cumulative text so far -- so if the worker ever does
        die for a reason that is its own, the last one heard is everything it
        had, which beats returning nothing.
        """
        if not dictation.available():
            raise DictationError("the local speech recogniser is not installed")
        session = dictation.start()
        heard = ""
        try:
            step = CHUNK_BYTES
            for start in range(0, len(pcm), step):
                partial = dictation.audio(
                    session, base64.b64encode(pcm[start : start + step]).decode()
                )
                heard = str(partial.get("text") or "") or heard
        except Exception:
            dictation.cancel(session)
            raise
        try:
            # `stop` pops the session and terminates the worker either way, so
            # there is nothing left to cancel when it raises.
            return str(dictation.stop(session).get("text") or "") or heard
        except DictationError as exc:
            get_logger("gateway").info(
                "the recogniser died on flush; keeping what it had heard: %s", str(exc)[:120]
            )
            return heard

    if chat is not None and not desktop_chat:
        telegram_bridge = TelegramBridge(
            chat,
            journal=journal,
            settle=settle_for_channel,
            transcribe=transcribe_for_channel,
            workspace=Workspace(),
            yolo=lambda: runtime_store.assistant.yolo,
            # The same local voice as announcements and Read Aloud.
            speak=one_shot.synthesize,
        )
        register_telegram_tools(tool_registry, telegram_bridge)
        if scheduler is not None:
            scheduler.delivery = TelegramDelivery(telegram_bridge)
        if initiative is not None:
            initiative.mind.messenger = telegram_bridge.text_when_away

    def telegram_or_503(http_request: Request) -> TelegramBridge:
        localauth.guard(http_request)
        if telegram_bridge is None:
            raise HTTPException(status_code=503, detail="Telegram is not available in this Gateway")
        return telegram_bridge

    @app.get("/telegram")
    async def telegram_page(http_request: Request) -> dict[str, Any]:
        """The Channels page. Guarded: while linking, it carries the one-time code."""
        return telegram_or_503(http_request).status()

    @app.put("/telegram/token")
    async def telegram_token(body: TelegramToken, http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        token = body.token.strip()
        try:
            await bridge.check(token)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except TelegramUnavailableError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        provider_config.update({TELEGRAM_TOKEN: token})
        redactor().refresh()
        await bridge.start()
        runtime_store.audit("channel-configure", "telegram", {})
        return bridge.status()

    @app.delete("/telegram")
    async def telegram_disconnect(http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        await bridge.stop()
        provider_config.update({TELEGRAM_TOKEN: ""})
        runtime_store.audit("channel-disconnect", "telegram", {})
        return bridge.status()

    @app.post("/telegram/pair")
    async def telegram_pair(http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        try:
            bridge.pair()
        except TelegramUnavailableError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return bridge.status()

    @app.delete("/telegram/owner")
    async def telegram_unlink(http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        bridge.unlink()
        runtime_store.audit("channel-unlink", "telegram", {})
        return bridge.status()

    @app.put("/telegram/settings")
    async def telegram_settings(body: TelegramSettings, http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        if body.when_away is not None:
            bridge.set_when_away(body.when_away)
        if body.voice_replies is not None:
            bridge.set_voice_replies(body.voice_replies)
        return bridge.status()

    @app.post("/telegram/test")
    async def telegram_test(http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        try:
            await anyio.to_thread.run_sync(
                lambda: bridge.send("It's me — Marvi. Telegram is working.", origin="test")
            )
        except TelegramUnavailableError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return bridge.status()

    @app.post("/telegram/identity")
    async def telegram_identity(http_request: Request) -> dict[str, Any]:
        bridge = telegram_or_503(http_request)
        if not bridge.ready():
            raise HTTPException(status_code=409, detail="Telegram is not connected")
        try:
            await bridge.sync_identity(force=True)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Telegram refused: {str(exc)[:200]}") from exc
        return bridge.status()

    @app.get("/chat", response_model=ChatHistory)
    async def chat_history(thread_id: str = "default") -> ChatHistory:
        if chat is None:
            return ChatHistory(messages=[], available=False)
        try:
            messages = chat.store.history(limit=200, thread_id=thread_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return ChatHistory(
            messages=messages,
            available=chat.available(),
            threads=chat.store.threads(),
            active_thread=chat.store.resolve(thread_id),
            context=chat.store.context(thread_id),
        )

    @app.get("/chat/threads")
    async def chat_threads(archived: bool = False) -> dict[str, Any]:
        return {"threads": chat.store.threads(archived) if chat is not None else []}

    @app.get("/chat/threads/{thread_id}/export")
    async def chat_thread_export(thread_id: str) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            return chat.store.export_markdown(thread_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/chat/threads/{thread_id}/compact")
    async def chat_thread_compact(thread_id: str, http_request: Request) -> dict[str, Any]:
        """Fold what has scrolled out of the window into the running summary.

        This happens by itself after a turn. The reason to ask for it by hand
        is the moment before a long one: the window is about to be the thing
        that decides what Marvi can see, and folding first is cheaper than
        discovering afterwards that the beginning of the conversation fell off.

        It is cheap and safe to call twice -- `compact()` returns immediately
        unless turns have actually fallen out since the last time.
        """
        localauth.guard(http_request)
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        summary = await anyio.to_thread.run_sync(lambda: chat.compact(thread_id))
        return {"folded": bool(summary), "summary": summary}

    @app.get("/chat/search")
    async def chat_search(q: str = "", limit: int = 20) -> dict[str, Any]:
        return {"results": chat.store.search(q, limit) if chat is not None else []}

    @app.post("/chat/threads")
    async def chat_thread_create(body: ChatThreadCreate) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        return chat.store.create_thread(body.title)

    @app.patch("/chat/threads/{thread_id}")
    async def chat_thread_update(thread_id: str, body: ChatThreadUpdate) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            return chat.store.update_thread(thread_id, title=body.title, archived=body.archived)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.put("/chat/threads/{thread_id}/model")
    async def chat_thread_model(thread_id: str, body: ChatThreadModel) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            return chat.store.set_thread_model(
                thread_id, body.provider.strip(), body.model.strip(), body.effort.strip()
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/chat/threads/{thread_id}")
    async def chat_thread_delete(thread_id: str) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            removed = chat.store.delete_thread(thread_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"removed": removed}

    @app.post("/chat/attachments")
    async def chat_attachment_upload(body: ChatAttachmentUpload) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            data = base64.b64decode(body.data, validate=True)
            return chat.store.add_attachment(body.thread_id, body.name, body.media_type, data)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/chat/attachments/{attachment_id}")
    async def chat_attachment_remove(attachment_id: str) -> dict[str, Any]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        return {"removed": chat.store.remove_attachment(attachment_id)}

    @app.get("/chat/attachments/{attachment_id}")
    async def chat_attachment_content(attachment_id: str) -> dict[str, str]:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        try:
            return chat.store.attachment_content(attachment_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/chat/dictation")
    async def chat_dictation_start(body: ChatDictationStart) -> dict[str, Any]:
        require_voice_available()
        try:
            identifier = await anyio.to_thread.run_sync(dictation.start, body.language, body.hands_free)
            return {"id": identifier, "available": True}
        except DictationError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/chat/dictation/{session_id}/audio")
    async def chat_dictation_audio(session_id: str, body: ChatDictationAudio) -> dict[str, Any]:
        try:
            return await anyio.to_thread.run_sync(dictation.audio, session_id, body.pcm16, body.reference)
        except DictationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/chat/dictation/{session_id}/stop")
    async def chat_dictation_stop(session_id: str) -> dict[str, Any]:
        try:
            return await anyio.to_thread.run_sync(dictation.stop, session_id)
        except DictationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/chat/dictation/{session_id}")
    async def chat_dictation_cancel(session_id: str) -> dict[str, Any]:
        return {"cancelled": dictation.cancel(session_id)}

    @app.post("/chat", response_model=ChatReply)
    async def chat_send(body: ChatMessage) -> ChatReply:
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        # Blocking call on the event loop would stall the health endpoint the
        # shell polls every two seconds, so it runs on a worker thread.
        import anyio

        turn: ChatTurn = await anyio.to_thread.run_sync(
            lambda: chat.send(
                body.message,
                body.provider,
                body.model,
                body.effort,
                body.thread_id,
                body.attachment_ids,
            )
        )
        return ChatReply(
            reply=turn.reply,
            tools_used=turn.tools_used,
            pending_confirmation=turn.pending_confirmation,
            tokens=turn.tokens,
            provider=turn.provider,
            error=turn.error,
        )

    @app.post("/chat/stream")
    async def chat_stream(body: ChatMessage, request: Request) -> StreamingResponse:
        """One chat turn, as Server-Sent Events.

        The answer reaches the window as it is written rather than after it is
        finished. `POST /chat` still exists and still blocks, because the
        Island and the confirmation flow both want a whole turn -- but the chat
        window uses this.

        Reasoning is its own event and never merged into the answer: it must
        not be spoken, must not reach a TTS, and belongs in its own place in a
        transcript.
        """
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")

        async def events() -> AsyncIterator[str]:
            # The turn is synchronous and talks to a provider, so it runs on a
            # worker thread; blocking the loop here would stall the health
            # endpoint the shell polls every two seconds.
            queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
            loop = asyncio.get_running_loop()
            # The thread cannot see the client leave, so it is told. Without
            # this the window closes, the generator here is torn down, and the
            # provider keeps generating into nothing -- billed in full.
            stop = threading.Event()

            def produce() -> None:
                try:
                    for event in chat.send_stream(
                        body.message,
                        body.provider,
                        body.model,
                        body.effort,
                        cancelled=stop.is_set,
                        thread_id=body.thread_id,
                        attachment_ids=body.attachment_ids,
                        edit_message_id=body.edit_message_id,
                        regenerate_message_id=body.regenerate_message_id,
                        resume_job=body.resume_job,
                    ):
                        loop.call_soon_threadsafe(queue.put_nowait, event)
                except Exception as exc:  # pragma: no cover - defensive
                    loop.call_soon_threadsafe(queue.put_nowait, {"done": True, "error": str(exc)})
                finally:
                    loop.call_soon_threadsafe(queue.put_nowait, None)

            await anyio.to_thread.run_sync(lambda: threading.Thread(target=produce).start())
            try:
                while True:
                    if await request.is_disconnected():
                        stop.set()
                        break
                    event = await queue.get()
                    if event is None:
                        break
                    yield f"data: {json.dumps(event)}" + chr(10) + chr(10)
            finally:
                # Covers every way out: a client that vanished, a generator
                # closed by the server, an exception on the way through.
                stop.set()

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            # Nothing between here and the window may hold a chunk back.
            headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
        )

    # -- the OpenAI-shaped door ------------------------------------------------

    @app.get("/v1/models")
    async def openai_models(http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        return {
            "object": "list",
            "data": [
                {
                    "id": openai_api.MODEL_ID,
                    "object": "model",
                    "created": 0,
                    "owned_by": "marvi",
                }
            ],
        }

    @app.post("/v1/chat/completions")
    async def openai_completions(body: dict[str, Any], http_request: Request) -> Any:
        """Marvi, for anything that speaks OpenAI.

        What answers is the whole assistant -- identity, memory, tools,
        confirmation -- not a bare model. See `openai_api.py` for the three
        places this deliberately does not pretend to be OpenAI.
        """
        localauth.guard(http_request)
        if chat is None:
            raise HTTPException(status_code=503, detail="chat is not available")
        message = openai_api.last_user_message(body.get("messages"))
        if not message:
            raise HTTPException(status_code=400, detail="no user message")
        caller = str(body.get("user") or openai_api.DEFAULT_USER)
        thread = chat.store.thread_named(openai_api.thread_name(caller))

        if not body.get("stream"):
            reply, tokens = "", 0
            for event in await anyio.to_thread.run_sync(
                lambda: list(chat.send_stream(message, thread_id=thread, surface="api"))
            ):
                if event.get("done"):
                    reply, tokens = str(event.get("reply") or reply), int(event.get("tokens") or 0)
                    if error := str(event.get("error") or ""):
                        raise HTTPException(status_code=502, detail=error)
                elif delta := str(event.get("delta") or ""):
                    reply += delta
            return openai_api.completion(reply, tokens)

        # Streaming: the turn runs on a worker thread, as `/chat/stream` does,
        # because it is synchronous and would otherwise stall the event loop.
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def produce() -> None:
            try:
                for event in chat.send_stream(message, thread_id=thread, surface="api"):
                    loop.call_soon_threadsafe(queue.put_nowait, event)
            except Exception as exc:  # pragma: no cover - defensive
                loop.call_soon_threadsafe(queue.put_nowait, {"done": True, "error": str(exc)})
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        await anyio.to_thread.run_sync(lambda: threading.Thread(target=produce).start())

        async def lines() -> AsyncIterator[str]:
            # One id for the whole stream, which is what a client uses to tie
            # the chunks together.
            chunk_id = f"chatcmpl-{uuid4().hex[:24]}"
            while True:
                event = await queue.get()
                if event is None:
                    break
                if delta := str(event.get("delta") or ""):
                    yield openai_api.chunk(delta, chunk_id=chunk_id)
                if event.get("done"):
                    if error := str(event.get("error") or ""):
                        yield openai_api.chunk(f" [Marvi: {error}]", chunk_id=chunk_id)
                    yield openai_api.chunk("", done=True, chunk_id=chunk_id)
            yield "data: [DONE]" + chr(10) + chr(10)

        return StreamingResponse(
            lines(),
            media_type="text/event-stream",
            headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
        )

    @app.delete("/chat", response_model=ChatHistory)
    async def chat_clear(thread_id: str = "default") -> ChatHistory:
        if chat is None:
            return ChatHistory(messages=[], available=False)
        try:
            removed = chat.store.clear(thread_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        runtime_store.audit("chat", "cleared", {"messages": removed})
        return ChatHistory(
            messages=[],
            available=chat.available(),
            threads=chat.store.threads(),
            active_thread=chat.store.resolve(thread_id),
            context=chat.store.context(thread_id),
        )

    def doctor_report() -> DoctorReport:
        findings = doctor_module.run_checks()
        counts = doctor_module.summary(findings)
        return DoctorReport(
            findings=[f.as_dict() for f in findings],
            summary=counts,
            healthy=counts["fail"] == 0,
        )

    @app.get("/doctor", response_model=DoctorReport)
    async def run_doctor() -> DoctorReport:
        return doctor_report()

    @app.get("/doctor/crashes")
    async def crashes() -> dict[str, Any]:
        """What was left behind by an unclean exit, read at startup."""
        return {"crashes": last_crashes}

    @app.post("/doctor/heal", response_model=HealResult)
    async def heal(request: HealRequest) -> HealResult:
        findings = doctor_module.run_checks()
        applied = doctor_module.heal(findings, include_confirmed=request.include_confirmed)
        for entry in applied:
            runtime_store.audit("doctor", "healed", entry)
        # Re-run afterwards: the report has to reflect the repair, not the
        # state that prompted it.
        return HealResult(applied=applied, report=doctor_report())

    @app.get("/doctor/diagnostics")
    async def diagnostics() -> dict[str, str]:
        """One redacted block to paste into a bug report."""
        return {"text": doctor_module.diagnostics()}

    def setup_page() -> SetupPage:
        components = setup_module.load(REPO_ROOT)
        enough, detail = setup_module.disk_space_for(components)
        rows = []
        for component in components:
            state = setup_module.state_of(component, REPO_ROOT)
            rows.append(
                ComponentRow(
                    name=component.name,
                    kind=component.kind,
                    title=component.title,
                    why=component.why,
                    needed_for=list(component.needed_for),
                    bytes_total=component.bytes_total,
                    installed=bool(state["installed"]),
                    detail=str(state["detail"]),
                    progress=_install_progress.get(component.name),
                )
            )
        return SetupPage(
            components=rows,
            plan=setup_module.plan(components, REPO_ROOT),
            install_root=str(setup_module.install_root()),
            disk_ok=enough,
            disk_detail=detail,
        )

    def plugin_page() -> PluginPage:
        return PluginPage(
            plugins=[PluginRow(**row) for row in plugins_module.status(REPO_ROOT)],
            install_root=str(plugins_module.root()),
            data_root=str(plugins_module.data_root()),
        )

    def schedule_page() -> SchedulePage:
        if scheduler is None:
            return SchedulePage(schedules=[], actions={}, running=False)
        state = scheduler.status()
        return SchedulePage(
            schedules=[ScheduleRow(**row) for row in state["schedules"]],
            actions=state["actions"],
            running=bool(state["running"]),
            tools=state["tools"],
            delivery_targets=state["delivery_targets"],
            efforts=state["efforts"],
        )

    @app.post("/llm")
    async def llm_turn(turn: LlmTurn) -> StreamingResponse:
        """One LLM turn, streamed, for any caller.

        The seam. Chat, voice, mind and vision each reached a provider their own
        way, so fallback, cooldowns and usage applied to two of the four. They
        come here instead, and the differences between them become the `job`
        and `surface` they declare rather than four transports.

        Server-sent events, because the caller is either an Electron renderer or
        a LiveKit worker and both speak it, and because a buffered response
        would move first-token latency to the whole-response time — which on
        voice is the difference this endpoint exists to avoid.
        """

        def events() -> Iterator[str]:
            sample = latency.Sample(surface=turn.surface, path="gateway", provider="", model="")
            started = time.perf_counter()
            try:
                for piece in provider_client.stream(
                    turn.messages,
                    job=turn.job,
                    max_tokens=turn.max_tokens,
                    effort=turn.effort,
                    temperature=turn.temperature,
                    tools=turn.tools,
                ):
                    if piece.get("delta") and sample.first_token_ms is None:
                        sample.first_token_ms = (time.perf_counter() - started) * 1000
                    if piece.get("done"):
                        sample.provider = str(piece.get("provider", ""))
                        sample.model = str(piece.get("model", ""))
                    yield f"data: {json.dumps(piece)}\n\n"
            except Exception as exc:
                # Reported in the stream rather than as a status code: by the
                # time a provider fails the response has usually already begun,
                # and a caller mid-stream cannot see a header.
                sample.error = f"{type(exc).__name__}: {exc}"[:200]
                yield f"data: {json.dumps({'error': str(exc)[:200]})}\n\n"
            finally:
                sample.total_ms = (time.perf_counter() - started) * 1000
                latency.record(sample)
                yield "data: [DONE]\n\n"

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            # Nothing between here and the caller may buffer: both are on
            # loopback, and a proxy that helpfully batches would undo the point.
            headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
        )

    @app.post("/voice/transcript", response_model=RuntimeStatus)
    async def set_transcript(update: Transcript) -> RuntimeStatus:
        """The Agent reporting what it heard or said.

        Held on the assistant state so it rides the runtime poll the shell is
        already making, rather than opening a second channel for two strings.
        """
        runtime_store.assistant = runtime_store.assistant.model_copy(
            update={
                key: value
                for key, value in (("heard", update.heard), ("spoken", update.spoken))
                if value
            }
        )
        return current_status()

    @app.post("/voice/question/answer", response_model=RuntimeStatus)
    async def answer_question(update: QuestionAnswer) -> RuntimeStatus:
        """Take a question off screen once it has been answered.

        The answer itself does not come through here. It goes into the room as
        the user's next turn -- spoken, or sent as text when they press an
        option -- because that is what an answer is, and because a tool result
        posted behind the conversation's back would leave Marvi replying to
        something the transcript never shows her being told.

        This only clears the card, and records what was chosen so the audit
        trail shows the question and its answer together.
        """
        from .clarify import bare

        answer = bare(update.answer)
        current = runtime_store.assistant.question
        if current is not None and (not update.id or current.id == update.id):
            runtime_store.audit(
                "clarify", "clarify", {"question": current.text, "answer": answer}
            )
        runtime_store.answered(update.id)
        return current_status()

    @app.post("/voice/secret")
    async def save_secret(update: SecretAnswer) -> dict[str, Any]:
        """The user typing a credential into the masked field.

        The only path a secret takes, and it goes desktop -> Gateway -> settings
        store. It is never returned, never put on the assistant state, never
        logged, and never sent into the room the way a `clarify` answer is. The
        model is told the name and that it was saved; that is the whole of what
        it learns.

        `redactor().refresh()` afterwards for the same reason the providers
        page does it: a value typed a moment ago must not turn up in the next
        log line.
        """
        from . import credentials

        name = update.name.strip().upper()
        if not credentials.VALID_NAME.match(name):
            raise HTTPException(status_code=400, detail=f"{name!r} is not a setting name")
        value = update.value
        if value:
            provider_config.update({name: value})
            redactor().refresh()
            # The name only. Auditing the value would put it in a file that
            # exists to be read.
            runtime_store.audit("secret", "ask_secret", {"setting": name})
        runtime_store.secret_settled(update.id)
        return {"stored": bool(value), "name": name}

    @app.post("/voice/agent")
    async def set_agent_ready(update: dict[str, Any]) -> dict[str, Any]:
        """The Agent saying whether its worker is registered.

        The Gateway has no other way to know. It can see LiveKit running and
        the models installed, and it reported "ready" on that basis -- which is
        why Join was pressable during the eighteen seconds the worker spends
        loading speech models, and why pressing it then produced a session with
        no agent in it and no way to recover.
        """
        from . import agent_ready

        books.told(
            voice_ready=bool(update.get("ready")),
            moment="warming" if not update.get("ready") else "",
        )
        agent_ready.set(
            bool(update.get("ready")),
            detail=str(update.get("detail") or ""),
            blocked=bool(update.get("blocked")),
        )
        return agent_ready.status()

    @app.get("/voice/aside")
    async def voice_aside() -> dict[str, str]:
        """Anything the Gateway wants said in the call, or nothing.

        The Gateway decides *whether* there is something worth mentioning and
        *how to say it*; the voice worker only carries it. That split matters:
        the agent has no way to know that a ten-second pause was an embedding
        model loading, and the Gateway has no mouth inside a live call.

        Asked at turn boundaries rather than pushed down a socket, because the
        agent already talks to the Gateway between turns and a socket would be
        a second lifetime to manage for a sentence a minute. Empty is the
        normal answer, and each line is handed over exactly once -- see
        `condition.worth_saying`, and the failure it avoids: being told about
        the same pause at the start of every turn for two minutes.
        """
        from . import condition, voicing

        name = ""
        with contextlib.suppress(Exception):
            name = voicing.name_of(identity.user_path.read_text(encoding="utf-8"))
        return {"say": condition.worth_saying(name)}

    @app.get("/voice/wake")
    async def wake_status() -> dict[str, Any]:
        """Whether Marvi is listening for her name, and when she last heard it.

        The wake word had no surface at all: no way to see the model had
        loaded, no way to change the threshold, and nothing when it fired -- so
        a gate that was silently not running looked exactly like one that was
        running and never triggered.
        """
        from . import wake

        return wake.status()

    @app.post("/voice/wake/heard")
    async def wake_heard(event: dict[str, Any]) -> dict[str, Any]:
        """The Agent reporting a detection.

        Recorded rather than pushed: the shell already polls, and one more
        channel for one timestamp is not worth the second connection.
        """
        from . import wake

        wake.heard(float(event.get("confidence") or 0.0))
        return wake.status()

    @app.post("/latency")
    async def record_latency(sample: dict[str, Any]) -> dict[str, Any]:
        """Take a timing sample from the Agent.

        The Agent runs in its own process, so it cannot append to the recording
        the Gateway owns. It posts instead, after the turn is over.
        """
        # A spoken turn, kept where the behaviour suites can score it. The
        # timing goes to `latency`; what was said goes here, because "was that
        # reply a prompt leak" and "how fast was it" are different questions
        # and only one of them is a number.
        if str(sample.get("path")) == "turn":
            observations.record(
                "reply",
                said=str(sample.get("said") or ""),
                heard=str(sample.get("heard") or ""),
                e2e_ms=sample.get("first_token_ms"),
                ttft_ms=sample.get("total_ms"),
            )
        latency.record(
            latency.Sample(
                surface=str(sample.get("surface", "unknown")),
                path=str(sample.get("path", "unknown")),
                provider=str(sample.get("provider", "")),
                model=str(sample.get("model", "")),
                first_token_ms=sample.get("first_token_ms"),
                total_ms=sample.get("total_ms"),
                error=str(sample.get("error", "")),
            )
        )
        return {"recorded": True}

    @app.post("/observations/shape", status_code=202)
    async def record_shape(body: dict[str, Any]) -> dict[str, Any]:
        """The role/size sequence of a turn's outgoing request.

        A prompt leak that will not reproduce from a hand-built request is one
        where the real request differs from what was assumed. This is what
        would show that, and it holds no content -- only the shape.
        """
        parts = [str(part) for part in (body.get("parts") or [])][:40]
        observations.record("shape", parts=",".join(parts), items=len(parts))
        return {"recorded": True}

    @app.get("/observations")
    async def read_observations(kind: str = "", limit: int = 200) -> dict[str, Any]:
        """What Marvi has actually been doing, for the suites in `evals/`.

        Every case in `docs/evals/` was written by reading a log by hand. This
        is the same evidence, in one shape, so the next case can come from what
        happened last week rather than from somebody remembering to look.
        """
        return {
            **observations.summarise(),
            "rows": await anyio.to_thread.run_sync(
                lambda: observations.read(kind or None, max(1, min(limit, 5_000)))
            ),
        }

    @app.get("/latency")
    async def read_latency(
        surface: str | None = None, path: str | None = None
    ) -> dict[str, Any]:
        """What the pipeline has been costing, by surface and by leg.

        `path` is new, and it is what makes the answer usable: the voice
        worker now records the whole turn under `path="turn"` beside the LLM
        leg it already recorded, and without a filter the two average together
        into a number describing neither.
        """
        return latency.summarise(surface=surface, path=path)

    @app.get("/latency/compare")
    async def compare_latency(
        surface: str = "voice", before: str = "direct", after: str = "gateway"
    ) -> dict[str, Any]:
        """The Phase 12 gate, as a number rather than an opinion."""
        return latency.compare(surface, before, after)

    @app.get("/schedules", response_model=SchedulePage)
    async def read_schedules() -> SchedulePage:
        return schedule_page()

    @app.post("/schedules", response_model=SchedulePage)
    async def add_schedule(body: NewSchedule) -> SchedulePage:
        if scheduler is None:
            raise HTTPException(status_code=503, detail="the scheduler is not running")
        try:
            scheduler.store.add(
                name=body.name,
                when=body.when,
                action=body.action,
                message=body.message,
                insist=body.insist,
                mode=body.mode,
                prompt=body.prompt,
                provider=body.provider,
                model=body.model,
                effort=body.effort,
                tool_names=body.tool_names,
                delivery=body.delivery,
                repeat_count=body.repeat_count,
            )
        except schedule_module.ScheduleError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        # Rebuilt so a new reminder does not wait for a restart.
        scheduler.reload()
        runtime_store.audit("schedule", "add", {"name": body.name, "when": body.when})
        return schedule_page()

    @app.post("/schedules/{schedule_id}/{action}", response_model=SchedulePage)
    async def change_schedule(schedule_id: int, action: str) -> SchedulePage:
        if scheduler is None:
            raise HTTPException(status_code=503, detail="the scheduler is not running")
        try:
            if action == "remove":
                scheduler.store.remove(schedule_id)
            elif action in ("enable", "disable"):
                scheduler.store.set_enabled(schedule_id, action == "enable")
            elif action == "run":
                await anyio.to_thread.run_sync(
                    lambda: scheduler.fire(schedule_id, source="dashboard")
                )
            else:
                raise HTTPException(status_code=400, detail=f"unknown action {action}")
        except schedule_module.ScheduleError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if action != "run":
            scheduler.reload()
        runtime_store.audit("schedule", action, {"id": schedule_id})
        return schedule_page()

    @app.get("/schedules/tokens")
    async def schedule_tokens(days: int = 7) -> dict[str, Any]:
        """What the user's cron jobs have spent. A calculator, not a budget.

        Every run already recorded its provider, model and token count and
        nothing ever added them up, so "what do my cron jobs cost" had no
        answer short of reading the table by hand. These jobs are the user's
        own automation; counting is Marvi's business and capping is not.

        Declared before `/schedules/{schedule_id}` so "tokens" is not parsed
        as an id.
        """
        if scheduler is None:
            return {"days": days, "runs": 0, "tokens": 0, "jobs": []}
        return scheduler.store.token_report(days=max(1, min(days, 90)))

    @app.get("/schedules/{schedule_id}", response_model=ScheduleRow)
    async def read_schedule(schedule_id: int) -> ScheduleRow:
        if scheduler is None:
            raise HTTPException(status_code=503, detail="the scheduler is not running")
        try:
            return ScheduleRow(**scheduler.store.get(schedule_id).as_dict())
        except schedule_module.ScheduleError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.put("/schedules/{schedule_id}", response_model=SchedulePage)
    async def update_schedule(schedule_id: int, body: ScheduleUpdate) -> SchedulePage:
        if scheduler is None:
            raise HTTPException(status_code=503, detail="the scheduler is not running")
        try:
            scheduler.store.update(schedule_id, body.updates)
            scheduler.reload()
        except schedule_module.ScheduleError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        runtime_store.audit("schedule", "update", {"id": schedule_id, **body.updates})
        return schedule_page()

    @app.get("/schedules/{schedule_id}/runs")
    async def read_schedule_runs(schedule_id: int, limit: int = 20) -> dict[str, Any]:
        if scheduler is None:
            raise HTTPException(status_code=503, detail="the scheduler is not running")
        try:
            return {"executions": scheduler.store.executions(schedule_id, limit=limit)}
        except schedule_module.ScheduleError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/voice/speech")
    async def read_speech_settings() -> dict[str, Any]:
        """How the recogniser should be built, asked for by the Agent.

        The same hole the voice had and the wake word before it: the Agent is a
        separate process whose environment is fixed when the desktop spawns it,
        so choosing the graphics card in Settings wrote to something that
        process never reads. The log kept saying `parakeet ready on cpu` after
        the setting had been changed, which reads as a setting that does
        nothing.
        """
        from marvi_gateway.wake import DEVICE_SETTING

        from . import language, recognisers

        return {
            "engine": recognisers.selected(),
            "device": os.environ.get("MARVI_STT_DEVICE", "").strip().lower() or "cpu",
            "chunk": os.environ.get("MARVI_STT_CHUNK", "").strip() or "2.0",
            "lookahead": os.environ.get("MARVI_STT_LOOKAHEAD", "").strip() or "2.0",
            "microphone": os.environ.get(DEVICE_SETTING, "").strip(),
            "stt_language": language.understand(),
            "tts_language": language.speak(),
            # The sentence, not the code. Worded once here and used verbatim by
            # the Agent: the same rule written out in two packages is two rules
            # that drift, which is how voice and chat ended up with different
            # tool lists in the first place.
            "reply_instruction": language.reply_instruction(),
            # What she is made of. A memory that asks for a language the voice
            # cannot pronounce needs an answer, not a silent switch.
            "architecture": language.architecture(),
        }

    @app.get("/memory/settings")
    async def read_memory_settings() -> dict[str, Any]:
        """How memory is written and, later, how it will be searched.

        The auxiliary role is named here as well as on the Models page, because
        the answer to "why did she not remember that" is usually "no model is
        configured for it" and that is worth saying where memory is configured.
        """
        from . import embedding, memory_providers, rephrasing

        return {
            **memory_providers.describe(),
            "embedding": embedding.describe(),
            # Off by default: it is a model call per memory, and after an
            # import that is several hundred. See `rephrasing.py`.
            "rephrase": rephrasing.enabled(),
            "rephrase_setting": rephrasing.SETTING,
            # On by default, unlike the others: it is paid inside the window
            # the voice path already spends waiting for the user to finish
            # speaking, and what it prevents -- answering from the nearest
            # unrelated memory -- is the failure reported most.
            "reader": reading.enabled(),
            "reader_setting": reading.SETTING,
            # Which model decides what to keep. Already a role; surfaced here so
            # the two settings that make memory work are in one place.
            "role": "memory",
            "role_setting": auxiliary.BY_KEY["memory"].setting,
            "role_configured": bool(auxiliary.configured("memory")),
        }

    @app.put("/memory/settings")
    async def set_memory_settings(update: MemorySettings) -> dict[str, Any]:
        from . import embedding, memory_providers

        values: dict[str, str] = {}
        if update.rephrase is not None:
            from . import rephrasing

            values[rephrasing.SETTING] = "true" if update.rephrase else ""
        if update.reader is not None:
            # Written as an explicit word either way. The default is on, so an
            # empty value would read as "unset" and turn it back on.
            values[reading.SETTING] = "on" if update.reader else "off"
        if update.source is not None:
            if update.source not in embedding.SOURCES:
                raise HTTPException(status_code=400, detail=f"unknown source {update.source!r}")
            values[embedding.SOURCE_SETTING] = update.source
        if update.model is not None:
            values[embedding.MODEL_SETTING] = update.model.strip()
        if update.url is not None:
            values[embedding.URL_SETTING] = update.url.strip()
        if update.key is not None:
            # Written like any other credential and never read back: `describe`
            # reports whether one is set, never what it is.
            values[embedding.KEY_SETTING] = update.key.strip()
        if update.provider is not None:
            if update.provider not in memory_providers.PROVIDERS:
                raise HTTPException(
                    status_code=400, detail=f"unknown memory provider {update.provider!r}"
                )
            values[memory_providers.PROVIDER_SETTING] = update.provider
        if update.user_id is not None:
            values[memory_providers.USER_SETTING] = update.user_id.strip()
        if update.workspace is not None:
            values[memory_providers.WORKSPACE_SETTING] = update.workspace.strip()
        # The provider endpoint/key deliberately share fields with neither the
        # embedding service nor model providers. They carry durable memories,
        # so selecting one must never silently redirect the other.
        if update.provider_url is not None:
            values[memory_providers.URL_SETTING] = update.provider_url.strip()
        if update.provider_key is not None:
            values[memory_providers.KEY_SETTING] = update.provider_key.strip()
        if values:
            provider_config.update(values)
            redactor().refresh()
            runtime_store.audit("memory", "settings", {"changed": sorted(values)})
            # Everything already remembered predates the embedding, so without
            # this switching it on would make only *future* memories findable
            # by meaning -- and the ones worth finding are the old ones.
            #
            # Off the request: indexing a few hundred memories is seconds of
            # CPU, and the settings page should return as soon as the setting
            # is saved.
            if rememberer is not None:
                threading.Thread(
                    target=memory.index_missing,
                    kwargs={"limit": 1000},
                    name="marvi-reindex",
                    daemon=True,
                ).start()
        return await read_memory_settings()

    @app.get("/memory/proposal")
    async def read_proposal() -> dict[str, Any]:
        """What the last turn suggested writing down as a skill, if anything.

        Almost always nothing, and that is the design: this fires when the user
        corrects *how* Marvi works, which is the correction that had nowhere to
        go. Memory holds facts about the world and the prompt is fixed, so
        "stop formatting like that" was forgotten by the next session every
        time.
        """
        return {"proposal": rememberer.proposal if rememberer else None}

    @app.post("/memory/proposal")
    async def settle_proposal(decision: ProposalDecision) -> dict[str, Any]:
        """Accept a proposed skill, or throw it away.

        Accepting writes it. Nothing else does -- a model that could write its
        own instructions is a model that can rewrite its own behaviour, and
        this is the same review the skill store already required.
        """
        from .setup import skill_usage
        from .setup import skills as skills_module

        found = rememberer.proposal if rememberer else None
        if found is None:
            raise HTTPException(status_code=404, detail="nothing is proposed")
        if rememberer is not None:
            rememberer.proposal = None
        if not decision.accept:
            runtime_store.audit("skills", "proposal-declined", {"name": found["name"]})
            return {"written": False, "name": found["name"]}

        target = paths.skills_dir() / found["name"]
        target.mkdir(parents=True, exist_ok=True)
        front = (
            f"---\nname: {found['name']}\n"
            f"description: {found['description'] or found['why']}\n---\n\n"
        )
        (target / "SKILL.md").write_text(front + found["body"], encoding="utf-8")
        # Marked as hers, which is what makes it eligible for the sweep later.
        # A skill the user wrote is theirs and is never swept, however long it
        # goes unread -- its being unused is not evidence it is unwanted.
        skill_usage.mark_mine(found["name"])
        runtime_store.audit(
            "skills", f"proposal-{found['act']}", {"name": found["name"], "why": found["why"]}
        )
        get_logger("gateway").info(
            "skill %s from a conversation: %s", found["act"], found["name"]
        )
        return {"written": True, "name": found["name"], "skills": len(skills_module.installed())}

    def _worker_notes() -> str:
        """One line about what the after-turn worker recorded, or nothing.

        The worker runs off the turn, which is right -- a memory decision must
        not sit in front of a spoken reply -- but it left Marvi unaware that
        anything had been written. She could not say she had noted something,
        and could not be corrected about it while the user still remembered
        saying it. This closes that loop on the next turn, at the cost of one
        sentence.
        """
        notes = rememberer.take_notes() if rememberer else []
        if not notes:
            return ""
        return (
            "Since the last thing you said, you wrote down: "
            + "; ".join(notes)
            + ". Mention it only if it is relevant or the user asks what you "
            "remember; if they say it is wrong, correct it with memory_forget "
            "or memory_remember."
        )

    @app.get("/voice/vocabulary")
    async def voice_vocabulary() -> dict[str, Any]:
        """Proper nouns the recogniser has no way to know.

        Measured on this machine: both Parakeet models got every ordinary
        English word right and every proper noun wrong -- NeuDocs as "new
        docs", Marvi as "Marvey", Shereef as "Sheriff". No bigger model fixes
        that, because the words are in neither vocabulary and `onnx-asr`
        exposes no way to add them before decoding.

        They *are* in the memory graph, named by the dreamer from what Marvi
        has been told, which makes this list free.
        """
        from . import vocabulary

        return {"terms": vocabulary.terms(memory, identity)}

    @app.get("/memory/recall")
    async def recall_memory(
        text: str = "", limit: int = 5, read: bool = False
    ) -> dict[str, Any]:
        """What Marvi already knows that bears on this message.

        Published so voice can have it. Chat called its own copy on every turn
        and voice had nothing -- the spoken surface could only reach memory by
        deciding to call a tool, so anything it had been told and not asked
        about was, in practice, forgotten. Asked her own name, Marvi did not
        look it up; she wrote it down again, five times.
        """
        if memory is None or not context_policy.allows("memory"):
            return {"block": ""}
        # On a worker thread: an embedding and a search, and on the loop it
        # held up every other request -- the "event loop was blocked" lines.
        block = await anyio.to_thread.run_sync(
            lambda: memory.recall_block(text, limit=max(1, min(limit, 20)))
        )
        # `read` is asked for only by the speculative prefetch, never by the
        # live fallback on the critical path -- see `reading`. A model reading
        # the memories answers the questions the search ranks wrongly (top-1
        # was right 4 times in 8; the top five held every answer) and, unlike a
        # search, can say it does not know. It costs ~600ms, which fits inside
        # the prefetch window on 98% of real turns and inside no turn at all if
        # it were asked for here unconditionally.
        if read and reading.enabled():
            # Bounded. "~600ms" is the healthy case; with the provider refusing
            # (402, out of credits) and falling back model by model it took 9
            # and 11 seconds, and a prefetch that late is no prefetch at all.
            # Past the bound the search alone is returned, which is what the
            # turn had before reading existed.
            with anyio.move_on_after(READING_BUDGET_SECONDS):
                found = await anyio.to_thread.run_sync(
                    lambda: memory.search(text, limit=reading.WIDTH), abandon_on_cancel=True
                )
                answered = await anyio.to_thread.run_sync(
                    lambda: reading.block(cognition, text, found), abandon_on_cancel=True
                )
                if answered:
                    block = answered + chr(10) * 2 + block if block else answered
        # Carried on the recall the turn already asks for, rather than a second
        # request: it belongs to the same moment and a separate round trip in
        # front of a spoken reply is latency for one sentence.
        if notes := _worker_notes():
            block = block + chr(10) * 2 + notes if block else notes
        return {"block": block if context_policy.allows("memory") else ""}

    @app.post("/session/ended", status_code=202)
    async def session_ended(body: dict[str, Any]) -> dict[str, Any]:
        """A spoken session finished; keep one line about what it was about.

        202 and nothing else: the caller is a worker shutting down, and the
        summary is for the *next* session. Nothing waits for it.
        """
        exchanges = [
            (str(row.get("user") or ""), str(row.get("assistant") or ""))
            for row in (body.get("exchanges") or [])
            if isinstance(row, dict)
        ]
        if not exchanges or not continuity.enabled():
            return {"kept": False}

        # On a thread, like the memory worker beside it: the summary is a
        # model call and the caller is a worker on its way out.
        import threading

        threading.Thread(
            target=lambda: continuity.remember(continuity.summarise(cognition, exchanges)),
            daemon=True,
            name="marvi-session-note",
        ).start()
        return {"kept": True}

    @app.post("/memory/observe", status_code=202)
    async def observe_turn(turn: ObservedTurn) -> dict[str, Any]:
        """A finished exchange, for the memory worker to think about later.

        202 and nothing else: the caller is a surface that has just answered
        somebody, and whether a fact gets kept is not something they should
        wait to find out.
        """
        if rememberer is None:
            return {"queued": False, "detail": "no memory worker in this Gateway"}
        return {"queued": rememberer.observe(turn.user, turn.assistant)}

    @app.get("/language")
    async def read_language() -> dict[str, Any]:
        """Which language Marvi listens in, and which she answers in.

        Reports whether the recognition setting is a lock or a preference,
        because that is the honest part: only English has a model that cannot
        produce anything else.
        """
        from . import language
        from .setup import catalog

        page = language.describe()
        # Whether the English-only recogniser is actually on disk. Selecting
        # English without it silently falls back to the multilingual model,
        # and a settings page that does not say so is the setting lying.
        page["english_model_installed"] = catalog.installed_english_stt()
        return page

    @app.put("/language")
    async def set_language(update: LanguageUpdate) -> dict[str, Any]:
        from . import language

        values: dict[str, str] = {}
        if update.understand is not None:
            if update.understand not in (language.ANY, "en", *language.RECOGNISED):
                raise HTTPException(
                    status_code=400, detail=f"unknown language {update.understand!r}"
                )
            values[language.UNDERSTAND_SETTING] = update.understand
        if update.speak is not None:
            if update.speak not in language.speakable():
                # Refused rather than accepted and ignored: a language with no
                # voice comes out as English phonemes reading foreign words.
                raise HTTPException(
                    status_code=400,
                    detail=f"no installed voice speaks {update.speak!r}",
                )
            values[language.SPEAK_SETTING] = update.speak
        if values:
            provider_config.update(values)
            runtime_store.audit("language", "settings", {"changed": sorted(values)})
        return await read_language()

    @app.get("/workspace")
    async def read_workspace() -> dict[str, Any]:
        """Where the file tools may reach, and what is refused to all of them.

        The built-in rules come back with it. A deny list with invisible
        entries is one nobody can reason about, and the first time an invisible
        entry bites it reads as a bug rather than as a rule.
        """
        from . import filepolicy

        page = filepolicy.describe()
        page["tools"] = {
            "read": ["file_read", "file_list"],
            "write": ["file_write", "file_edit", "file_delete"],
        }
        return page

    @app.put("/workspace")
    async def set_workspace(update: WorkspaceUpdate) -> dict[str, Any]:
        """Change the reach, the root, or the blacklist.

        Written through the same settings store as everything else, so it
        applies to the running Gateway rather than at the next restart -- which
        matters more here than usual, because the first thing anyone does after
        changing this is try the tool that was refused.
        """
        from . import filepolicy

        values: dict[str, str] = {}
        if update.root is not None:
            root = update.root.strip()
            if root and not Path(root).expanduser().is_dir():
                # A root that does not exist is a trap: every tool refuses and
                # the settings page says it is configured.
                raise HTTPException(status_code=400, detail=f"{root} is not a folder")
            values[filepolicy.ROOT_SETTING] = str(Path(root).expanduser()) if root else ""
        for scope, setting in (
            (update.read_scope, filepolicy.READ_SETTING),
            (update.write_scope, filepolicy.WRITE_SETTING),
        ):
            if scope is not None:
                if scope not in filepolicy.SCOPES:
                    raise HTTPException(status_code=400, detail=f"unknown scope {scope!r}")
                values[setting] = scope
        if update.secret_access is not None:
            from . import credentials

            if update.secret_access not in credentials.LEVELS:
                raise HTTPException(
                    status_code=400, detail=f"unknown level {update.secret_access!r}"
                )
            values[credentials.SETTING] = update.secret_access
        if update.blacklist is not None:
            entries = [entry.strip() for entry in update.blacklist if entry.strip()]
            if any(filepolicy.SEPARATOR in entry for entry in entries):
                raise HTTPException(
                    status_code=400,
                    detail=f"a path may not contain {filepolicy.SEPARATOR!r}",
                )
            values[filepolicy.BLACKLIST_SETTING] = filepolicy.SEPARATOR.join(entries)

        if values:
            provider_config.update(values)
            runtime_store.audit("workspace", "settings", {"changed": sorted(values)})
        return await read_workspace()

    @app.get("/auxiliary")
    async def read_auxiliary() -> dict[str, Any]:
        """Which model does which job, and what is on offer for each.

        The provider list comes back with it so the page can build a picker
        without a second call, and so it can only offer providers that are
        actually configured.
        """
        from .providers import configured_profiles

        available = [
            {"name": profile.name, "label": profile.label()} for profile in configured_profiles()
        ]
        return auxiliary.status(available)

    @app.get("/room/presence")
    async def read_presence() -> dict[str, Any]:
        """Who is in the room, with every signal that went into the answer.

        The signals come back with it deliberately: "presence: false" told
        nobody which sensor said so, or whether anything disagreed.
        """
        from . import presence
        from .providers import ProviderClient

        if sidecar is None:
            return {"present": False, "who": "unknown", "why": "no room sidecar", "signals": []}
        try:
            state = (sidecar.state() or {}).get("state") or {}
        except RoomUnavailableError:
            return {
                "present": False,
                "who": "unknown",
                "why": "the room is unreachable",
                "signals": [],
            }
        return await anyio.to_thread.run_sync(
            lambda: presence.read(state, client=ProviderClient()).as_dict()
        )

    @app.get("/room/vision/faces")
    async def read_face_library() -> dict[str, Any]:
        """Who the camera knows, and who is waiting to be named."""
        if sidecar is None:
            return {"ok": False, "detail": "no room sidecar", "people": [], "pending": []}
        return await anyio.to_thread.run_sync(lambda: room_module.faces(sidecar))

    @app.get("/plugins", response_model=PluginPage)
    async def read_plugins() -> PluginPage:
        return plugin_page()

    @app.post("/plugins/{name}/install", response_model=PluginPage)
    async def install_plugin(name: str) -> PluginPage:
        """Clone a plugin and install its dependencies.

        A plugin's code runs inside the Gateway and its dependencies land in the
        Gateway's environment, which is why this is a button the user presses
        and not something setup does quietly. The confirmation is the UI's.
        """
        source = plugins_module.source_for(REPO_ROOT, name)
        if source is None:
            raise HTTPException(status_code=404, detail=f"unknown plugin {name}")
        try:
            async with plugin_update_lock:
                detail = await anyio.to_thread.run_sync(
                    lambda: plugins_module.install(
                        source,
                        REPO_ROOT,
                        on_updated=lambda: restart_plugin(name),
                    )
                )
        except plugins_module.PluginError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        runtime_store.audit("plugin", "install", {"plugin": name, "detail": detail})
        return plugin_page()

    @app.post("/plugins/{name}/update", response_model=PluginPage)
    async def update_plugin(name: str) -> PluginPage:
        try:
            async with plugin_update_lock:
                detail = await anyio.to_thread.run_sync(
                    lambda: plugins_module.update(
                        name,
                        REPO_ROOT,
                        on_updated=lambda: restart_plugin(name),
                    )
                )
        except plugins_module.PluginError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        runtime_store.audit("plugin", "update", {"plugin": name, "detail": detail})
        return plugin_page()

    @app.post("/plugins/{name}/remove", response_model=PluginPage)
    async def remove_plugin(name: str) -> PluginPage:
        try:
            detail = plugins_module.remove(name)
        except plugins_module.PluginError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        runtime_store.audit("plugin", "remove", {"plugin": name, "detail": detail})
        return plugin_page()

    @app.get("/setup", response_model=SetupPage)
    async def read_setup() -> SetupPage:
        """What is installed, what is missing, and how big the gap is."""
        return setup_page()

    @app.post("/setup/{name}/install", response_model=SetupPage)
    async def install_component(name: str) -> SetupPage:
        component = setup_module.get(REPO_ROOT, name)
        if component is None:
            raise HTTPException(status_code=404, detail=f"unknown component {name}")
        import anyio

        def note(name: str, file: str, done: int, total: int) -> None:
            # Written from the worker thread and read by whatever polls /setup.
            # A dict assignment is atomic enough for a progress readout, and a
            # lock here would be a lock held across a multi-gigabyte download.
            _install_progress[name] = {
                "file": file,
                "bytes_done": done,
                "bytes_total": total,
            }

        # Gigabytes on a worker thread: blocking the event loop would stall the
        # health endpoint the shell polls every two seconds.
        try:
            outcome = await anyio.to_thread.run_sync(
                lambda: setup_module.install(component, REPO_ROOT, progress=note)
            )
        finally:
            # Cleared whatever happened, or a failed download leaves the page
            # showing a bar that will never move again.
            _install_progress.pop(name, None)
        runtime_store.audit("setup", "install", outcome.as_dict())
        return setup_page()

    @app.post("/setup/{name}/remove", response_model=SetupPage)
    async def remove_component(name: str) -> SetupPage:
        component = setup_module.get(REPO_ROOT, name)
        if component is None:
            raise HTTPException(status_code=404, detail=f"unknown component {name}")
        outcome = setup_module.remove(component, REPO_ROOT)
        runtime_store.audit("setup", "remove", outcome.as_dict())
        return setup_page()

    @app.get("/setup/first-run")
    async def first_run() -> dict[str, Any]:
        """What is left before Marvi is useful, and what is merely nice."""
        from .setup import firstrun

        return firstrun.status(REPO_ROOT)

    @app.get("/setup/hardware")
    async def setup_hardware() -> dict[str, Any]:
        """What Marvi found, and whether it needs to ask about it."""
        from .setup import hardware

        return hardware.question()

    @app.put("/setup/hardware")
    async def choose_hardware(answer: GpuAnswer) -> dict[str, Any]:
        from .setup import hardware

        hardware.remember(answer.use_gpu)
        runtime_store.audit("setup", "gpu", {"use_gpu": answer.use_gpu})
        return hardware.question()

    @app.get("/mcp")
    async def list_mcp() -> dict[str, Any]:
        from .setup import mcp

        return {"servers": mcp.status()}

    @app.post("/mcp/prepare")
    async def prepare_mcp(request: McpPrepare) -> dict[str, Any]:
        """Describe what would run. Writes nothing, starts nothing."""
        from .setup import mcp

        return mcp.prepare(request.name, request.command, request.args, request.env)

    @app.post("/mcp/add")
    async def add_mcp(request: McpApprove) -> dict[str, Any]:
        from .setup import mcp

        result = mcp.add(request.token)
        runtime_store.audit("setup", "mcp-add", result)
        return result

    @app.post("/mcp/{name}/test")
    async def test_mcp(name: str) -> dict[str, Any]:
        import anyio

        from .setup import mcp

        server = mcp.read().get(name)
        if server is None:
            raise HTTPException(status_code=404, detail=f"no server named {name}")
        return await anyio.to_thread.run_sync(lambda: mcp.test(server))

    @app.get("/personas")
    async def list_personas() -> dict[str, Any]:
        """Who Marvi can be, and who she is being. See `personas`."""
        from . import personas

        return {"chosen": personas.chosen(), "available": personas.available()}

    @app.post("/personas")
    async def choose_persona(body: dict[str, Any]) -> dict[str, Any]:
        """Pick one. An unknown name leaves the choice alone."""
        from . import personas

        wanted = str(body.get("name") or "").strip().lower()
        if wanted not in {one["name"] for one in personas.available()}:
            raise HTTPException(status_code=400, detail=f"no persona called {wanted!r}")
        provider_config.update({personas.SETTING: wanted})
        os.environ[personas.SETTING] = wanted
        runtime_store.audit("persona", "chosen", {"name": wanted})
        return {"chosen": personas.chosen(), "available": personas.available()}

    @app.get("/context")
    async def read_context(
        surface: str = "voice", deferred: bool = False, brief: bool = False
    ) -> dict[str, Any]:
        """Prompt context the voice worker cannot build for itself.

        Voice assembles its own instructions in the Agent process and so was
        missing everything that lives here: which skills exist, where Marvi is
        installed. `/tools` already exists for exactly this reason -- voice had
        seven tools and chat had seventeen until the catalogue was published
        rather than duplicated -- and this is the same fix for prompt text.

        Blocks rather than one string, so the caller decides what to use.

        `deferred` says the caller is holding tool schemas back, so the block
        that explains how to reach them is added. Asked for rather than
        assumed: the Agent owns that decision, and a prompt describing a
        request that does not exist is a prompt the model has to disagree with
        to be right.
        """
        blocks = {"situation": selfaware.situation() if context_policy.allows("system") else ""}
        # Who Marvi is and who she is talking to, which voice never had.
        #
        # `identity.py` states the contract in its own docstring -- "`USER.md`
        # is what is true on every turn", and "every token in these files is
        # paid on every turn, including the latency-critical voice path" -- and
        # the voice path was the one surface that never received them. Chat
        # composed them into its system prompt; the Agent builds its own
        # instructions in another process and got neither.
        #
        # The visible cost: asked her name, Marvi did not know it, so she wrote
        # it into memory instead. She wrote it five times, once per correction,
        # because a name misheard is a name re-remembered. It was in `USER.md`
        # the whole time.
        who = identity.read()
        # Her character comes from the chosen persona.
        #
        # `SOUL.md` used to be the single shipped character and the only one
        # there could be: "Silence is the default and it is not failure" is a
        # position, held on purpose, and it is why she answers "hi" with "hi".
        # That text is now `personas.silent`, one option among several, and
        # which one is in force belongs to whoever is being talked to.
        #
        # `SOUL.md` is the fallback rather than the source: it is still seeded
        # into the user's home and still read when the persona files are
        # missing, so an install without them behaves exactly as it did.
        #
        # The surface matters as much as the choice. "Never use Markdown" is
        # right in a room and wrong in a chat window, where a table is often
        # the clearest answer there is -- see `personas.FOR_CHAT`.
        from . import personas

        if said := personas.for_surface(surface, REPO_ROOT):
            blocks["soul"] = said
        elif who.soul:
            blocks["soul"] = who.soul
        if who.user:
            # Named, because the Agent appends these to its instructions and an
            # unlabelled block of prose about a person reads as a note rather
            # than as standing fact.
            blocks["user"] = (
                "About the person you are talking to. This is true on every "
                "turn -- do not look it up, and do not write it into memory.\n\n"
                + who.user
            )
        # What the last conversation was about. Voice starts every session with
        # an empty context, so hanging up and calling back made Marvi a
        # stranger to the thing she had been discussing a minute earlier --
        # memory holds facts and is told not to store that a conversation
        # happened, which is right and leaves exactly this hole.
        # Who she is talking to, before anyone says a keyword. `continuity` is
        # what the last conversation was about; this is what is true about the
        # person across all of them. Without it recall is the only way anyone
        # reaches the store, so a turn that asks nothing retrievable -- "how
        # are we doing?" -- is answered by someone who has never met them.
        #
        # Read from disk here and rebuilt on a background thread, so no turn
        # ever waits for the model call that writes it.
        if context_policy.allows("memory") and (standing_text := standing.block()):
            blocks["standing"] = standing_text
        # Guarded: a Gateway built without a memory provider still serves
        # `/context`, and the brief it cannot rebuild is the one already on
        # disk rather than a 500 on the request that carries the persona.
        if memory is not None and context_policy.allows("memory"):
            standing.ensure(memory.local.store, cognition)
        if context_policy.allows("continuity") and (carry := continuity.block()):
            blocks["continuity"] = carry
        # What is true right now: the room, the desktop, and what they have
        # been doing today.
        #
        # The Mind read all of this to decide whether to interrupt, and Marvi
        # -- the one actually talking -- read none of it. The pieces reached
        # her by separate paths when they reached her at all, so the same
        # question got a different answer depending on which tool the model
        # happened to think of. Composed from what the Gateway already holds,
        # so no spoken turn waits on a sensor.
        with contextlib.suppress(Exception):
            snapshot = sidecar.snapshot() if sidecar is not None and context_policy.room_allowed() else None
            seeing = activity.world_context() if context_policy.allows("activity") and activity.available() else None
            if world := worldnow.describe(
                snapshot,
                seeing,
                recent_apps=activity.used_today() if context_policy.allows("activity") and activity.available() else None,
            ):
                blocks["world"] = world
        # Connectors page polls, so no turn waits on Composio.
        if accounts is not None and accounts.available():
            try:
                blocks["accounts"] = connected_accounts.describe(accounts.cached_connections()) if context_policy.allows("accounts") else ""
            except Exception as exc:  # pragma: no cover - depends on the provider
                get_logger("gateway").info("could not list connected accounts: %s", exc)
        try:
            from .setup import skills as skills_module

            blocks["skills"] = skills_module.advertise() if context_policy.allows("skills") else ""
        except Exception as exc:  # pragma: no cover - depends on what is on disk
            get_logger("gateway").warning("skill catalogue unavailable: %s", exc)
            blocks["skills"] = ""
        if deferred:
            # How to reach a tool whose schema is not in the request.
            #
            # Ported from how Claude Code prompts `ToolSearch`: the deferred
            # names stay visible, the search to run is named per area, and the
            # model is forbidden from asserting a missing capability out of
            # general knowledge. That last rule is the one Marvi needed --
            # deferral was measured, produced twenty-three refusals of things
            # she can do, and was switched off.
            from . import prompts

            core = toolsearch.core_tools()
            listed = chr(10).join(
                f"- **{label}** -- search `{word}`: {', '.join(names)}"
                for label, word, names in toolsearch.by_area(
                    [spec.name for spec in tool_registry if spec.name not in core]
                )
            )
            heading = "## What is there, and the word that finds it"
            blocks["tools_deferred"] = prompts.text(
                "deferred-tools",
                AREAS=f"{heading}{chr(10) * 2}{listed}" if listed else "",
            )
        if brief:
            # Lazy loading: every tool is callable, most with one sentence and
            # no argument list. Never both this and `deferred` -- see
            # `GatewayTools.briefly_loaded`.
            from . import prompts

            blocks["tools_brief"] = prompts.text("lazy-tools")
        return {"blocks": ordered_context_blocks(blocks),
                "memory_allowed": context_policy.allows("memory")}

    @app.get("/skills")
    async def list_skills() -> dict[str, Any]:
        from .setup import skill_usage, skills

        rows = [s.as_dict() for s in skills.installed()]
        # Use, state and provenance beside each. Without it the page can list
        # what exists and nothing else -- not which are earning their line in
        # the prompt, not which Marvi wrote herself, not which are about to be
        # swept.
        usage = skill_usage.describe([row["name"] for row in rows])
        for row in rows:
            row["usage"] = usage.get(row["name"], {})
        return {
            "skills": rows,
            "archived": skill_usage.archived(),
            "trusted_sources": list(skills.trusted_sources()),
            "trusted_setting": skills.TRUSTED_SOURCES_SETTING,
        }

    @app.post("/skills/{name}/pin")
    async def pin_skill(name: str, request: SkillPin) -> dict[str, Any]:
        """Opt a skill out of the sweep, or back into it."""
        from .setup import skill_usage

        return {"name": name, **skill_usage.set_pinned(name, request.pinned)}

    @app.post("/skills/{name}/archive")
    async def archive_skill(name: str) -> dict[str, Any]:
        """Move it aside. Never a delete -- `restore` is the whole reason this
        is allowed to happen automatically at all."""
        from .setup import skill_usage

        moved = skill_usage.archive(name)
        if moved:
            runtime_store.audit("setup", "skill-archive", {"name": name})
        return {"archived": moved, "name": name}

    @app.post("/skills/{name}/restore")
    async def restore_skill(name: str) -> dict[str, Any]:
        from .setup import skill_usage

        return {"restored": skill_usage.restore(name), "name": name}

    @app.post("/skills/sweep")
    async def sweep_skills() -> dict[str, Any]:
        """Archive Marvi's own skills that nobody has used in a long time.

        Beside the memory passes because it is the same kind of job: periodic,
        conservative, and about what to stop carrying. It runs on a schedule
        too; this is here because a background job nobody can trigger is a
        background job nobody can tell is working.
        """
        from .setup import skill_usage

        result = skill_usage.sweep()
        if result["archived"]:
            runtime_store.audit("setup", "skill-sweep", result)
        return result

    @app.get("/skills/store")
    async def browse_skills(refresh: bool = False) -> dict[str, Any]:
        """Everything the configured sources offer. Reads only.

        Cached: building it is one request per repository plus one per skill,
        which was 488 requests and 114 seconds against a caller that gives up
        at sixty. `refresh=true` is the button that pays for it deliberately.
        """
        import anyio

        from .setup import store

        rows = await anyio.to_thread.run_sync(
            lambda: store.catalogue(REPO_ROOT, refresh=refresh)
        )
        return {"skills": rows, "sources": [s.repo for s in store.sources(REPO_ROOT)]}

    @app.post("/skills/review")
    async def review_skill(request: SkillInstall) -> dict[str, Any]:
        """Fetch and describe a skill without installing it."""
        import anyio

        from .setup import store

        return await anyio.to_thread.run_sync(
            lambda: store.review_remote(REPO_ROOT, request.repo, request.path, tool_registry)
        )

    @app.post("/skills/install")
    async def install_skill(request: SkillConfirm) -> dict[str, Any]:
        from .setup import store

        result = store.install_reviewed(request.staged)
        runtime_store.audit("setup", "skill-install", result)
        return result

    @app.delete("/skills/{name}")
    async def remove_skill(name: str) -> dict[str, Any]:
        from .setup import skills

        result = skills.remove(name)
        runtime_store.audit("setup", "skill-remove", result)
        return result

    @app.get("/paths")
    async def show_paths() -> dict[str, str]:
        return paths.describe()

    @app.get("/logs", response_model=LogPage)
    async def read_logs(subsystem: str = "errors", lines: int = 300) -> LogPage:
        """The tail of one log file.

        `errors` by default, because that is the file that answers the question
        people actually have. Already redacted on the way to disk, so there is
        nothing further to strip here.
        """
        return LogPage(
            subsystem=subsystem,
            lines=tail(subsystem, lines=max(1, min(lines, 2000))),
            available=available_logs(),
            directory=str(logs_dir()),
        )

    def tool_catalogue() -> list[dict[str, Any]]:
        """Every tool, in the shape `/tools` publishes. One builder, so what
        the search ranks is exactly what a caller would have been sent."""
        schemas = {row["name"]: row["parameters"] for row in schemas_from_registry(tool_registry)}
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "sensitive": spec.sensitive,
                "arguments": sorted(spec.arguments),
                "optional": sorted(spec.optional),
                "input_schema": schemas.get(spec.name, {}),
                # Which tools a surface should load up front. Decided here
                # rather than in each surface, so voice and chat cannot drift
                # into different ideas of what is always available.
                "core": spec.name in toolsearch.core_tools(),
            }
            for spec in tool_registry
        ]

    @app.get("/tools", response_model=ToolCatalog)
    async def list_tools() -> ToolCatalog:
        return ToolCatalog(tools=[ToolDescription(**row) for row in tool_catalogue()])

    @app.post("/tools/{name}", response_model=ToolInvocation)
    async def call_tool(name: str, call: ToolCall, http_request: Request) -> ToolInvocation:
        if name.startswith(("browser_", "computer_")) or name in {"get_location", "get_local_time", "get_weather"}:
            localauth.guard(http_request)
        try:
            spec = tool_registry.get(name)
        except UnknownToolError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        try:
            arguments = tool_registry.validate(spec, call.arguments)
        except InvalidArgumentsError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        runtime_store.audit("requested", spec.name, arguments)

        write_key: str | None = None
        if spec.is_external(arguments):
            write_key = runtime_store.external_write_key(spec.name, arguments, call.idempotency_key)
            already_done, previous = runtime_store.completed_external_write(write_key)
            if already_done:
                # Checked before confirmation on purpose: the action already
                # happened, so asking again would be a second decision about a
                # thing that is already done.
                runtime_store.audit("deduplicated", spec.name, arguments)
                return ToolInvocation(
                    status="executed",
                    tool=spec.name,
                    result=previous,
                    deduplicated=True,
                    runtime=current_status(),
                )

        if spec.is_sensitive(arguments) and not runtime_store.assistant.yolo:
            request = runtime_store.issue_confirmation(
                tool=spec.name,
                arguments=arguments,
                action=spec.description,
                detail=spec.summary(arguments),
                write_key=write_key,
            )
            runtime_store.audit("confirmation_required", spec.name, arguments)
            return ToolInvocation(
                status="confirmation_required",
                tool=spec.name,
                token=request.token,
                runtime=current_status(),
            )

        return await run_tool_off_the_loop(spec, arguments, write_key)

    @app.post("/confirmations/{token}", response_model=ToolInvocation)
    async def resolve_confirmation(token: str, decision: ConfirmationDecision, http_request: Request) -> ToolInvocation:
        localauth.guard(http_request)
        try:
            pending = runtime_store.take_confirmation(token, decision.arguments)
        except ArgumentsMutatedError as exc:
            raise HTTPException(
                status_code=409, detail="confirmation arguments do not match"
            ) from exc
        except TokenRejectedError as exc:
            raise HTTPException(status_code=404, detail="confirmation not found") from exc

        # A sub-agent may be the one waiting on this token; it is told the
        # outcome, since this path runs the action rather than the sub-agent.
        subagent_runner.settling(token)
        spec = tool_registry.get(pending.tool)
        if decision.decision == "deny":
            runtime_store.audit("denied", pending.tool, pending.arguments)
            runtime_store.settle_confirmation(
                token, caption="Action denied", action=spec.description
            )
            subagent_runner.settled(token, {"status": "denied"})
            return ToolInvocation(status="denied", tool=pending.tool, runtime=current_status())

        runtime_store.audit("approved", pending.tool, pending.arguments)
        runtime_store.settle_confirmation(token, caption="Action approved", action=spec.description)
        ran = await run_tool_off_the_loop(spec, pending.arguments, pending.write_key)
        subagent_runner.settled(token, ran.model_dump(exclude={"runtime"}))
        return ran

    @app.get("/checkpoints")
    async def list_checkpoints(limit: int = 20) -> dict[str, Any]:
        """Files Marvi changed, newest first, for the Activity page."""
        from .workspace import Workspace

        return {"checkpoints": Workspace().list_checkpoints("", max(1, min(limit, 100)))}

    @app.post("/checkpoints/{checkpoint_id}/restore")
    async def restore_checkpoint(checkpoint_id: str, http_request: Request) -> dict[str, Any]:
        """Put one file back. The user pressing Restore is the authority here --
        this is not the model reaching for `file_restore`, so it needs no
        confirmation token, only the local guard that keeps a web page out."""
        from . import checkpoints as checkpoint_store
        from .workspace import Workspace, WorkspaceRefusedError

        localauth.guard(http_request)
        row = next(
            (one for one in checkpoint_store.listing(None, checkpoint_store.KEEP)
             if one["id"] == checkpoint_id),
            None,
        )
        if row is None:
            raise HTTPException(status_code=404, detail="no such checkpoint")
        workspace_now = Workspace()
        try:
            restored = workspace_now.restore(row["path"], checkpoint_id)
        except WorkspaceRefusedError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        runtime_store.audit("restored", "file_restore", {"path": row["path"], "checkpoint": checkpoint_id})
        return restored

    # -- the board ------------------------------------------------------------

    def run_tool_for_automation(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """One automation's action, through the same door every tool uses.

        Confirm mode still asks, YOLO still does not, the audit log still
        records it. An automation is a way to *ask* for a tool call without
        typing it, never a way around the rules that govern one.
        """
        spec = tool_registry.get(name)
        checked = tool_registry.validate(spec, arguments)
        runtime_store.audit("requested", spec.name, checked, detail="automation")
        if spec.is_sensitive(checked) and not runtime_store.assistant.yolo:
            request = runtime_store.issue_confirmation(
                tool=spec.name,
                arguments=checked,
                action=spec.description,
                detail=f"{spec.summary(checked)} (an automation asked)",
            )
            return {"status": "confirmation_required", "token": request.token}
        return {"status": "executed", "result": tool_registry.execute(spec, checked)}

    rules.call = run_tool_for_automation

    @app.get("/jobs")
    async def list_jobs(after: int = -1) -> dict[str, Any]:
        """The board. With `after`, waits for the next change before answering.

        The window holds this open rather than polling on a timer: a board that
        repaints every two seconds is one nobody can read while it changes.
        """
        if after >= 0:
            await anyio.to_thread.run_sync(lambda: jobs_store.wait(after))
        return jobs_store.board()

    @app.get("/jobs/{job_id}")
    async def read_job(job_id: str) -> dict[str, Any]:
        try:
            return jobs_store.get(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/jobs")
    async def make_job(body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        return jobs_store.add(
            str(body.get("title") or ""),
            str(body.get("body") or ""),
            assignee=str(body.get("assignee") or "owner"),
            created_by="owner",
        )

    @app.patch("/jobs/{job_id}")
    async def change_job(job_id: str, body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        try:
            if "title" in body or "body" in body:
                jobs_store.edit(job_id, body.get("title"), body.get("body"))
            if status := str(body.get("status") or ""):
                return jobs_store.set_status(job_id, status, str(body.get("reason") or ""))
            return jobs_store.get(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.delete("/jobs/{job_id}")
    async def drop_job(job_id: str, http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        return {"removed": jobs_store.remove(job_id)}

    @app.post("/jobs/{job_id}/comments")
    async def comment_on_job(
        job_id: str, body: dict[str, Any], http_request: Request
    ) -> dict[str, Any]:
        """A comment. On a live card it is also a steer -- the owner's words
        reach the job that is running rather than sitting under it."""
        localauth.guard(http_request)
        try:
            return jobs_store.comment(job_id, str(body.get("body") or ""), "owner")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # -- automations ------------------------------------------------------------

    @app.get("/automations")
    async def list_automations() -> dict[str, Any]:
        return {"automations": rules.all(), "triggers": list(automations_module.TRIGGERS)}

    @app.post("/automations")
    async def make_automation(body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        try:
            return rules.add(
                str(body.get("name") or ""),
                str(body.get("trigger") or ""),
                str(body.get("action") or ""),
                body.get("arguments") or {},
                body.get("match") or {},
                enabled=bool(body.get("enabled")),
                proposed_by="owner",
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.patch("/automations/{rule_id}")
    async def change_automation(
        rule_id: str, body: dict[str, Any], http_request: Request
    ) -> dict[str, Any]:
        localauth.guard(http_request)
        try:
            return rules.set_enabled(rule_id, bool(body.get("enabled")))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/automations/{rule_id}")
    async def drop_automation(rule_id: str, http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        return {"removed": rules.remove(rule_id)}

    @app.post("/automations/{rule_id}/run")
    async def run_automation(
        rule_id: str, body: dict[str, Any], http_request: Request
    ) -> dict[str, Any]:
        """Fire one rule by hand, with a made-up event: the dry run."""
        localauth.guard(http_request)
        try:
            rule = rules.get(rule_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        done = await anyio.to_thread.run_sync(
            lambda: rules.fire(rule["trigger"], dict(body.get("event") or {}), rule_id=rule_id)
        )
        return {"ran": done}

    @app.post("/hooks/{rule_id}")
    async def fire_webhook(rule_id: str, body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        """A local program setting off one rule.

        The secret is the whole authentication, and the payload is untrusted:
        it can fill fields the rule declared and nothing else.
        """
        secret = http_request.headers.get("x-marvi-secret", "")
        rule = rules.by_secret(rule_id, secret)
        if rule is None:
            raise HTTPException(status_code=404, detail="no such hook")
        done = await anyio.to_thread.run_sync(
            lambda: rules.fire("webhook", dict(body or {}), rule_id=rule_id)
        )
        return {"ran": done}

    # -- meetings ---------------------------------------------------------------

    # The same local recogniser a voice note goes through. Nothing about a
    # meeting reaches a provider except the summary, and that one is auxiliary.
    meetings.transcribe = transcribe_for_channel

    @app.get("/meetings")
    async def list_meetings(limit: int = 20) -> dict[str, Any]:
        can, why = audiocapture_module.available()
        return {
            "meetings": meetings.all(limit),
            "now": meetings.now(),
            "consent": meetings.consent(),
            "can_record": can,
            "why_not": why,
            "offer": _meeting_to_offer(),
        }

    def _meeting_to_offer() -> dict[str, Any] | None:
        """A calendar meeting starting now, if one is already known about.

        Reads the Voice page's calendar cache and never fetches. This route is
        polled while the Meetings page is open, and a calendar lookup is a
        network call to somebody else's API -- so an offer appears when Marvi
        happens to know, and never costs a request of its own. A cold cache
        means no offer, which is the right way round: a missing offer is a
        convenience nobody got, and a fetch per poll is a bill.
        """
        if not calendar_cache:
            return None
        _, newest = max(calendar_cache.values(), key=lambda entry: entry[0])
        return meetings_module.due(list(newest.get("events") or []))

    @app.get("/meetings/{meeting_id}")
    async def read_meeting(meeting_id: str) -> dict[str, Any]:
        try:
            return meetings.get(meeting_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/meetings/consent")
    async def accept_meeting_consent(http_request: Request) -> dict[str, Any]:
        """The owner has read the notice. Asked for once, ever."""
        localauth.guard(http_request)
        return meetings.accept_consent()

    @app.post("/meetings")
    async def start_meeting(body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        """Begin recording. The only route that opens a microphone for this."""
        localauth.guard(http_request)
        try:
            return meetings.start(str(body.get("title") or ""), str(body.get("calendar_id") or ""))
        except meetings_module.ConsentNeededError as exc:
            # 428: the request is fine, something has to happen first.
            raise HTTPException(status_code=428, detail=str(exc)) from exc
        except meetings_module.MeetingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/meetings/{meeting_id}/stop")
    async def stop_meeting(meeting_id: str, http_request: Request) -> dict[str, Any]:
        localauth.guard(http_request)
        try:
            return meetings.stop(meeting_id)
        except meetings_module.MeetingError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/meetings/{meeting_id}")
    async def forget_meeting(meeting_id: str, http_request: Request) -> dict[str, Any]:
        """Forget it, recordings included. There is no undo and there is no bin."""
        localauth.guard(http_request)
        return {"removed": meetings.remove(meeting_id)}

    @app.get("/runs")
    async def list_runs(limit: int = 20) -> dict[str, Any]:
        """The most recent turns, with what each one did. See `runs.py`."""
        return {"runs": runs_module.traces(max(1, min(limit, 100)))}

    @app.get("/runs/{trace}")
    async def read_run(trace: str) -> dict[str, Any]:
        rows = runs_module.journal(trace)
        if not rows:
            raise HTTPException(status_code=404, detail="no such run")
        return {"trace": trace, "steps": rows}

    @app.post("/runs/{trace}/replay")
    async def replay_run(trace: str, body: dict[str, Any], http_request: Request) -> dict[str, Any]:
        """Run a recorded turn against a model again, executing nothing.

        Guarded like the other direct actions: a replay spends a model call,
        and the recording it reads is the user's own conversation.
        """
        localauth.guard(http_request)
        answer = await anyio.to_thread.run_sync(
            lambda: runs_module.replay(
                provider_client,
                trace,
                str(body.get("model") or ""),
                str(body.get("provider") or ""),
            )
        )
        if answer.get("error"):
            raise HTTPException(status_code=404, detail=answer["error"])
        return answer

    @app.get("/memory", response_model=MemoryPage)
    async def memory_page(limit: int = 50) -> MemoryPage:
        if memory is None:
            return MemoryPage(total=0, entries=[], summary={})
        return MemoryPage(
            total=memory.count(),
            entries=memory.recent(limit=max(1, min(limit, 200))),
            summary=memory.world_summary(),
        )

    @app.patch("/memory/{memory_id}")
    async def revise_memory(memory_id: int, update: MemoryRevision) -> dict[str, Any]:
        """Correct one memory from the graph, keeping its id.

        Kept rather than replaced because the id is what the premises table
        points at: a conclusion drawn from this memory should survive a typo
        being fixed in it.
        """
        if memory is None:
            return {"revised": False, "detail": "memory is not configured"}
        try:
            return memory.revise(memory_id, update.subject, update.body)
        except SecretInMemoryError as exc:
            return {"revised": False, "detail": str(exc)}

    @app.delete("/memory/{memory_id}")
    async def delete_memory(memory_id: int) -> dict[str, Any]:
        if memory is None:
            return {"forgotten": False}
        gone = memory.forget(memory_id)
        if gone:
            runtime_store.audit("memory", "deleted", {"id": memory_id})
        return {"forgotten": gone, "id": memory_id}

    @app.post("/arc/memory/graph/entity")
    async def edit_entity(update: EntityEdit) -> dict[str, Any]:
        """Rename a thing, or take it out of the graph.

        Both are corrections a person makes by looking: the dreamer names
        entities from whatever the memories called them, so one person can
        arrive twice under two spellings, and a wrong relation is obvious on a
        canvas long before it is obvious anywhere else.
        """
        if memory is None:
            return {"ok": False, "detail": "memory is not configured"}
        if update.remove:
            result = memory.unlink(update.name)
            runtime_store.audit("memory", "entity-removed", {"name": update.name})
            return {"ok": bool(result["removed"]), **result}
        result = memory.rename_entity(update.name, update.rename_to)
        return {"ok": bool(result.get("renamed")), **result}

    @app.get("/arc/memory/graph", response_model=MemoryGraphPage)
    async def memory_graph(
        mode: Literal["tree", "contacts"] = "tree", limit: int = 1000
    ) -> MemoryGraphPage:
        """Read-only Cortex graph projection for the desktop control center."""
        if memory is None:
            return MemoryGraphPage(mode=mode, nodes=[], edges=[])
        return MemoryGraphPage(**memory.graph_export(mode, limit))

    @app.post("/accounts/ingest", response_model=IngestResult)
    async def run_ingest() -> IngestResult:
        """One bounded ingestion tick. Safe to call repeatedly; duplicates are
        skipped by provider id."""
        if ingest is None:
            return IngestResult(ingested=[], skipped=0, errors=["accounts not configured"])
        result = ingest.poll()
        if result["ingested"]:
            runtime_store.audit("ingested", "accounts", {"count": len(result["ingested"])})
        return IngestResult(**{k: v for k, v in result.items() if k != "at"})

    @app.post("/memory/reflect", response_model=ReflectResult)
    async def run_reflect() -> ReflectResult:
        if memory is None:
            return ReflectResult(considered=0, promoted=[])
        return ReflectResult(**memory.reflect(summarise=memory_summarise))

    @app.get("/memory/import/sources")
    async def import_sources() -> dict[str, Any]:
        """Where memories can come from, and what each one needs from the user.

        The prompt for a chat assistant is served rather than hardcoded in the
        renderer, so the format it asks for and the parser that reads it stay
        in one place.
        """
        from . import memory_import, memory_providers

        return {
            "pack_prompt": memory_import.PACK_PROMPT,
            "pack_format": memory_import.PACK_FORMAT,
            "provider": memory_providers.describe().get("provider", "local"),
            # Whether each API source can be reached at all, so the page can
            # say "no key configured" rather than offering a button that
            # returns nothing.
            "honcho": bool(memory_import.provider_key("honcho")),
            "mem0": bool(memory_import.provider_key("mem0")),
        }

    @app.get("/memory/import/honcho/workspaces")
    async def honcho_workspaces() -> dict[str, Any]:
        """Which workspaces the configured key can see.

        Asked rather than assumed. On a real account the default workspace was
        empty and everything lived in one named after the assistant that wrote
        it, so an importer that guessed would have reported "nothing found"
        over a full account.
        """
        import anyio

        from . import memory_import

        key = memory_import.provider_key("honcho")
        if not key:
            return {"workspaces": [], "detail": "no Honcho API key is configured"}
        found = await anyio.to_thread.run_sync(
            lambda: memory_import.honcho_workspaces(key, memory_import.provider_url("honcho"))
        )
        return {"workspaces": found, "detail": "" if found else "that key saw no workspaces"}

    @app.post("/memory/import/preview")
    async def preview_import(request: MemoryImport) -> dict[str, Any]:
        """What is there, before anything is written.

        Shown first because the failure mode of picking the wrong file is
        silence rather than an error -- a config file reads as empty and the
        import reports success.
        """
        import anyio

        from . import memory_import

        if request.provider:
            lines = await anyio.to_thread.run_sync(
                lambda: _provider_lines(request.provider, request.scope)
            )
            return memory_import.preview([], lines=lines, name=f"{request.provider}/{request.scope}")
        return memory_import.preview([Path(p) for p in request.paths])

    def _provider_lines(provider: str, scope: str) -> list[str]:
        from . import memory_import, memory_providers

        if provider == "honcho":
            return memory_import.from_honcho(
                memory_import.provider_key("honcho"), scope, memory_import.provider_url("honcho")
            )
        if provider == "mem0":
            return memory_import.from_mem0(
                memory_import.provider_key("mem0"),
                scope or memory_providers.describe().get("user_id", "marvi"),
                memory_import.provider_url("mem0"),
            )
        return []

    @app.post("/memory/import")
    async def run_import(request: MemoryImport) -> dict[str, Any]:
        """Bring memories in from another assistant, organised on the way.

        Then dream over what arrived: an imported set is a pile of statements
        with relations between them that nobody has drawn, which is the case
        dreaming exists for. It is why the graph fills the moment somebody
        imports two years of notes rather than after two years of talking.
        """
        import anyio

        from . import memory_import

        if memory is None:
            return {"found": 0, "imported": 0, "detail": "memory is not configured"}
        if request.provider:
            lines = await anyio.to_thread.run_sync(
                lambda: _provider_lines(request.provider, request.scope)
            )
            result = await anyio.to_thread.run_sync(
                lambda: memory_import.run(
                    memory,
                    cognition,
                    [],
                    lines=lines,
                    source=f"{request.provider}/{request.scope}",
                )
            )
        else:
            result = await anyio.to_thread.run_sync(
                lambda: memory_import.run(memory, cognition, [Path(p) for p in request.paths])
            )
        if result.get("imported"):
            runtime_store.audit("memory", "imported", result)
            if initiative is not None:
                result["dreamt"] = await anyio.to_thread.run_sync(initiative.run_dream)
        return result

    @app.post("/memory/rephrase")
    async def run_rephrase() -> dict[str, Any]:
        """Give memories the words they would be asked for, now.

        Beside dream and consolidate: a background job nobody can trigger is a
        background job nobody can tell is working.
        """
        import anyio

        if initiative is None:
            return {"considered": 0, "enriched": 0}
        return await anyio.to_thread.run_sync(initiative.run_rephrase)

    @app.post("/memory/dream")
    async def run_dream() -> dict[str, Any]:
        """One dream now, rather than at the next twelve-hour tick.

        Beside reflect and consolidate because it is the third pass of the same
        kind, and because a background job nobody can trigger is a background
        job nobody can tell is working. That was the wake word's whole problem.
        """
        if initiative is None:
            return {"considered": 0, "concluded": 0, "linked": 0, "retired": 0}
        result = initiative.run_dream()
        if result.get("concluded") or result.get("linked"):
            runtime_store.audit("dreamt", "memory", result)
        return result

    @app.post("/memory/consolidate", response_model=ConsolidateResult)
    async def run_consolidate() -> ConsolidateResult:
        if memory is None:
            return ConsolidateResult(forgotten=0, orphan_entities=0)
        result = memory.consolidate()
        runtime_store.audit("consolidated", "memory", result)
        return ConsolidateResult(**result)

    @app.post("/memory/export", response_model=MemoryExport)
    async def memory_export() -> MemoryExport:
        return MemoryExport(entries=memory.export() if memory else [])

    @app.delete("/memory", response_model=MemoryPage)
    async def memory_clear() -> MemoryPage:
        if memory is None:
            return MemoryPage(total=0, entries=[], summary={})
        runtime_store.audit("memory_cleared", "memory", {"removed": memory.forget_all()})
        return MemoryPage(total=0, entries=[], summary=memory.world_summary())

    @app.get("/initiative", response_model=InitiativeStatus)
    async def initiative_status() -> InitiativeStatus:
        if initiative is None:
            return InitiativeStatus(
                paused=True,
                running=False,
                pending_events=0,
                last_runs={},
                last_errors={},
                settings={},
            )
        return InitiativeStatus(**initiative.status())

    @app.put("/initiative", response_model=InitiativeStatus)
    async def set_initiative(update: InitiativeUpdate) -> InitiativeStatus:
        if initiative is None:
            return InitiativeStatus(
                paused=True,
                running=False,
                pending_events=0,
                last_runs={},
                last_errors={},
                settings={},
            )
        changed: dict[str, Any] = {}
        if update.paused is not None:
            initiative.set_paused(update.paused)
            changed["paused"] = update.paused
        for field_name in (
            "quiet_enabled",
            "dedupe_events",
            "quiet_start",
            "quiet_end",
            "cooldown_seconds",
            "daily_token_budget",
            "speak_when_away",
        ):
            value = getattr(update, field_name)
            if value is not None:
                setattr(initiative.mind.settings, field_name, value)
                changed[field_name] = value
        # Persisted the same way provider settings are, so a restart keeps them.
        provider_config.update(
            {
                f"MARVI_{key.upper()}": str(value)
                for key, value in changed.items()
                if key != "paused"
            }
        )
        runtime_store.audit("initiative", "mind", changed)
        return InitiativeStatus(**initiative.status())

    @app.post("/mind/waiting/say")
    async def say_waiting_now(body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Say a held item now, because the person asked.

        The waiting room holds things until the reason they could not be said
        has passed, and that is right nearly always -- but "nearly" is why this
        exists. A summary waiting on a rate-limited model can sit there while
        the person is looking straight at it, and the only thing standing
        between them and it is a machine's estimate of a good moment.

        Their asking outranks that estimate. It does not outrank the mute
        switch: with initiative paused, this still says nothing, because that
        one was a decision rather than a delay.
        """
        if initiative is None or initiative.mind.waiting is None:
            return {"said": "", "waiting": 0, "error": "the mind is not running"}
        if initiative.paused:
            return {
                "said": "",
                "waiting": len(initiative.mind.waiting.waiting()),
                "error": "initiative is switched off",
            }
        wanted = str((body or {}).get("summary") or "")
        said = initiative.mind.say_waiting(wanted)
        return {
            "said": said,
            "waiting": len(initiative.mind.waiting.waiting()),
            "error": "" if said else "nothing was waiting",
        }

    @app.get("/mind/decisions", response_model=DecisionPage)
    async def mind_decisions(limit: int = 50) -> DecisionPage:
        if journal is None:
            return DecisionPage(decisions=[], events=[])
        return DecisionPage(
            decisions=journal.decisions(limit=max(1, min(limit, 200))),
            events=journal.recent(limit=max(1, min(limit, 200))),
        )

    @app.post("/mind/tick", response_model=MindResult)
    async def mind_tick() -> MindResult:
        """Run one mind turn now. Safe to call repeatedly; events are decided once."""
        if initiative is None:
            return MindResult(considered=0, decisions=[], surfaced=[])
        return MindResult(**initiative.run_mind())

    @app.get("/accounts", response_model=AccountPage)
    async def account_page() -> AccountPage:
        if accounts is None or not accounts.available():
            return AccountPage(
                available=False, detail="No Composio API key configured", accounts=[]
            )
        try:
            rows = accounts.cached_connections()
        except Exception as exc:
            return AccountPage(available=True, detail=str(exc)[:160], accounts=[])
        return AccountPage(
            available=True,
            detail=f"{sum(1 for r in rows if r['connected'])} of {len(rows)} connected",
            accounts=[AccountRow(**row) for row in rows],
            sync=ingest.health() if ingest is not None else {},
            triggers=account_triggers.health() if account_triggers is not None else {},
        )

    @app.put("/accounts/config")
    async def account_configure(body: AccountConfigure) -> dict[str, Any]:
        if accounts is None:
            raise HTTPException(status_code=503, detail="account service is unavailable")
        value = body.api_key.strip()
        try:
            # The project key follows the same local provider-settings storage
            # contract as model keys. Provider OAuth tokens remain in Composio.
            await anyio.to_thread.run_sync(lambda: accounts.configure(value))
            provider_config.update({"COMPOSIO_API_KEY": value})
            redactor().refresh()
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        if account_triggers is not None:
            account_triggers.start()
        runtime_store.audit("account-configure", "composio", {})
        return {"configured": True}

    @app.get("/accounts/catalog")
    async def account_catalog(limit: int = 100) -> dict[str, Any]:
        if accounts is None or not accounts.available():
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            return {"toolkits": await anyio.to_thread.run_sync(lambda: accounts.toolkits(limit))}
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc

    @app.post("/accounts/connect")
    async def account_connect(body: AccountConnect) -> dict[str, Any]:
        if accounts is None or not accounts.available():
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            result = await anyio.to_thread.run_sync(lambda: accounts.authorize(body.toolkit))
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        runtime_store.audit("account-connect", body.toolkit.lower(), {})
        return result

    @app.post("/accounts/{connection_id}/refresh")
    async def account_refresh(connection_id: str) -> dict[str, Any]:
        if accounts is None:
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            result = await anyio.to_thread.run_sync(lambda: accounts.refresh(connection_id))
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        runtime_store.audit("account-refresh", connection_id, {})
        return result

    @app.put("/accounts/{connection_id}/enabled")
    async def account_enabled(connection_id: str, body: AccountEnabledUpdate) -> dict[str, Any]:
        if accounts is None:
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            result = await anyio.to_thread.run_sync(
                lambda: accounts.set_enabled(connection_id, body.enabled)
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        runtime_store.audit("account-enabled", connection_id, {"enabled": body.enabled})
        return result

    async def _delete_connection_and_retract(connection_id: str) -> dict[str, Any]:
        """Disconnect at Composio, then retract what that connection ingested.

        `ComposioAccounts.delete` only ever revoked the OAuth grant and
        invalidated the connection cache; nothing touched memory, so
        disconnecting Gmail left every email it had ever ingested sitting in
        the graph, still recalled and spoken, with no live connection left
        to correct it. The toolkit has to be resolved *before* deleting --
        once the connection is gone, `connection_rows()` no longer has it.
        """
        if accounts is None:
            raise HTTPException(status_code=503, detail="Composio is not configured")
        toolkit = ""
        if ingest is not None:
            try:
                rows = await anyio.to_thread.run_sync(accounts.connection_rows)
                toolkit = next((r["toolkit"] for r in rows if r["id"] == connection_id), "")
            except Exception:
                toolkit = ""
        try:
            result = await anyio.to_thread.run_sync(lambda: accounts.delete(connection_id))
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        retracted: dict[str, Any] = {"toolkit": toolkit, "sources": 0, "removed": 0}
        if ingest is not None and toolkit:
            try:
                retracted = await anyio.to_thread.run_sync(
                    lambda: ingest.retract_connection(toolkit, connection_id)
                )
            except Exception as exc:
                # A disconnect that already succeeded at Composio must not
                # come back as an error because the memory cleanup that rides
                # along with it failed; the connection is genuinely gone
                # either way, and the failure is worth knowing, not hiding.
                get_logger("memory").warning(
                    "memory retraction after disconnect failed",
                    extra={
                        "marvi_toolkit": toolkit,
                        "marvi_connection_id": connection_id,
                        "marvi_error": str(exc)[:200],
                    },
                )
        runtime_store.audit(
            "account-delete", connection_id,
            {"toolkit": toolkit, "retracted": retracted.get("removed", 0)},
        )
        return {**result, "retracted": retracted}

    @app.delete("/accounts/{connection_id}")
    async def account_delete(connection_id: str) -> dict[str, Any]:
        return await _delete_connection_and_retract(connection_id)

    @app.put("/accounts/policy/{toolkit}")
    async def account_policy(toolkit: str, body: AccountPolicyUpdate) -> dict[str, Any]:
        if accounts is None:
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            policy = accounts.state.update(
                toolkit, scope=body.scope, sync_enabled=body.sync_enabled
            )
            accounts.invalidate()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        runtime_store.audit("account-policy", toolkit, policy)
        return {"toolkit": toolkit.lower(), **policy}

    @app.post("/accounts/sync")
    async def account_sync(body: AccountSyncRequest) -> dict[str, Any]:
        if ingest is None:
            raise HTTPException(status_code=503, detail="account memory sync is unavailable")
        if body.toolkit:
            result = await anyio.to_thread.run_sync(
                lambda: ingest.sync_connection(body.toolkit.lower(), body.connection_id or "")
            )
        else:
            result = await anyio.to_thread.run_sync(ingest.poll)
        runtime_store.audit(
            "account-sync", body.toolkit or "all", {"connection_id": body.connection_id or ""}
        )
        return {**result, "health": ingest.health()}

    @app.post("/accounts/webhook")
    async def account_webhook(request: Request) -> dict[str, Any]:
        if account_triggers is None:
            raise HTTPException(status_code=503, detail="account triggers are unavailable")
        try:
            body = await request.body()
            return await anyio.to_thread.run_sync(
                lambda: account_triggers.parse_webhook(body, dict(request.headers))
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=401, detail="invalid Composio webhook") from exc

    # -- connectors: /accounts presented as Marvi Connectors ------------------
    #
    # `/accounts` keeps working unchanged above. These routes are the same
    # ComposioAccounts/AccountIngest/AccountTriggerIngest underneath, shaped
    # for the Connectors surface: one row per toolkit rather than a raw
    # connection list, a cheap per-connector poll target, and — the point of
    # `places` — which of the four places (tool, memory, profile, triggers)
    # each connector actually reaches, so the UI never has to guess.

    def _connector_places(slug: str, row: dict[str, Any] | None) -> dict[str, bool]:
        connected = bool(row and row.get("connected"))
        return {
            "tool": connected and accounts is not None and accounts.available(),
            "memory": (
                connected
                and ingest is not None
                and ingest.registry.get(slug) is not None
                and bool(row.get("sync_enabled", True))
            ),
            # No automatic personalization surface exists to report on; see
            # ConnectorPlaces' docstring.
            "profile": False,
            "triggers": connected and account_triggers is not None and account_triggers.connected,
        }

    def _connector_row(slug: str, row: dict[str, Any] | None) -> ConnectorRow:
        label = TOOLKIT_LABELS.get(slug, slug.replace("_", " ").title())
        connection_id = str(row.get("id", "")) if row else ""
        memory_items = ingest.store.count_seen(slug, connection_id) if ingest is not None else 0
        if row is None:
            # No connection for a toolkit Marvi supports natively. That is
            # "not connected", not "preview" -- which the card rendered in
            # amber beside a real Auth-expired amber, so six services the user
            # had simply never connected looked like they were in some special
            # state. `preview` is for a toolkit upstream marks as such.
            return ConnectorRow(
                slug=slug, name=label, status="disconnected", connections=0,
                memory_items=memory_items, places=ConnectorPlaces(**_connector_places(slug, None)),
            )
        status: Literal["connected", "connecting", "expired", "disconnected", "preview"]
        upstream = str(row.get("status", "")).lower()
        if row.get("connected"):
            status = "connected"
        elif upstream in {"disabled", "inactive"}:
            status = "disconnected"
        elif upstream in PENDING_STATUSES:
            # Still being set up. This branch did not exist, so a connection
            # mid-handshake fell through to `expired` below and the user was
            # told their brand-new connector had expired -- with a Reconnect
            # button under it -- while it was two seconds from working.
            status = "connecting"
        else:
            status = "expired"
        return ConnectorRow(
            slug=slug,
            name=label,
            status=status,
            connection_id=str(row.get("id", "")),
            scope=row.get("scope", "read"),
            connections=1,
            error="" if row.get("connected") else str(row.get("status", "")),
            memory_items=memory_items,
            places=ConnectorPlaces(**_connector_places(slug, row)),
        )

    @app.get("/connectors", response_model=ConnectorPage)
    async def connectors_list() -> ConnectorPage:
        if accounts is None or not accounts.available():
            return ConnectorPage(available=False, connectors=[])
        try:
            rows = accounts.cached_connections()
        except Exception:
            rows = []
        by_toolkit: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            by_toolkit.setdefault(row["toolkit"], []).append(row)
        slugs = sorted(set(NATIVE_MEMORY_TOOLKITS) | set(by_toolkit))
        connectors = []
        for slug in slugs:
            toolkit_rows = by_toolkit.get(slug, [])
            best = next((r for r in toolkit_rows if r["connected"]), toolkit_rows[0] if toolkit_rows else None)
            connector = _connector_row(slug, best)
            connector.connections = len(toolkit_rows)
            connectors.append(connector)
        return ConnectorPage(available=True, connectors=connectors)

    @app.get("/connectors/{slug}", response_model=ConnectorRow)
    async def connector_detail(slug: str) -> ConnectorRow:
        """One connector's live status.

        A poll target hit every 1.5-4s while the UI waits for a connect flow
        to finish, so it must stay cheap: served entirely from
        `cached_connections()`'s existing 30s cache, never a fresh Composio
        call.
        """
        key = slug.strip().lower()
        if accounts is None or not accounts.available():
            return _connector_row(key, None)
        try:
            rows = [r for r in accounts.cached_connections() if r["toolkit"] == key]
        except Exception:
            rows = []
        best = next((r for r in rows if r["connected"]), rows[0] if rows else None)
        connector = _connector_row(key, best)
        connector.connections = len(rows)
        return connector

    @app.post("/connectors/{slug}/connect")
    async def connector_connect(slug: str) -> dict[str, Any]:
        if accounts is None or not accounts.available():
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            result = await anyio.to_thread.run_sync(lambda: accounts.authorize(slug))
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        runtime_store.audit("connector-connect", slug.lower(), {})
        return {"connect_url": result.get("redirect_url", ""), "connection_id": result.get("id", "")}

    @app.post("/connectors/{slug}/scope")
    async def connector_scope(slug: str, body: ConnectorScopeUpdate) -> dict[str, Any]:
        if accounts is None:
            raise HTTPException(status_code=503, detail="Composio is not configured")
        try:
            policy = accounts.state.update(slug, scope=body.scope)
            accounts.invalidate()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        runtime_store.audit("connector-scope", slug.lower(), policy)
        return {"slug": slug.lower(), **policy}

    @app.delete("/connectors/connections/{connection_id}")
    async def connector_disconnect(connection_id: str) -> dict[str, Any]:
        return await _delete_connection_and_retract(connection_id)

    # -- MCP store: installed servers, and the public registry to add from ---

    @app.get("/mcp/servers", response_model=McpServersPage)
    async def mcp_servers_list() -> McpServersPage:
        if mcp is None:
            return McpServersPage(servers=[])
        rows = await anyio.to_thread.run_sync(lambda: mcp_store.installed_servers(mcp))
        return McpServersPage(servers=[McpServerRow(**row) for row in rows])

    @app.get("/mcp/registry", response_model=McpRegistryPage)
    async def mcp_registry_search(q: str = "", page: int = 1) -> McpRegistryPage:
        result = await anyio.to_thread.run_sync(
            lambda: mcp_store.registry_search(q, max(1, page))
        )
        return McpRegistryPage(**result)

    @app.post("/mcp/install")
    async def mcp_install(body: McpInstall) -> dict[str, Any]:
        try:
            spec = await anyio.to_thread.run_sync(
                lambda: mcp_store.install(body.qualified_name, body.env)
            )
        except mcp_store.McpStoreError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)[:240]) from exc
        if mcp is not None:
            # Pick up the newly written config and register its tools now,
            # rather than leaving them unreachable until the next restart.
            await anyio.to_thread.run_sync(mcp.reload)
            register_mcp_tools(tool_registry, mcp)
        runtime_store.audit("mcp-install", spec["name"], {"qualified_name": body.qualified_name})
        return {"installed": True, "name": spec["name"]}

    @app.delete("/mcp/servers/{server_id}")
    async def mcp_uninstall(server_id: str) -> dict[str, Any]:
        from .setup import mcp as mcp_setup

        result = await anyio.to_thread.run_sync(lambda: mcp_setup.remove(server_id))
        if not result.get("ok"):
            raise HTTPException(status_code=404, detail=result.get("detail", "not found"))
        for spec in list(tool_registry):
            if spec.name.startswith(f"mcp__{server_id}__"):
                tool_registry.unregister(spec.name)
        if mcp is not None:
            await anyio.to_thread.run_sync(mcp.reload)
        runtime_store.audit("mcp-uninstall", server_id, {})
        return result

    @app.get("/room/events", response_model=RoomEventPage)
    async def room_events(limit: int = 50, notable_only: bool = True) -> RoomEventPage:
        if sidecar is None:
            return RoomEventPage(events=[])
        return RoomEventPage(
            events=sidecar.events(limit=max(1, min(limit, 200)), notable_only=notable_only)
        )

    @app.post("/room/visitor-photos/seen")
    async def visitor_photos_seen(body: VisitPhotosSeen, http_request: Request) -> dict[str, int]:
        """The owner pressed Seen: the photographs have done their job."""
        localauth.guard(http_request)
        if sidecar is None:
            return {"deleted": 0}
        deleted = sidecar.forget_visit_photos(body.photos)
        runtime_store.audit("executed", "visitor_photos_seen", {"deleted": deleted})
        return {"deleted": deleted}

    async def _listening(base_url: str) -> bool:
        """Is anything accepting connections on this endpoint?

        A local provider is configured the moment it has a default URL, which
        made the page say CONNECTED for an Ollama that was not running. The
        endpoint is on this machine, so a TCP connect answers it in about a
        millisecond and needs no HTTP request against an unknown API shape.
        """
        parsed = urlparse(base_url)
        host, port = parsed.hostname, parsed.port
        if not host:
            return False
        if port is None:
            port = 443 if parsed.scheme == "https" else 80
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=LOCAL_PROBE_TIMEOUT
            )
        except (TimeoutError, OSError):
            return False
        writer.close()
        with suppress(Exception):
            await writer.wait_closed()
        return True

    @app.get("/providers", response_model=ProviderPage)
    async def providers() -> ProviderPage:
        snapshot = provider_client.ledger.snapshot()
        usage = snapshot["providers"]
        cooling = provider_client.cooldowns()
        # Probed together: a handful of dead endpoints in sequence is a
        # visible pause on a page the user opens to find out what is wrong.
        local = [p for p in all_profiles() if p.access_path == "local"]
        probes = await asyncio.gather(*(_listening(p.base_url()) for p in local))
        reachable = dict(zip((p.name for p in local), probes, strict=True))
        rows = [
            ProviderRow(
                name=p.name,
                label=p.label(),
                access_path=p.access_path,
                api_mode=p.api_mode,
                auth_type=p.auth_type,
                configured=p.configured(),
                base_url=p.base_url() or "",
                models={
                    "main": p.model_for("main"),
                    "aux": p.model_for("aux"),
                    "vision": p.default_vision_model or "",
                },
                env={
                    "key": p.key_env[0] if p.key_env else "",
                    "model": p.default_model_env or "",
                    "url": p.base_url_env or "",
                    "effort": p.effort_setting(),
                },
                limits={
                    "style": p.limits.style,
                    "windows": [list(w) for w in p.limits.windows],
                    "readable": p.limits.readable,
                    "note": p.limits.note,
                },
                usage=usage.get(
                    p.name, {"input": 0, "output": 0, "cached_input": 0, "billable": 0}
                ),
                cooldown=cooling.get(p.name),
                oauth=broker().status(p),
                # Shown before connecting, not after. See docs/PROVIDERS.md.
                warning=plan_warning(p),
                reachable=reachable.get(p.name),
            )
            for p in all_profiles()
        ]
        return ProviderPage(
            providers=rows,
            selected=os.environ.get("MARVI_PROVIDER", "").strip() or None,
            settings={**provider_config.visible(), **context_policy.visible()},
            totals=snapshot["totals"],
        )

    @app.get("/usage", response_model=UsagePage)
    async def usage_page(refresh: bool = True) -> UsagePage:
        """Usage owned by Marvi, with optional provider-account reconciliation.

        Account lookups run together off the event loop. A missing admin key is
        reported as an unavailable scope by the row metadata, never as zero.
        """
        snapshot = provider_client.ledger.snapshot()
        accounts = await anyio.to_thread.run_sync(collect_accounts) if refresh else {}
        local = snapshot["providers"]
        rows = []
        for profile in all_profiles():
            rows.append(
                {
                    "name": profile.name,
                    "label": profile.label(),
                    "access_path": profile.access_path,
                    "configured": profile.configured(),
                    "usage": local.get(
                        profile.name,
                        {
                            "input": 0,
                            "output": 0,
                            "cached_input": 0,
                            "reasoning": 0,
                            "billable": 0,
                        },
                    ),
                    "account": accounts.get(
                        "openai" if profile.name == "openai-responses" else profile.name
                    ),
                    "account_collection": {
                        "openrouter": "API key scope via GET /api/v1/key",
                        "deepseek": "Account balance via GET /user/balance",
                        "deepinfra": "Account month via GET /payment/usage",
                        "openai": "Organization costs when OPENAI_ADMIN_KEY is set",
                        "openai-responses": "Shared OpenAI organization; see OpenAI row",
                        "anthropic": "Organization costs when ANTHROPIC_ADMIN_KEY is set",
                    }.get(
                        profile.name,
                        (
                            "Local response counters; no billed account"
                            if profile.access_path == "local"
                            else "No official account usage API available to Marvi"
                        ),
                    ),
                }
            )
        return UsagePage(
            totals=snapshot["totals"],
            providers=rows,
            models=snapshot["models"],
            daily=snapshot["daily"],
            hourly=snapshot["hourly"],
            account=accounts,
            updated_at=snapshot["updated_at"],
        )

    @app.post("/usage")
    async def record_external_usage(record: UsageRecord) -> dict[str, bool]:
        """Accept counters from the local voice worker's direct provider path."""
        try:
            profile = provider_get(record.provider)
        except ProviderError:
            raise HTTPException(status_code=400, detail="unknown provider") from None
        from .providers import Usage

        provider_client.record(
            profile.name,
            Usage(
                input=max(0, record.input),
                output=max(0, record.output),
                cached_input=max(0, record.cached_input),
                reasoning=max(0, record.reasoning),
            ),
            model=record.model,
        )
        return {"recorded": True}

    @app.put("/providers/settings", response_model=ProviderPage)
    async def set_provider_settings(update: ProviderSettingsUpdate) -> ProviderPage:
        selected_fetcher = update.values.get(WEB_FETCHER_SETTING)
        if selected_fetcher is not None and selected_fetcher not in WEB_FETCHERS:
            raise HTTPException(
                status_code=422,
                detail=f"{WEB_FETCHER_SETTING} must be one of: {', '.join(WEB_FETCHERS)}",
            )
        values = dict(update.values)
        for key, value in values.items():
            if key in context_policy.SETTINGS and value not in ("true", "false"):
                raise HTTPException(status_code=422, detail=f"{key} must be true or false")
        # Choosing a local model is an offline-runtime decision, not only a
        # label for the Models page.  Without this, the main call used the
        # selected local provider while auxiliary work and voice could still
        # fall through to a configured cloud provider.  Losing the network
        # then killed the voice job and made the desktop look shut down.
        # Keep the policy in the Gateway, where every surface reads it, rather
        # than relying on one renderer to remember a second setting.
        selected = values.get("MARVI_PROVIDER", "").strip()
        if selected:
            profile = provider_get(selected)
            if profile is not None:
                values["MARVI_LOCAL_ONLY"] = (
                    "true" if profile.access_path == "local" else "false"
                )
        async with context_settings_lock:
            provider_config.update(values)
            if "MARVI_MIND_ENABLED" in values:
                if not context_policy.mind_enabled():
                    one_shot.stop()
                    if initiative is not None:
                        await asyncio.to_thread(initiative.stop, wait=True)
                elif initiative is not None:
                    initiative.start()
            if any(key in values for key in ("MARVI_MIND_ENABLED", "MARVI_CONTEXT_MIND_ACCOUNTS")) and account_triggers is not None:
                if not context_policy.event_allowed("accounts"):
                    await asyncio.to_thread(account_triggers.stop)
                elif accounts is not None and accounts.available():
                    account_triggers.start()
            if (any(key in values for key in ("MARVI_MIND_ENABLED", "MARVI_ANNOUNCE"))
                    and not announce_enabled()):
                release = getattr(one_shot, "release", one_shot.stop)
                await asyncio.to_thread(release)
        # A key typed in a moment ago must not appear in the next log line.
        redactor().refresh()
        # Connecting a provider that was cooling down should retry it, not wait
        # out a cooldown earned by the credential the user just replaced.
        for name in list(provider_client.cooldowns()):
            provider_client.clear_cooldown(name)
        runtime_store.audit(
            "providers",
            "settings",
            # Never audit the values; several of them are credentials.
            {"changed": sorted(values)},
        )
        return await providers()

    @app.post("/providers/{name}/oauth/start", response_model=OAuthStart)
    async def start_oauth(name: str) -> OAuthStart:
        try:
            started = broker().start(name)
        except OAuthError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        runtime_store.audit("providers", "oauth-start", {"provider": name})
        return OAuthStart(url=started["url"], redirect_uri=started["redirect_uri"])

    @app.get("/providers/{name}/oauth/status")
    async def oauth_status(name: str) -> dict[str, Any]:
        """Poll the flow. Never blocks, and never returns the token itself."""
        return broker().poll(name)

    @app.post("/providers/{name}/connect")
    async def connect_local(name: str) -> dict[str, Any]:
        """Connect a local provider by proving it answers.

        Pressing Connect asks the endpoint for its model list. Only a real list
        marks it connected -- a base URL is not evidence of anything, and
        treating one as evidence is what left LM Studio permanently "connected"
        on a machine where it was not running, winning the fallback and
        answering turns with nothing behind it.
        """
        from .providers import catalog

        profile = provider_get(name)
        if profile is None:
            raise HTTPException(status_code=404, detail=f"no provider named {name}")
        if profile.auth_type != "none":
            raise HTTPException(
                status_code=400,
                detail=f"{profile.label()} connects with a credential, not a probe",
            )

        models = await anyio.to_thread.run_sync(lambda: catalog.fetch(profile))
        if not models:
            # Left disconnected on purpose. Saying "connected" for an endpoint
            # that did not answer is the whole bug.
            provider_config.update({profile.enabled_setting(): ""})
            return {
                "connected": False,
                "models": 0,
                "detail": f"{profile.base_url()} did not answer with a model list",
            }

        provider_config.update({profile.enabled_setting(): "true"})
        catalog.forget(profile.name)
        return {"connected": True, "models": len(models), "detail": ""}

    @app.post("/providers/{name}/disconnect", response_model=ProviderPage)
    async def disconnect_provider(name: str) -> ProviderPage:
        removed = broker().disconnect(name)
        # A key provider disconnects by clearing its credential instead.
        profile = next((p for p in all_profiles() if p.name == name), None)
        if profile is not None and profile.key_env:
            provider_config.update({profile.key_env[0]: ""})
        runtime_store.audit("providers", "disconnect", {"provider": name, "token": removed})
        return await providers()

    @app.get("/voice/model")
    async def voice_model() -> dict[str, Any]:
        """What voice will actually call, and whether that is a good idea.

        Reasoning is forced off for every voice turn, but a model that thinks
        by default still spends its time before the first token, and the first
        token is the whole experience of a spoken turn. This says so rather
        than silently substituting something: which model answers is the user's
        decision, and a UI that quietly overrides it is worse than one that
        warns.
        """
        from .providers import catalog

        try:
            profile = provider_client.candidates()[0]
        except IndexError:
            return {"provider": "", "model": "", "warning": "No provider is available."}

        model = profile.model_for("main")
        cards = await anyio.to_thread.run_sync(lambda: catalog.models(profile))
        card = next((c for c in cards if c.id == model), None)

        warning = ""
        suggestion = ""
        if card is not None and card.reasons and not card.light:
            lighter = next((c for c in cards if c.light and not c.reasons), None) or next(
                (c for c in cards if c.light), None
            )
            suggestion = lighter.id if lighter else ""
            warning = (
                f"{card.name} reasons before it answers. Marvi turns that off for voice, "
                "but a model built for thinking still starts slowly."
            )
        return {
            "provider": profile.name,
            "model": model,
            "warning": warning,
            "suggestion": suggestion,
        }

    @app.get("/voices")
    async def voice_list() -> dict[str, Any]:
        """The voices Marvi can speak in, and which one is chosen.

        The installer downloads twenty-five and nothing listed any: the voice
        was an environment variable holding a filename, so choosing one meant
        knowing the convention and typing it exactly.
        """
        from . import voices as voice_catalog

        engine = voice_catalog.selected_engine()
        engine_row = next((item for item in voice_catalog.engines() if item.id == engine), None)
        installed = voice_catalog.installed(engine)
        chosen = voice_catalog.selected()
        return {
            "engine_setting": voice_catalog.ENGINE_ENV,
            "selected_engine": engine,
            "engine_missing": engine_row is None or not engine_row.available(),
            "setting": voice_catalog.VOICE_ENV,
            "selected": chosen,
            # Said rather than silently corrected: a voice chosen and then
            # deleted should read as missing, not as though it was never picked.
            "missing": bool(chosen) and all(v.id != chosen for v in installed),
            "engines": [item.as_row() for item in voice_catalog.engines()],
            "voices": [voice.as_row() for voice in installed],
        }

    @app.get("/announcer/voices")
    async def announcer_voices() -> dict[str, Any]:
        """The voices Marvi's proactive speech can use.

        Its own list because the announcer is its own engine: PocketTTS on the
        CPU, cold-started per announcement, deliberately not the warmed voice
        path. What it shares with the conversational engines is the clone
        store, so a recording is added and deleted the same way.
        """
        from . import announce, cloning

        can_clone, why = announce.cloning_available()
        return {
            "setting": "MARVI_ANNOUNCE_VOICE",
            "selected": announce.selected_voice(),
            "voices": announce.voices(),
            "engine": cloning.ANNOUNCER,
            "can_clone": can_clone,
            "detail": why,
            "shortestSeconds": cloning.SHORTEST,
            "longestSeconds": cloning.LONGEST,
            "canClone": can_clone,
        }

    @app.get("/voices/clones")
    async def clone_list() -> dict[str, Any]:
        """The voices Marvi learned from a recording, and who can speak them."""
        from . import cloning

        return {
            "engines": cloning.engines(),
            "shortest_seconds": cloning.SHORTEST,
            "longest_seconds": cloning.LONGEST,
            "clones": [clone.as_row() for clone in cloning.saved()],
        }

    @app.post("/voices/clones")
    async def clone_add(request: Request) -> dict[str, Any]:
        """Keep a recording as a voice.

        The audio arrives base64 in JSON rather than as a multipart upload:
        the desktop app reads the file itself and already speaks JSON to every
        other endpoint here, and a second body format would be one more thing
        to get wrong for no gain at these sizes.
        """
        import base64

        from . import cloning

        localauth.guard(request)
        body = await request.json()
        engine = str(body.get("engine", "")).strip()
        name = str(body.get("name", "")).strip()
        try:
            audio = base64.b64decode(str(body.get("audio", "")), validate=True)
        except (ValueError, TypeError):
            return {"ok": False, "detail": "the recording was not valid base64"}
        try:
            clone = cloning.add(engine, name, audio)
        except cloning.CloneError as exc:
            # The reason, not a status code. Every one of these is something
            # the person can fix by choosing a different recording.
            return {"ok": False, "detail": str(exc)}
        return {"ok": True, "clone": clone.as_row()}

    @app.delete("/voices/clones/{engine}/{voice}")
    async def clone_remove(engine: str, voice: str, request: Request) -> dict[str, Any]:
        from . import cloning

        localauth.guard(request)
        return {"ok": cloning.remove(engine, voice)}

    @app.get("/recognisers")
    async def recogniser_list() -> dict[str, Any]:
        """The recognisers Marvi can listen with, and which one is chosen.

        The mirror of `/voices`. Two have been selectable by environment
        variable since the Nemotron adapter landed and neither was offered
        anywhere, so the choice existed only for whoever knew the variable's
        name and the exact spelling of the value.
        """
        from . import recognisers

        chosen = recognisers.selected()
        offered = recognisers.engines()
        running = next((item for item in offered if item.id == chosen), None)
        return {
            "setting": recognisers.ENGINE_ENV,
            "selected": chosen,
            # A recogniser chosen and then uninstalled reads as missing rather
            # than as though it had never been picked -- the same rule the
            # voice list follows, for the same reason.
            "missing": running is None or not running.available(),
            "engines": [item.as_row() for item in offered],
        }

    @app.get("/models")
    async def models(provider: str = "", refresh: bool = False) -> dict[str, Any]:
        """The models a provider actually has, for the picker to offer.

        Asked rather than assumed. A typed model name is a guess with no
        feedback -- a typo and a retired model fail identically, and both fail
        later, as somebody else's error message.

        `efforts` is per model, not per provider, because for a gateway it has
        to be: OpenRouter fronts models that reason and models that do not
        under one credential, and only its own list says which is which.
        """
        from .providers import catalog

        wanted = provider.strip()
        profiles = [p for p in provider_all() if not wanted or p.name == wanted]
        if wanted and not profiles:
            raise HTTPException(status_code=404, detail=f"no provider named {wanted}")

        out: list[dict[str, Any]] = []
        for profile in profiles:
            if not profile.configured():
                continue
            cards = await anyio.to_thread.run_sync(
                lambda p=profile: catalog.models(p, refresh=refresh)
            )
            out.append(
                {
                    "provider": profile.name,
                    "label": profile.label(),
                    "selected": profile.model_for("main"),
                    "routes_upstream": profile.routes_upstream,
                    # Said plainly rather than shown as an empty dropdown: a
                    # provider that is configured but listed nothing is a
                    # different problem from one with no models.
                    "reachable": bool(cards),
                    "models": [card.as_row() for card in cards],
                    **_voice_verdict(profile, cards),
                }
            )
        return {"providers": out}

    def _voice_verdict(profile: Any, cards: list[Any]) -> dict[str, Any]:
        """What the chosen model means for the spoken conversation.

        Voice is the surface where a model's thinking is a thing you sit and
        wait through, and it is chosen on a page that says nothing about that.
        Two different problems, and they need different answers:

        * The model **reasons and the effort is not off** -- every spoken reply
          waits for it. A warning; the user may want it.
        * The model **refuses to have reasoning turned off** -- the request
          Marvi sends for a background job is rejected outright, and voice pays
          the full thinking time on every sentence with no way to reduce it.
          That is the one worth stopping on, and it is only knowable from a
          refusal, so it is reported once it has happened at least once.
        """
        from .providers import mandatory_reasoning

        chosen = profile.model_for("main")
        card = next((c for c in cards if c.id == chosen), None)
        effort = os.environ.get(profile.effort_setting(), "").strip().lower()
        refuses = chosen in mandatory_reasoning()
        return {
            "voice": {
                "model": chosen,
                "reasons": bool(card and card.reasons),
                # Observed, not advertised. No catalog states it.
                "reasoning_locked_on": refuses,
                "effort": effort,
                "warning": (
                    "This model will not turn its reasoning off. Every spoken "
                    "reply waits for it to think, and there is no setting that "
                    "shortens that. Choose a model that can be quietened, or "
                    "continue and expect slower voice."
                    if refuses
                    else "This model thinks before answering, and on voice that "
                    "is time you sit through. Setting the effort to off, or "
                    "picking a model that does not reason, is what shortens it."
                    if (card and card.reasons and effort not in ("", "off", "none"))
                    else ""
                ),
            }
        }

    @app.get("/providers/openrouter/upstreams")
    async def openrouter_upstreams(model: str = "") -> dict[str, Any]:
        """Who can serve a model through OpenRouter, and on what terms.

        OpenRouter is a gateway: one model name, several upstream providers,
        different prices and different speeds. This is the list behind that
        choice.
        """
        from .providers import openrouter as router

        profile = provider_get("openrouter")
        if profile is None:
            raise HTTPException(status_code=404, detail="OpenRouter is not in the registry")
        wanted = model.strip() or profile.model_for("main")
        return {
            "model": wanted,
            "route": {job: router.route_for(job).as_body() for job in ("main", "voice")},
            "policies": sorted(router.POLICIES),
            "upstreams": await anyio.to_thread.run_sync(
                lambda: router.endpoints(wanted, profile.api_key())
            ),
        }

    @app.get("/providers/voice", response_model=VoiceProvider)
    async def voice_provider(request: Request) -> VoiceProvider:
        """Resolve the voice LLM for the Agent worker.

        The Agent runs in its own environment and must not carry its own copy of
        the provider table. It asks here, over the same loopback channel it
        already uses for tools, and gets whatever the user configured.
        """
        # This is the one endpoint that answers with a raw API key, and it had
        # nothing in front of it: any process on this machine, and any page in
        # any browser on it, could read the provider credential with one
        # unauthenticated GET. See `localauth`.
        localauth.guard(request)
        # The LiveKit OpenAI plugin speaks chat completions, and a local server
        # that is merely configured is not the same as one that is running.
        # The same list the Voice page's readout is built from, so the page
        # cannot name one provider while the Agent is handed another.
        usable = voice_candidates()
        if not usable:
            # Say which provider and why. A locked selection that cannot drive
            # voice is a deliberate outcome, not a mystery -- and "no usable
            # provider" sends someone looking at their microphone.
            # Resting is not the same as missing, and it is the commonest of
            # the three. One dropped socket put the only configured provider
            # into a five-minute cooldown, and the agent reported it to the
            # user as "no provider is configured" -- so say which it is.
            # The app's own client, not a fresh one: cooldowns live on the
            # instance, so a new ProviderClient() would report nothing resting
            # however long the real one had been sitting out.
            resting = provider_client.all_resting()
            if resting:
                name, seconds, why = resting[0]
                raise HTTPException(
                    status_code=503,
                    detail=f"{name} is resting for another {seconds:.0f}s after {why}",
                )
            selected = os.environ.get("MARVI_PROVIDER", "").strip()
            profile = provider_get(selected) if selected else None
            if profile is not None:
                reason = (
                    f"{profile.label()} speaks {profile.api_mode.replace('_', ' ')}, "
                    "which the voice path cannot drive"
                    if profile.api_mode != "chat_completions"
                    else f"{profile.label()} has no model set or is unreachable"
                )
                raise HTTPException(status_code=503, detail=reason)
            raise HTTPException(status_code=503, detail="no usable provider for the voice path")
        from .providers import catalog

        chosen = usable[0]
        model = chosen.model_for("main")
        # The `voice` role, when it names one. Voice is the job where latency
        # is felt directly and reasoning is off anyway, so it is the most
        # worthwhile thing to point somewhere cheaper and faster.
        #
        # Only honoured when that provider is one the voice path can actually
        # drive: the Agent speaks chat completions and holds the credential
        # itself, so a role naming a provider this list rejected would hand it
        # something it cannot call.
        role_provider, role_model = auxiliary.resolve("voice")
        if role_provider:
            named = next((p for p in usable if p.name == role_provider), None)
            if named is not None:
                chosen, model = named, role_model
            else:
                get_logger("providers").warning(
                    "the voice role names %s, which the voice path cannot drive; using %s",
                    role_provider,
                    chosen.name,
                )
        cards = await anyio.to_thread.run_sync(lambda: catalog.models(chosen))
        card = next((c for c in cards if c.id == model), None)
        # The routing the user chose, rather than one the Agent invents.
        #
        # The Agent holds the credential and calls the provider directly, so it
        # was hardcoding `sort: latency` -- duplicating a policy that already
        # lives here, ignoring `MARVI_OPENROUTER_ROUTE_VOICE`, and pinning a
        # constraint measurement does not support. Best-case first-token times
        # are the same with it and without; what varies is which upstream
        # OpenRouter picks, and that varies by twenty times either way.
        route: dict[str, Any] = {}
        if chosen.routes_upstream:
            from .providers.openrouter import route_for

            route = route_for("voice").as_body()
        return VoiceProvider(
            provider=chosen.name,
            base_url=chosen.base_url() or "",
            model=model,
            api_key=chosen.api_key() or "local",
            headers=dict(chosen.default_headers),
            context=card.context if card else 0,
            route=route,
        )

    @app.get("/identity", response_model=IdentityStatus)
    async def read_identity() -> IdentityStatus:
        loaded = identity.read()
        status = identity.status()
        return IdentityStatus(
            soul=loaded.soul,
            user=loaded.user,
            tokens=loaded.tokens,
            budget=int(status["budget"]),
            truncated=loaded.truncated,
            directory=str(status["directory"]),
        )

    @app.put("/identity", response_model=IdentityStatus)
    async def write_identity(update: IdentityUpdate) -> IdentityStatus:
        if update.soul is not None:
            identity.write_soul(update.soul)
        if update.user is not None:
            identity.write_user(update.user)
        runtime_store.audit(
            "identity",
            "write",
            {"soul": update.soul is not None, "user": update.user is not None},
        )
        return await read_identity()

    @app.get("/audit", response_model=AuditPage)
    async def audit_tail(limit: int = 100) -> AuditPage:
        return AuditPage(events=runtime_store.recent_audit(limit=max(1, min(limit, 500))))

    return app


app = create_app(desktop_chat=os.environ.get("MARVI_DESKTOP_CHAT") == "1")
