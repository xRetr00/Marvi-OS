import type { MacDiagnostics, MacPreferences } from '../shared/mac-settings'
import type { BackgroundAction, BackgroundState } from '../shared/background-voice'
import type {
  LocationSettings,
  LocationState,
  SearchResult,
  WeatherState
} from '../shared/location'
import type {
  BrowserCommand,
  BrowserPlacement,
  BrowserProfileEdit,
  BrowserSession,
  BrowserStart,
  BrowserStatus
} from '../shared/browser'
import type {
  MeetingCard,
  MeetingsPage,
  RecordingNow,
  AutomationPage,
  AutomationRule,
  JobBoard,
  JobCard,
  FaceLibrary,
  AuxiliaryPage,
  AssistantState,
  AuditEvent,
  ChatAttachment,
  ChatPage,
  ChatReply,
  ChatThread,
  AccountPage,
  AccountToolkit,
  ConnectorRow,
  ConnectorsPage,
  TelegramAction,
  TelegramResult,
  TelegramStatus,
  DoctorReport,
  HardwareAnswer,
  IdentityStatus,
  InitiativeStatus,
  MindSettingsPatch,
  SaidWaiting,
  PersonaChoice,
  ResourceLedger,
  ResourceReading,
  ResourceState,
  McpRegistryPage,
  McpServerRow,
  McpServersPage,
  MemoryGraphMode,
  MemoryGraphPage,
  MemoryImportPreview,
  MemoryImportRequest,
  MemoryImportSources,
  MemoryImportResult,
  MemoryPage,
  MindDecision,
  ModelPage,
  PluginPage,
  ProviderPage,
  UsagePage,
  RoomEvent,
  RuntimeStatus,
  NewSchedule,
  SchedulePage,
  ServiceReport,
  SetupPage,
  SkillReview,
  SkillsPage,
  SkillProposal,
  StoreSkill,
  UpdateChannel,
  UpdateCheck,
  UpdateResult,
  UpdateStatus,
  UpstreamPage,
  RecogniserPage,
  AnnouncerVoices,
  VoiceClonePage,
  VoicePage,
  LanguagePolicy,
  MaintenanceAction,
  LanguageUpdate,
  MemoryPolicy,
  MemorySettingsUpdate,
  WakeStatus,
  WorkspacePolicy,
  WorkspaceUpdate,
  FileCheckpoint,
  ChatMessageMatch
} from '../shared/runtime'
import type { CalendarEvent, VoiceActivity } from '../renderer/src/components/voice-cards'
import type { IslandInteractionMode, IslandPlacement } from '../main/island-window'
import type { PetPreferences } from '../main/pet-window'
import type { HotkeyAction, HotkeyReport } from '../shared/hotkeys'

export interface MarviDesktopApi {
  isMac: boolean
  macDiagnostics: (action?: 'ask' | 'privacy') => Promise<MacDiagnostics>
  saveMacPreferences: (patch: Partial<MacPreferences>) => Promise<MacPreferences>
  getVersion: () => Promise<string>
  getBuildInfo: () => Promise<MarviBuildInfo>
  showMain: () => void
  onNavigate: (listener: (page: 'Voice' | 'Activity') => void) => () => void
  backgroundVoice: (action?: BackgroundAction) => Promise<BackgroundState>
  onBackgroundVoice: (listener: (state: BackgroundState) => void) => () => void
  onMicrophoneRevoked: (listener: () => void) => () => void
  onStopMicrophone: (listener: () => void) => () => void
  getRuntime: () => Promise<RuntimeStatus>
  getVoiceSession: () => Promise<{ url: string; room: string; token: string }>
  setVoiceSessionActive: (active: boolean) => Promise<boolean>
  readAloud: (text: string) => Promise<{ played: boolean; cancelled: boolean; seconds: number }>
  renderMacSpeech: (text: string) => Promise<ArrayBuffer>
  stopReadAloud: () => Promise<boolean>
  getDisplays: () => Promise<Array<{ id: number; label: string; primary: boolean }>>
  getIslandPlacement: () => Promise<IslandPlacement>
  setIslandPlacement: (placement: IslandPlacement) => Promise<IslandPlacement>
  getHotkeys: () => Promise<HotkeyReport>
  setHotkey: (action: HotkeyAction, accelerator: string) => Promise<HotkeyReport>
  resetHotkeys: () => Promise<HotkeyReport>
  onHotkey: (listener: (action: HotkeyAction) => void) => () => void
  getPetPreferences: () => Promise<PetPreferences>
  setPetPreferences: (preferences: PetPreferences) => Promise<PetPreferences>
  onPetLookDirection: (listener: (direction: number | null) => void) => () => void
  onRuntime: (listener: (state: RuntimeStatus) => void) => () => void
  onWakeJoin: (listener: () => void) => () => void
  consumeWakeLaunch: () => Promise<boolean>
  getWakeAutostart: () => Promise<{ autostart: boolean; running: boolean }>
  setWakeAutostart: (
    enabled: boolean,
    device?: string
  ) => Promise<{ autostart: boolean; running: boolean }>
  setYolo: (yolo: boolean) => Promise<RuntimeStatus>
  setPrivacy: (privacy: boolean) => Promise<RuntimeStatus>
  getAudit: () => Promise<AuditEvent[]>
  searchChatMessages: (query: string) => Promise<ChatMessageMatch[]>
  searchWorkspaceFiles: (query: string) => Promise<string[]>
  getFileCheckpoints: () => Promise<FileCheckpoint[]>
  restoreFileCheckpoint: (id: string) => Promise<{ restored?: string; error?: string }>
  getRoomEvents: () => Promise<RoomEvent[]>
  /** Delete visitor photographs the owner has seen. Resolves to how many went. */
  visitorPhotosSeen: (photos: string[]) => Promise<number>
  /** Which model does which job. Roles default to the main model. */
  getAuxiliary: () => Promise<AuxiliaryPage | null>
  /** Who the camera knows, and who is waiting to be named. */
  getFaceLibrary: () => Promise<FaceLibrary | null>
  /** Device reachability and the broker. Lives in `room_health`, not in
   *  `room_state` - reading it from the state showed every device as "not set
   *  up" and the broker as `?:?`, because neither field is there. */
  getRoomHealth: () => Promise<Record<string, unknown> | null>
  /** Press a room control through the Gateway's audited tool router. */
  roomCommand: (
    tool: string,
    args: Record<string, unknown>
  ) => Promise<{ status: string; error?: string; token?: string | null }>
  getInitiative: () => Promise<InitiativeStatus | null>
  getResources: () => Promise<ResourceState | null>
  getLocation: () => Promise<LocationState | null>
  setLocation: (settings: LocationSettings) => Promise<LocationState | null>
  refreshLocation: () => Promise<LocationState | null>
  searchPlaces: (query: string) => Promise<SearchResult[] | null>
  reversePlace: (latitude: number, longitude: number) => Promise<{ label: string } | null>
  getWeather: () => Promise<WeatherState | null>
  openLocationSettings: () => Promise<void>
  holdResources: (on: boolean, shutdownRoom?: boolean) => Promise<ResourceState | null>
  openExternal: (url: string) => Promise<boolean>
  getPersonas: () => Promise<PersonaChoice | null>
  choosePersona: (name: string) => Promise<PersonaChoice | null>
  getResourceHistory: (limit?: number) => Promise<ResourceLedger | null>
  getResourceNow: () => Promise<ResourceReading | null>
  setInitiative: (paused: boolean) => Promise<InitiativeStatus | null>
  setMindSettings: (patch: MindSettingsPatch) => Promise<InitiativeStatus | null>
  sayWaiting: (summary: string) => Promise<SaidWaiting | null>
  getDecisions: () => Promise<{ decisions: MindDecision[]; events: unknown[] }>
  getUpdateStatus: () => Promise<UpdateStatus>
  consumeUpdateResult: () => Promise<UpdateResult | null>
  getUpdateChannel: () => Promise<UpdateChannel>
  setUpdateChannel: (channel: UpdateChannel) => Promise<UpdateChannel>
  checkForUpdate: () => Promise<UpdateCheck>
  startUpdate: () => Promise<boolean>
  getMemory: () => Promise<MemoryPage>
  getMemoryGraph: (mode: MemoryGraphMode) => Promise<MemoryGraphPage>
  clearMemory: () => Promise<boolean>
  getAccounts: () => Promise<AccountPage>
  getAccountCatalog: () => Promise<AccountToolkit[]>
  configureAccounts: (apiKey: string) => Promise<{ ok: boolean; detail: string }>
  connectAccount: (toolkit: string) => Promise<{ ok: boolean; detail: string }>
  refreshAccount: (connectionId: string) => Promise<{ ok: boolean; detail: string }>
  setAccountEnabled: (connectionId: string, enabled: boolean) => Promise<boolean>
  deleteAccount: (connectionId: string) => Promise<boolean>
  setAccountPolicy: (
    toolkit: string,
    update: { scope?: 'read' | 'write' | 'admin'; sync_enabled?: boolean }
  ) => Promise<boolean>
  syncAccount: (toolkit?: string, connectionId?: string) => Promise<boolean>
  getConnectors: () => Promise<ConnectorsPage>
  connectConnector: (
    slug: string
  ) => Promise<{ ok: boolean; detail: string; connectionId?: string }>
  getConnectorStatus: (slug: string) => Promise<ConnectorRow | null>
  setConnectorScope: (slug: string, scope: 'read' | 'write' | 'admin') => Promise<boolean>
  disconnectConnector: (connectionId: string) => Promise<boolean>
  getTelegram: () => Promise<TelegramStatus | null>
  telegram: (action: TelegramAction, value?: string | boolean) => Promise<TelegramResult>
  openTelegramLink: (url: string) => Promise<boolean>
  getMcpServers: () => Promise<McpServersPage | null>
  getMcpRegistry: (query: string, page: number) => Promise<McpRegistryPage | null>
  installMcpServer: (
    qualifiedName: string,
    env: Record<string, string>
  ) => Promise<{ ok: boolean; detail: string }>
  deleteMcpServer: (id: string) => Promise<boolean>
  getChat: (threadId?: string) => Promise<ChatPage>
  getChatThreads: (archived?: boolean) => Promise<ChatThread[]>
  createChatThread: (title?: string) => Promise<ChatThread | null>
  updateChatThread: (
    id: string,
    update: { title?: string; archived?: boolean }
  ) => Promise<ChatThread | null>
  setChatThreadModel: (
    id: string,
    selection: { provider?: string; model?: string; effort?: string }
  ) => Promise<ChatThread | null>
  exportChatThread: (id: string) => Promise<{ saved: string; error?: string }>
  deleteChatThread: (id: string) => Promise<boolean>
  /** Hand an inline `clarify`/`ask_secret` answer back to the waiting turn. */
  settleChatAsk: (id: string, answer: string) => Promise<boolean>
  uploadChatAttachment: (input: {
    threadId: string
    name: string
    mediaType: string
    data: string
  }) => Promise<ChatAttachment | null>
  removeChatAttachment: (id: string) => Promise<boolean>
  getChatAttachment: (id: string) => Promise<{ mediaType: string; data: string } | null>
  sendChat: (
    message: string,
    override?: { provider?: string; model?: string; effort?: string }
  ) => Promise<ChatReply | null>
  streamChat: (
    message: string,
    override?: { provider?: string; model?: string; effort?: string },
    context?: {
      threadId?: string
      attachmentIds?: string[]
      editMessageId?: number
      regenerateMessageId?: number
      resumeJob?: string
    }
  ) => Promise<boolean>
  cancelChat: () => Promise<boolean>
  onChatDelta: (listener: (event: Record<string, unknown>) => void) => () => void
  clearChat: (threadId?: string) => Promise<boolean>
  startChatDictation: (
    language?: string,
    handsFree?: boolean
  ) => Promise<{ id: string; input?: string } | null>
  pushChatDictationAudio: (
    id: string,
    pcm16: string,
    reference?: string
  ) => Promise<{ kind: string; text: string } | null>
  stopChatDictation: (id: string) => Promise<{ kind: string; text: string } | null>
  cancelChatDictation: (id: string) => Promise<boolean>
  copyText: (text: string) => Promise<boolean>
  openMaintenanceTerminal: (action: MaintenanceAction) => Promise<boolean>
  getSchedules: () => Promise<SchedulePage | null>
  /** Whether a meeting is being recorded. Polled by the status-bar indicator. */
  getMeetingNow: () => Promise<RecordingNow | null>
  getMeetings: () => Promise<MeetingsPage | null>
  getMeeting: (id: string) => Promise<MeetingCard | null>
  /** The only call that opens a microphone for a meeting. */
  startMeeting: (title: string) => Promise<MeetingCard | null>
  stopMeeting: (id: string) => Promise<MeetingCard | null>
  acceptMeetingConsent: () => Promise<{ accepted: boolean } | null>
  forgetMeeting: (id: string) => Promise<{ removed: boolean } | null>
  /** Fold what scrolled out of this conversation into its running summary. */
  compactThread: (id: string) => Promise<{ folded: boolean; summary: string } | null>
  /** The board. With `after`, the Gateway holds the request until it changes. */
  getJobs: (after?: number) => Promise<JobBoard | null>
  getJob: (id: string) => Promise<JobCard | null>
  addJob: (body: { title: string; body?: string; assignee?: string }) => Promise<JobCard | null>
  updateJob: (
    id: string,
    body: { status?: string; reason?: string; title?: string; body?: string }
  ) => Promise<JobCard | null>
  commentOnJob: (id: string, body: string) => Promise<{ steered: boolean } | null>
  getAutomations: () => Promise<AutomationPage | null>
  addAutomation: (body: {
    name: string
    trigger: string
    action: string
    arguments?: Record<string, unknown>
    match?: Record<string, unknown>
    enabled?: boolean
  }) => Promise<AutomationRule | null>
  setAutomationEnabled: (id: string, enabled: boolean) => Promise<AutomationRule | null>
  removeAutomation: (id: string) => Promise<{ removed: boolean } | null>
  /** Fire one rule by hand, with a made-up event: the dry run. */
  runAutomation: (id: string, event: Record<string, unknown>) => Promise<unknown>
  getBrowser: () => Promise<BrowserStatus>
  getComputer: (after?: number) => Promise<import('../shared/computer').ComputerStatus>
  getAgents: (after?: number) => Promise<import('../shared/agents').AgentsFeed | null>
  getAgentJob: (id: string) => Promise<import('../shared/agents').AgentJobDetail | null>
  stopAgentJob: (id: string) => Promise<{ ok: boolean; detail?: string } | null>
  getAsking: () => Promise<import('../shared/asking').Asking>
  settleAsking: (
    id: string,
    state: import('../shared/asking').Settled,
    answer?: string
  ) => Promise<{ ok: boolean; state: string }>
  computerControl: (
    command: import('../shared/computer').ComputerCommand
  ) => Promise<import('../shared/computer').ComputerStatus>
  browserExportHelper: () => Promise<void>
  browserImport: (
    profile: string,
    kind: 'cookies' | 'passwords'
  ) => Promise<{ imported: number; skipped: number } | null>
  placeBrowser: (placement: BrowserPlacement | null) => Promise<void>
  browserAction: (
    id: string,
    revision: number,
    action: string,
    arguments_: Record<string, unknown>
  ) => Promise<unknown>
  onBrowserReveal: (callback: () => void) => () => void
  startBrowser: (body: BrowserStart) => Promise<BrowserSession>
  browserControl: (id: string, revision: number, command: BrowserCommand) => Promise<BrowserSession>
  browserProfile: (body: BrowserProfileEdit) => Promise<unknown>
  browserSaveDownload: (id: string, artifact: string, destination: string) => Promise<unknown>
  addSchedule: (body: {
    name: string
    when: string
    message?: string
    action?: string
    insist?: boolean
    mode?: 'action' | 'agent'
    prompt?: string
    provider?: string
    model?: string
    effort?: string
    tool_names?: string[]
    delivery?: string
    repeat_count?: number | null
  }) => Promise<SchedulePage | null>
  updateSchedule: (id: number, body: NewSchedule) => Promise<SchedulePage | null>
  scheduleAction: (
    id: number,
    action: 'remove' | 'enable' | 'disable' | 'run'
  ) => Promise<SchedulePage | null>
  getPlugins: () => Promise<PluginPage | null>
  pluginAction: (
    name: string,
    action: 'install' | 'update' | 'remove'
  ) => Promise<PluginPage | null>
  getSetup: () => Promise<SetupPage | null>
  getHardware: () => Promise<HardwareAnswer | null>
  setHardware: (useGpu: boolean) => Promise<HardwareAnswer | null>
  installComponent: (name: string) => Promise<SetupPage | null>
  removeComponent: (name: string) => Promise<SetupPage | null>
  getInstalledSkills: () => Promise<SkillsPage | null>
  pinSkill: (name: string, pinned: boolean) => Promise<unknown>
  archiveSkill: (name: string) => Promise<unknown>
  restoreSkill: (name: string) => Promise<unknown>
  getSkillStore: () => Promise<{ skills: StoreSkill[]; sources: string[] } | null>
  reviewSkill: (repo: string, path: string) => Promise<SkillReview | null>
  installSkill: (staged: string) => Promise<{ ok: boolean; detail: string } | null>
  removeSkill: (name: string) => Promise<{ ok: boolean; detail: string } | null>
  getMcp: () => Promise<{ servers: McpServerRow[] } | null>
  runDoctor: () => Promise<DoctorReport | null>
  healDoctor: (includeConfirmed: boolean) => Promise<{ report: DoctorReport } | null>
  copyDiagnostics: () => Promise<string | null>
  getLogs: (
    subsystem: string
  ) => Promise<{ subsystem: string; lines: string[]; available: string[] } | null>
  getServices: () => Promise<ServiceReport[]>
  retryService: (name: string) => Promise<boolean>
  onServices: (listener: (reports: ServiceReport[]) => void) => () => void
  getProviders: () => Promise<ProviderPage | null>
  getUsage: (refresh?: boolean) => Promise<UsagePage | null>
  connectLocal: (
    name: string
  ) => Promise<{ connected: boolean; models: number; detail: string } | null>
  getModels: (options?: { provider?: string; refresh?: boolean }) => Promise<ModelPage | null>
  getUpstreams: (model?: string) => Promise<UpstreamPage | null>
  getVoices: () => Promise<VoicePage | null>
  getRecognisers: () => Promise<RecogniserPage | null>
  getAnnouncerVoices: () => Promise<AnnouncerVoices | null>
  getVoiceClones: () => Promise<VoiceClonePage | null>
  addVoiceClone: (engine: string, name: string) => Promise<{ ok: boolean; detail: string }>
  removeVoiceClone: (engine: string, voice: string) => Promise<boolean>
  getVoiceActivity: () => Promise<VoiceActivity | null>
  getCalendar: () => Promise<{
    connected: boolean
    events: CalendarEvent[]
    reason?: string
  } | null>
  getWake: () => Promise<WakeStatus | null>
  setProviderSettings: (values: Record<string, string>) => Promise<ProviderPage | null>
  getMemorySettings: () => Promise<MemoryPolicy | null>
  setMemorySettings: (update: MemorySettingsUpdate) => Promise<MemoryPolicy | null>
  getSkillProposal: () => Promise<SkillProposal | null>
  settleSkillProposal: (accept: boolean) => Promise<boolean>
  getLanguage: () => Promise<LanguagePolicy | null>
  setLanguage: (update: LanguageUpdate) => Promise<LanguagePolicy | null>
  getWorkspace: () => Promise<WorkspacePolicy | null>
  setWorkspace: (update: WorkspaceUpdate) => Promise<WorkspacePolicy | null>
  chooseFolder: () => Promise<string>
  chooseMemoryFiles: () => Promise<string[]>
  reviseMemory: (id: number, subject: string, body: string) => Promise<unknown>
  deleteMemory: (id: number) => Promise<unknown>
  editEntity: (name: string, renameTo: string, remove: boolean) => Promise<unknown>
  getImportSources: () => Promise<MemoryImportSources | null>
  getHonchoWorkspaces: () => Promise<{ workspaces: string[]; detail: string } | null>
  previewMemoryImport: (request: MemoryImportRequest) => Promise<MemoryImportPreview | null>
  importMemories: (request: MemoryImportRequest) => Promise<MemoryImportResult | null>
  answerQuestion: (id: string, answer: string) => Promise<boolean>
  saveSecret: (update: { id: string; name: string; value: string }) => Promise<boolean>
  startOauth: (name: string) => Promise<{ ok: boolean; detail: string }>
  pollOauth: (name: string) => Promise<Record<string, unknown> | null>
  disconnectProvider: (name: string) => Promise<ProviderPage | null>
  getIdentity: () => Promise<IdentityStatus | null>
  setIdentity: (update: { soul?: string; user?: string }) => Promise<IdentityStatus | null>
  getRoomState: () => Promise<{
    status: string
    result: { live: boolean; stale?: boolean; state: Record<string, unknown> } | null
    error: string | null
  } | null>
  resolveConfirmation: (token: string, decision: 'approve' | 'deny') => Promise<RuntimeStatus>
  previewAssistantState: (state: AssistantState) => void
  publishVoiceState: (state: AssistantState) => void
  setIslandSize: (size: { width: number; height: number }) => void
  setIslandInteraction: (mode: IslandInteractionMode) => void
  minimizeWindow: () => void
  toggleMaximizeWindow: () => void
  closeWindow: () => void
  restartAll: () => Promise<boolean>
  shutdownAll: () => Promise<boolean>
  getWindowState: () => Promise<{ isMaximized: boolean }>
  onWindowState: (listener: (state: { isMaximized: boolean }) => void) => () => void
  setTranslucency: (intensity: number) => Promise<number>
}

export interface MarviBuildInfo {
  version: string
  commit: string
  buildTime: string
  platform: string
  arch: string
  updateChannel: string
}

declare global {
  interface Window {
    marvi: MarviDesktopApi
  }
}
