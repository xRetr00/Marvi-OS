import { ContextSettings } from './components/context-settings'
import { Tr } from './store/locale'
import { useStore } from '@nanostores/react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { useCallback, useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import {
  Activity,
  ArchiveRestore,
  Box,
  BookOpen,
  Bug,
  Brain,
  Camera,
  CheckCircle2,
  Clock3,
  Database,
  Eye,
  FolderOpen,
  Globe,
  Gauge,
  History,
  House,
  KeyRound,
  Languages,
  Lightbulb,
  Info,
  Keyboard,
  Mic,
  Pause,
  PackageCheck,
  Palette,
  PanelLeftClose,
  PanelLeftOpen,
  Play,
  Power,
  Radio,
  RefreshCw,
  Route,
  Server,
  Settings,
  ShieldAlert,
  ShieldCheck,
  ShieldOff,
  Sparkles,
  Stethoscope,
  Trash2,
  Users,
  Volume2,
  VolumeX,
  Waves,
  Wifi,
  Wrench,
  X,
  type LucideIcon
} from 'lucide-react'

import appIcon from './assets/app-icon.png'
import { BootFailureOverlay } from './components/BootFailureOverlay'
import { ConversationBar } from './components/conversation-bar'
import { ModelsPanel } from './components/models-panel'
import { UsagePanel } from './components/usage-panel'
import { ProcessingCard } from './components/ui/processing-card'
import { GlyphSpinner } from './components/ui/glyph-spinner'
import { Picker, type PickerOption } from './components/ui/picker'
import { WakeConfidence } from './components/wake-confidence'
import { ModelPicker } from './components/ui/model-picker'
import { ConnectingOverlay } from './components/ConnectingOverlay'
import { DynamicIsland } from './components/DynamicIsland'
import { BrowserIsland } from './components/browser-island'
import { useBrowserHandoff } from './components/browser-handoff'
import { ComputerIsland } from './components/computer-island'
import { useComputerActivity } from './components/computer-activity'
import { AskingCard } from './components/asking-card'
import { useAsking } from './components/asking'
import {
  ANNOUNCEMENT_GLANCE_MS,
  ISLAND_AUTO_EXPAND_MS,
  ISLAND_ENTER_SECONDS,
  ISLAND_LINE_CLIP,
  ISLAND_OPEN_CLIP,
  ISLAND_EXIT_SECONDS,
  ISLAND_REDUCED_MOTION_SECONDS,
  islandDisplayState,
  islandHasOrb,
  islandInteractionMode,
  islandPresentationKey
} from './components/island-presentation'
import { VoiceOrb } from './orb'
import { ElectricGazeBackground } from './components/ElectricGazeBackground'
import { HapticsProvider } from './components/HapticsProvider'
import { TitleBar } from './components/TitleBar'
import { HotkeysWindow } from './components/hotkeys-window'
import {
  ShellContextMenu,
  type ShellMenuAction,
  type ShellMenuSurface
} from './components/ui/shell-context-menu'
import { Chat } from './chat'
import { AbstractIcon, type AbstractIconName } from './components/abstract-icon'
import { CalendarCard, VoiceActivityCard } from './components/voice-cards'
import { MicIsland } from './components/background-voice'
import { useBackgroundVoice } from './components/use-background-voice'
import { MacShell } from './components/mac-shell'
import { MacVoice } from './components/mac-voice'
import { VoiceStatus } from './components/voice-status'
import { MessageTiming } from './components/message-timing'
import { GraphNodePanel } from './components/graph-node-panel'
import { ArcMemoryGraph } from './components/arc-memory-graph'
import { AboutUpdates, VersionPopover } from './components/update-controls'
import { AgentsStatusItem } from './components/agents/agents'
import { startUpdatePolling } from './store/update-state'
import { TooltipProvider, UiTooltip } from './components/ui/tooltip'
import { TechnicalText } from './components/ui/technical-text'
import {
  ControlButton,
  ControlEmpty,
  ControlPage,
  ControlPill,
  ControlRow,
  ControlSection
} from './components/control-surface'
import { ConnectorsPanel } from './components/connectors/ConnectorsPanel'
import { ChannelsPanel } from './components/channels/ChannelsPanel'
import { ServiceLogo } from './lib/serviceLogos'
import { McpPanel } from './components/mcp/McpPanel'
import { CapabilityPluginsPanel } from './components/capabilities/CapabilityPluginsPanel'
import { ActivityPage } from './components/activity-page'
import { MemoryHealth } from './components/memory-health'
import { CronjobsPage } from './components/cronjobs-page'
import { MeetingsPage } from './components/meetings/meetings-page'
import { RecordingDot } from './components/meetings/recording-dot'
import { WorkflowsPage } from './components/workflows/workflows-page'
import { BrowserPage } from './components/browser-page'
import { PersonaPicker } from './components/persona-picker'
import { ResourcesPage } from './components/resources-page'
import { MindPage } from './components/mind-page'
import { VisitorPhotos, type VisitorSighting } from './components/visitor-photos'
import { OverviewPage } from './components/overview-page'
import {
  filterInstalledSkills,
  filterStoreSkills,
  skillStoreSources
} from './components/capabilities/capability-library'
import { ContextStatus } from './chat/components/ContextStatus'
import { $chatContextStatus } from './store/chat-context'
import { $interfaceDirection, $interfaceLocale, INTERFACE_LOCALE_LABELS, INTERFACE_LOCALES, formatDate, interpolate, setInterfaceDirection, setInterfaceLocale, t } from './store/locale'
import { gatewayCopy } from './store/gateway-copy'
import { $recognisers, chooseRecogniser, refreshRecognisers } from './store/recognisers'

function stateTone(state: string | undefined): 'neutral' | 'ready' | 'warning' | 'danger' {
  if (state === 'ready' || state === 'connected' || state === 'active' || state === 'running') {
    return 'ready'
  }
  if (state === 'error' || state === 'failed' || state === 'offline' || state === 'stopped') {
    return 'danger'
  }
  if (state === 'pending' || state === 'starting' || state === 'degraded') return 'warning'
  return 'neutral'
}

/** Settings shows the device rows in full words. "ALWAYS ON" was printed
 * unconditionally, including with the Gateway offline; "?" is the honest answer
 * when nothing has been able to look. */
const DEVICE_COPY: Record<DeviceState, string> = {
  on: 'ALWAYS ON',
  off: 'OFF',
  unknown: 'UNKNOWN'
}
import { $runtimeState, $voiceState, applyRuntimeState } from './store/voice-state'
import {
  $backgroundMode,
  setBackgroundMode,
  setBackgroundOpacity,
  $backgroundOpacity
} from './store/background'
import { $translucency, setTranslucency } from './store/translucency'
import {
  $appearanceStyle,
  $fontFamily,
  setAppearanceStyle,
  setFontFamily,
  type AppearanceStyle,
  type FontFamily
} from './store/appearance'
import {
  $sessionMetrics,
  observeVoicePhase,
  sessionTimingStats,
  tickSession,
  updateSessionUsage
} from './store/session-metrics'
import { getHapticsMuted, haptic, setHapticsMuted } from './lib/haptics'
import type {
  FaceLibrary,
  DeviceState,
  AuxiliaryPage,
  IdentityStatus,
  MemoryPage,
  MemoryEntry,
  MemoryImportPreview,
  MemoryImportRequest,
  MemoryImportResult,
  MemoryImportSources,
  MemoryGraphMode,
  MemoryGraphNode,
  MemoryGraphPage,
  ModelPage,
  PluginPage,
  ProviderPage,
  ProviderRow,
  RoomEvent,
  RuntimeStatus,
  ServiceReport,
  SkillReview,
  SkillProposal,
  SkillsPage,
  StoreSkill,
  AnnouncerVoices,
  VoiceClonePage,
  VoicePage,
  PendingQuestion,
  PendingSecret,
  LanguagePolicy,
  LanguageUpdate,
  MaintenanceAction,
  MemoryPolicy,
  MemorySettingsUpdate,
  WakeStatus,
  WorkspacePolicy,
  WorkspaceUpdate
} from '../../shared/runtime'
import { deviceState } from '../../shared/runtime'
import type { IslandAlignment, IslandPlacement } from '../../main/island-window'
import {
  DEFAULT_PET_PREFERENCES,
  type PetPreferences,
  type PetScale,
  type PetSide
} from '../../main/pet-window'
import { $heard, $spoken, subtitleTail } from './store/transcript'
import { deviceStanding, deviceStory, deviceTone } from './room-devices'
import { refresh, usePolled } from './hooks/usePolled'
import { $voiceLink, sayAsUser, startVoice, stopVoice } from './store/voice-session'
import { $voices, refreshVoices } from './store/voices'

/**
 * The sidebar, grouped by what a page is *for*.
 *
 * It was one flat list of eighteen entries numbered `01`..`18`. The numbers
 * implied an order that does not exist — nobody works through Marvi from
 * Overview to About — and a list that long with no structure is a list you
 * scan every time instead of learning. Five groups, each answering a different
 * question, and no numbers.
 */
/**
 * The sidebar: the things you use.
 *
 * Everything you *configure* moved behind the gear. Eighteen destinations in
 * one column meant scanning past ten pages you open twice a month to reach the
 * three you open constantly.
 */
const NAV_GROUPS = [
  { label: 'Core', items: ['Overview', 'Voice', 'Chat'] },
  { label: 'Context', items: ['Vision', 'Room', 'Activity', 'Meetings', 'Resources'] },
  { label: 'Cortex', items: ['DMN', 'Graph', 'Mind'] },
  {
    label: 'Capabilities',
    items: ['Skills', 'Cronjobs', 'Workflows', 'Connectors', 'Channels', 'MCP', 'Plugins']
  }
] as const

/** Behind the gear: the things you set up. */
const SETTINGS_VOICE_PAGES = ['Speech recognition', 'Wake word', 'Voice synthesis'] as const
const SETTINGS_APPEARANCE_PAGES = [
  'Themes',
  'Fonts',
  'Window',
  'Dynamic Island',
  'Desktop companion'
] as const

const SETTINGS_GROUPS = [
  {
    gapBefore: false,
    items: ['Providers', 'Models', 'Usage', 'Memory', 'Context and Mind', 'Tools', 'Plugins']
  },
  {
    gapBefore: true,
    items: ['Voice', 'Appearance', 'Preferences', 'About']
  }
] as const

type Page = (typeof NAV_GROUPS)[number]['items'][number]
type SettingsPage =
  | Exclude<(typeof SETTINGS_GROUPS)[number]['items'][number], 'Voice' | 'Appearance'>
  | (typeof SETTINGS_VOICE_PAGES)[number]
  | (typeof SETTINGS_APPEARANCE_PAGES)[number]

const NAV_CODES: Record<Page, string> = {
  Overview: 'OV',
  Voice: 'VO',
  Chat: 'CH',
  Vision: 'VI',
  Room: 'RM',
  Activity: 'AC',
  Meetings: 'ME',
  Resources: 'RS',
  DMN: 'DM',
  Graph: 'GR',
  Mind: 'MI',
  Skills: 'SK',
  Cronjobs: 'CJ',
  Workflows: 'WF',
  Connectors: 'CN',
  Channels: 'CL',
  MCP: 'MC',
  Plugins: 'PL'
}

const NAV_ICONS: Record<Page, AbstractIconName> = {
  Overview: 'overview',
  Voice: 'voice',
  Chat: 'chat',
  Vision: 'vision',
  Room: 'room',
  Activity: 'activity',
  Meetings: 'meetings',
  Resources: 'overview',
  DMN: 'identity',
  Graph: 'memory',
  Mind: 'mind',
  Skills: 'skills',
  Cronjobs: 'schedules',
  Workflows: 'workflows',
  Connectors: 'connectors',
  Channels: 'channels',
  MCP: 'mcp',
  Plugins: 'plugins'
}

const SETTINGS_ICONS: Record<SettingsPage | 'Voice' | 'Appearance', AbstractIconName> = {
  'Context and Mind': 'mind',
  Providers: 'providers',
  Models: 'models',
  Usage: 'activity',
  Memory: 'memory',
  Tools: 'tools',
  Plugins: 'plugins',
  Voice: 'voice',
  'Speech recognition': 'microphone',
  'Voice synthesis': 'speaker',
  'Wake word': 'voice',
  Appearance: 'preferences',
  Themes: 'preferences',
  Fonts: 'preferences',
  Window: 'preferences',
  'Dynamic Island': 'preferences',
  'Desktop companion': 'preferences',
  Preferences: 'preferences',
  About: 'about'
}

const SIDEBAR_TOOLS: ReadonlyArray<{
  action: MaintenanceAction
  command: string
  icon: LucideIcon
  label: string
}> = [
  { action: 'doctor', command: 'marvi doctor', icon: Stethoscope, label: 'Check system' },
  { action: 'setup', command: 'marvi setup', icon: PackageCheck, label: 'Run setup' },
  { action: 'models', command: 'marvi models list', icon: Box, label: 'List models' },
  { action: 'diagnostics', command: 'marvi diagnostics', icon: Bug, label: 'Diagnostics' }
]

interface BuildInfo {
  version: string
  commit: string
  buildTime: string
  platform: string
  arch: string
  updateChannel: string
}

function MainSurface(): React.JSX.Element {
  const interfaceLocale = useStore($interfaceLocale)
  const voice = useStore($voiceState)
  const runtime = useStore($runtimeState)
  // For the header's status, which is the same session state the field shows.
  const voiceLink = useStore($voiceLink)
  const translucency = useStore($translucency)
  const chatContextStatus = useStore($chatContextStatus)
  const [page, setPage] = useState<Page>('Overview')
  // Opening a browser used to navigate the whole window to a Browser page,
  // which takes you away from the conversation that asked for it -- you are
  // talking to her, she opens a page, and the thing you were doing disappears.
  // It is a pane beside the conversation now, the way it is when you watch
  // somebody drive a browser next to a chat.
  const [browsing, setBrowsing] = useState(false)
  const [hotkeysOpen, setHotkeysOpen] = useState(false)
  useEffect(() => window.marvi.onBrowserReveal?.(() => setBrowsing(true)), [])
  const [collapsed, setCollapsed] = useState(false)
  const [chatSidebarHidden, setChatSidebarHidden] = useState(false)
  const [settings, setSettings] = useState<SettingsPage | null>(null)
  const [version, setVersion] = useState('0.1.0-dev.0')
  const [hapticsMuted, setHapticsMutedState] = useState(getHapticsMuted)
  const [maintenancePending, setMaintenancePending] = useState<MaintenanceAction | null>(null)
  const [maintenanceError, setMaintenanceError] = useState('')

  useEffect(() => {
    void window.marvi?.getVersion().then(setVersion)
    void window.marvi?.getRuntime().then(applyRuntimeState)
    const stopRuntime = window.marvi?.onRuntime(applyRuntimeState)
    const stopUpdates = startUpdatePolling()
    return () => {
      stopRuntime?.()
      stopUpdates()
    }
  }, [])

  useEffect(
    () =>
      window.marvi?.onNavigate((next) => {
        setSettings(null)
        setPage(next)
      }),
    []
  )

  useEffect(() => {
    if (runtime.resources.low_resource && voiceLink !== 'off') void stopVoice()
  }, [runtime.resources.low_resource, voiceLink])

  // The two hotkeys main cannot carry out by itself: stopping a live session
  // lives in the voice store, and the shortcuts window is a renderer surface.
  useEffect(
    () =>
      window.marvi?.onHotkey((action) => {
        if (action === 'stop') void stopVoice()
        if (action === 'hotkeys') setHotkeysOpen(true)
      }),
    []
  )

  useEffect(() => {
    let disposed = false
    const poll = async (): Promise<void> => {
      const usage = await window.marvi?.getUsage(false)
      if (!disposed && usage) updateSessionUsage(usage.totals)
    }
    void poll()
    const usageTimer = setInterval(() => void poll(), 4_000)
    const clockTimer = setInterval(() => tickSession(), 1_000)
    return () => {
      disposed = true
      clearInterval(usageTimer)
      clearInterval(clockTimer)
    }
  }, [])

  useEffect(() => {
    observeVoicePhase(voice.phase)
  }, [voice.phase])

  useEffect(() => {
    // Deliberately does not join. Marvi used to enter the room the moment the
    // app opened and stay there, which meant speech recognition running and a
    // model listening for as long as the window was open — a cost with no
    // conversation attached to it.
    //
    // A session is something you start: the Join button, or the wake word,
    // which is the same act without a keyboard. Both mean "listen now".
    //
    // It also fixed a race. The agent needs about twenty seconds to load its
    // speech models before it can accept work, and joining on open created
    // the room well inside that window — so no worker was available, no job
    // dispatched, and the page sat on READY with nothing behind it.
    return () => {
      void stopVoice()
    }
  }, [])

  useEffect(() => {
    // Mirror the persisted translucency lever to the main process on boot.
    window.marvi?.setTranslucency(translucency)
  }, [translucency])

  const navigate = (item: Page): void => {
    if (item !== page) haptic('tap')
    setPage(item)
  }

  const toggleSidebar = (): void => {
    const next = !collapsed
    haptic('selection')
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (!document.startViewTransition || reduceMotion) {
      setCollapsed(next)
      return
    }
    document.startViewTransition(() => {
      flushSync(() => setCollapsed(next))
    })
  }

  const toggleHaptics = (): void => {
    const next = !hapticsMuted
    setHapticsMuted(next)
    setHapticsMutedState(next)
    if (!next) haptic('success')
  }

  const refreshRuntime = (): void => {
    void window.marvi?.getRuntime().then(applyRuntimeState)
  }

  const openMaintenanceTerminal = async (action: MaintenanceAction): Promise<void> => {
    if (maintenancePending) return
    setMaintenancePending(action)
    setMaintenanceError('')
    try {
      const opened = await window.marvi?.openMaintenanceTerminal(action)
      if (!opened) throw new Error('Windows could not open the maintenance terminal.')
      haptic('success')
    } catch (cause) {
      haptic('warning')
      setMaintenanceError(
        cause instanceof Error ? cause.message : 'The maintenance terminal could not be opened.'
      )
    } finally {
      setMaintenancePending(null)
    }
  }

  const pageContextActions = (): ShellMenuAction[] => {
    switch (page) {
      case 'Overview':
        return [
          { icon: RefreshCw, label: 'Refresh system status', onSelect: refreshRuntime },
          { icon: Waves, label: 'Open Voice', onSelect: () => navigate('Voice') },
          { icon: Activity, label: 'Open Activity', onSelect: () => navigate('Activity') },
          {
            icon: Settings,
            label: 'Open settings',
            onSelect: () => setSettings('Preferences'),
            separatorBefore: true
          }
        ]
      case 'Voice':
        if (runtime.components.mac_voice) {
          return [
            { icon: House, label: 'Return to Overview', onSelect: () => navigate('Overview') },
            { icon: Settings, label: 'Providers', onSelect: () => setSettings('Providers') }
          ]
        }
        if (runtime.resources.low_resource) {
          return [
            {
              icon: Pause,
              label: 'Voice not working in low-resource mode',
              onSelect: () => undefined
            }
          ]
        }
        return [
          {
            icon: voice.phase === 'ready' || voice.phase === 'error' ? Play : Pause,
            label:
              voice.phase === 'ready' || voice.phase === 'error'
                ? 'Start voice session'
                : 'Stop voice session',
            onSelect: () =>
              void (voice.phase === 'ready' || voice.phase === 'error' ? startVoice() : stopVoice())
          },
          {
            icon: Mic,
            label: 'Speech recognition',
            onSelect: () => setSettings('Speech recognition')
          },
          { icon: Waves, label: 'Wake word', onSelect: () => setSettings('Wake word') },
          {
            icon: Volume2,
            label: 'Voice synthesis',
            onSelect: () => setSettings('Voice synthesis')
          }
        ]
      case 'Chat':
        return [
          { icon: Box, label: 'Choose models', onSelect: () => setSettings('Models') },
          { icon: Gauge, label: 'View usage', onSelect: () => setSettings('Usage') },
          {
            icon: House,
            label: 'Return to Overview',
            onSelect: () => navigate('Overview'),
            separatorBefore: true
          }
        ]
      case 'Vision':
      case 'Room':
      case 'Activity':
        return [
          { icon: Camera, label: 'Open Vision', onSelect: () => navigate('Vision') },
          { icon: House, label: 'Open Room', onSelect: () => navigate('Room') },
          { icon: Activity, label: 'Open Activity', onSelect: () => navigate('Activity') },
          {
            icon: Settings,
            label: 'Capability settings',
            onSelect: () => setSettings('Plugins'),
            separatorBefore: true
          }
        ]
      case 'DMN':
      case 'Graph':
      case 'Mind':
        return [
          { icon: Users, label: "Open Marvi's DMN", onSelect: () => navigate('DMN') },
          { icon: Database, label: 'Open Graph', onSelect: () => navigate('Graph') },
          { icon: Brain, label: 'Open Mind', onSelect: () => navigate('Mind') },
          {
            icon: Settings,
            label: 'Memory settings',
            onSelect: () => setSettings('Memory'),
            separatorBefore: true
          }
        ]
      default:
        return [
          { icon: Sparkles, label: 'Open Skills', onSelect: () => navigate('Skills') },
          { icon: Route, label: 'Open Connectors', onSelect: () => navigate('Connectors') },
          { icon: Server, label: 'Open MCP', onSelect: () => navigate('MCP') },
          {
            icon: Settings,
            label: 'Capability settings',
            onSelect: () => setSettings('Plugins'),
            separatorBefore: true
          }
        ]
    }
  }

  const contextActions = (surface: ShellMenuSurface): ShellMenuAction[] => {
    if (surface === 'sidebar') {
      return [
        {
          icon: collapsed ? PanelLeftOpen : PanelLeftClose,
          label: collapsed ? 'Expand navigation' : 'Collapse navigation',
          onSelect: toggleSidebar,
          disabled: page === 'Chat'
        },
        {
          icon: House,
          label: 'Overview',
          onSelect: () => navigate('Overview'),
          separatorBefore: true
        },
        { icon: Waves, label: 'Voice', onSelect: () => navigate('Voice') },
        { icon: Settings, label: 'Settings', onSelect: () => setSettings('Preferences') }
      ]
    }
    if (surface === 'statusbar') {
      return [
        { icon: RefreshCw, label: 'Refresh service status', onSelect: refreshRuntime },
        { icon: Waves, label: 'Open Voice status', onSelect: () => navigate('Voice') },
        {
          icon: voice.yolo ? CheckCircle2 : ShieldOff,
          label: voice.yolo ? 'Switch to Confirm mode' : 'Switch to YOLO mode',
          onSelect: () => void window.marvi?.setYolo(!voice.yolo).then(applyRuntimeState),
          separatorBefore: true
        },
        { icon: Info, label: 'Version and updates', onSelect: () => setSettings('About') }
      ]
    }
    if (surface === 'settings') {
      return [
        { icon: PanelLeftClose, label: 'Close settings', onSelect: () => setSettings(null) },
        { icon: Settings, label: 'Preferences', onSelect: () => setSettings('Preferences') },
        { icon: Info, label: 'About and updates', onSelect: () => setSettings('About') }
      ]
    }
    if (surface === 'titlebar') {
      return [
        {
          icon: hapticsMuted ? Volume2 : VolumeX,
          label: hapticsMuted ? 'Unmute haptics' : 'Mute haptics',
          onSelect: toggleHaptics
        },
        { icon: Settings, label: 'Open settings', onSelect: () => setSettings('Preferences') },
        { icon: Info, label: 'About and updates', onSelect: () => setSettings('About') }
      ]
    }
    return pageContextActions()
  }

  const macVoice = runtime.components.mac_voice
  const statusbar = (
    <footer className="statusbar" data-shell-context="statusbar">
      <div className="statusbar-side">
        <div className="status-health-cluster" aria-label={t('Service health')}>
          <StatusHealthItem
            detail={gatewayCopy(runtime.components.gateway?.detail)}
            icon={Server}
            label={t('Gateway')}
            onOpen={() => navigate('Overview')}
            state={macVoice ? runtime.components.gateway?.state : runtime.state}
          />
          {!macVoice && (
            <StatusHealthItem
              detail={gatewayCopy(runtime.components.livekit?.detail)}
              icon={Radio}
              label={t('RTC')}
              onOpen={() => navigate('Voice')}
              state={runtime.components.livekit?.state}
            />
          )}
          <StatusHealthItem
            detail={macVoice?.detail ?? gatewayCopy(runtime.components.voice?.detail)}
            icon={Waves}
            label={t('Voice')}
            onOpen={() => navigate('Voice')}
            state={macVoice?.state ?? runtime.components.voice?.state}
          />
          {!macVoice && <WakeStatusItem onOpen={() => navigate('Voice')} />}
        </div>
        <VoiceLevelMeter level={voice.level} />
      </div>
      <div className="statusbar-side statusbar-side-right">
        {page === 'Chat' ? <ContextStatus {...chatContextStatus} /> : null}
        <RecordingDot onOpen={() => navigate('Meetings')} />
        <AgentsStatusItem />
        {/* Only when it is on. A Marvi that cannot search the web looks broken
            unless the reason is on screen next to the other modes. */}
        {voice.privacy ? (
          <UiTooltip label={t('Privacy mode — nothing leaves this machine')} side="top">
            <button
              aria-label={t('Privacy mode is on')}
              className="status-item status-mode"
              onClick={() => setSettings('Preferences')}
              type="button"
            >
              <ShieldCheck aria-hidden="true" className="status-mode-icon is-confirm" />
              <span>
                <Tr text={'PRIVATE'} />
              </span>
            </button>
          </UiTooltip>
        ) : null}
        <UiTooltip
          label={`${voice.yolo ? 'YOLO' : 'Confirm'} mode — open confirmation settings`}
          side="top"
        >
          <button
            aria-label={`${voice.yolo ? 'YOLO' : 'Confirm'} mode`}
            className="status-item status-mode"
            onClick={() => setSettings('Preferences')}
            type="button"
          >
            {voice.yolo ? (
              <ShieldOff aria-hidden="true" className="status-mode-icon is-yolo" />
            ) : (
              <CheckCircle2 aria-hidden="true" className="status-mode-icon is-confirm" />
            )}
          </button>
        </UiTooltip>
        <VersionPopover version={version} onOpenAbout={() => setSettings('About')} />
      </div>
    </footer>
  )

  return (
    <ShellContextMenu actions={contextActions}>
      <div className="app-shell">
        <TitleBar
          browserOpen={browsing}
          onBackToMainMenu={page === 'Chat' ? () => navigate('Overview') : undefined}
          onHotkeys={() => setHotkeysOpen(true)}
          hapticsMuted={hapticsMuted}
          onRestart={() => void window.marvi?.restartAll()}
          onSettings={() => setSettings('Preferences')}
          onShutdown={() => void window.marvi?.shutdownAll()}
          onToggleBrowser={
            page === 'Voice' || page === 'Chat' ? () => setBrowsing((open) => !open) : undefined
          }
          onToggleSidebar={
            page === 'Chat' ? () => setChatSidebarHidden((hidden) => !hidden) : toggleSidebar
          }
          onToggleHaptics={toggleHaptics}
          page={settings ?? page}
          sidebarCollapsed={page === 'Chat' ? chatSidebarHidden : collapsed}
        />

        {/* The track width comes from the same state as the sidebar's. An
            `auto` track sizes to the item's max-content and stretches the item
            back to fill it, so the sidebar's own `width: 64px` was correct,
            applied, and visually ignored. */}
        <div
          className="app-body"
          style={{
            // Chat's own two elements — the session sidebar and the
            // conversation — are the first two tracks, and the browser is a
            // third when it is open. `chat-shell` is `display: contents`, so
            // the dock adds a column here rather than nesting a second grid
            // inside one of these. Wrapping them instead put the sidebar in
            // the 1fr and the conversation in the browser's column.
            gridTemplateColumns:
              `${page === 'Chat' ? (chatSidebarHidden ? 0 : 248) : collapsed ? 52 : 212}px 1fr` +
              (page === 'Chat' && browsing ? ' clamp(360px, 42%, 720px)' : '')
          }}
        >
          <ElectricGazeBackground />

          {page === 'Chat' ? (
            // Chat renders outside the shared scroll region, so the browser
            // dock has to exist here too rather than once for both.
            <div className={`chat-shell${browsing ? ' has-browser' : ''}`}>
              <Chat onExit={() => navigate('Overview')} sidebarHidden={chatSidebarHidden} />
              {browsing ? (
                <aside className="browser-pane">
                  <BrowserPage onClose={() => setBrowsing(false)} />
                </aside>
              ) : null}
            </div>
          ) : (
            <>
              {/* Width inline rather than by class. The stylesheet route lost a
              cascade race twice — first to a media query on the grid parent,
              then in a way I could not account for with the correct rule
              present and matching. One value, from the state that decides it,
              with nothing to override it. */}
              <aside
                className={collapsed ? 'sidebar collapsed' : 'sidebar'}
                data-shell-context="sidebar"
                style={{ overflow: 'hidden' }}
              >
                <header className="brand-block">
                  <BrandIcon className="brand-icon-sidebar" />
                  {!collapsed ? (
                    <span className="brand-copy">
                      <strong>
                        <Tr text={'MARVI'} />
                      </strong>
                      <small>{t('LOCAL INTELLIGENCE', interfaceLocale)}</small>
                    </span>
                  ) : null}
                </header>

                <nav aria-label={t('Main navigation', interfaceLocale)}>
                  {NAV_GROUPS.map((group) => (
                    <div className="nav-group" key={group.label}>
                      {!collapsed ? (
                        <h2 className="nav-group-label">
                          {t(group.label, interfaceLocale).toUpperCase()}
                        </h2>
                      ) : null}
                      {group.items.map((item) => (
                        <UiTooltip key={item} label={t(item, interfaceLocale)} side="right">
                          <button
                            className={page === item ? 'nav-item active' : 'nav-item'}
                            aria-label={t(item, interfaceLocale)}
                            aria-current={page === item ? 'page' : undefined}
                            onClick={() => navigate(item)}
                          >
                            <AbstractIcon className="nav-icon" name={NAV_ICONS[item]} size={17} />
                            {!collapsed ? (
                              <span className="nav-label">{t(item, interfaceLocale)}</span>
                            ) : null}
                            {!collapsed ? (
                              <span className="nav-code">{NAV_CODES[item]}</span>
                            ) : null}
                          </button>
                        </UiTooltip>
                      ))}
                    </div>
                  ))}
                </nav>

                <div className="sidebar-tools" aria-label={t('Maintenance terminals')}>
                  {maintenanceError ? (
                    <span className="sidebar-tools-error" role="alert">
                      {maintenanceError}
                    </span>
                  ) : null}
                  {SIDEBAR_TOOLS.map(({ action, command, icon: Icon, label }) => (
                    <UiTooltip
                      key={action}
                      label={`${label} — open ${command} in PowerShell`}
                      side="right"
                    >
                      <button
                        aria-label={`${label}: open ${command} in PowerShell`}
                        aria-busy={maintenancePending === action}
                        className="sidebar-tool"
                        disabled={maintenancePending !== null}
                        onClick={() => {
                          haptic('tap')
                          void openMaintenanceTerminal(action)
                        }}
                        type="button"
                      >
                        {maintenancePending === action ? (
                          <GlyphSpinner ariaLabel={`Opening ${label}`} />
                        ) : (
                          <Icon aria-hidden="true" size={14} />
                        )}
                      </button>
                    </UiTooltip>
                  ))}
                </div>
              </aside>

              <main
                className={page === 'Voice' ? 'content' : 'content control-content'}
                data-shell-context="page"
              >
                {page === 'Voice' ? (
                  <header className="topbar">
                    <div>
                      <AbstractIcon className="topbar-icon" name={NAV_ICONS[page]} size={20} />
                      <h1>{page}</h1>
                    </div>
                    {/* Was `READY / Say Marvi`, hardcoded — the phase and a
                        caption, saying nothing the state could not say for
                        itself, while the real status panel floated over the
                        field competing with the orb for the same glance. The
                        header already had the slot. */}
                    {macVoice ? (
                      <span className="voice-hud-phase">{macVoice.detail}</span>
                    ) : (
                      <VoiceStatus
                        disabled={runtime.resources.low_resource}
                        blocker={
                          runtime.resources.low_resource
                            ? 'Turn off low-resource mode to use voice'
                            : runtime.components.gateway?.state !== 'ready'
                            ? gatewayCopy(runtime.components.gateway?.detail)
                            : runtime.components.voice?.state !== 'ready'
                              ? gatewayCopy(runtime.components.voice?.detail)
                              : runtime.components.livekit?.state !== 'ready'
                                ? gatewayCopy(runtime.components.livekit?.detail)
                                : ''
                        }
                        link={voiceLink}
                        voice={voice}
                        warming={runtime.components.voice?.state === 'starting'}
                      />
                    )}
                  </header>
                ) : null}

                {/* One scroll region for every page; shell chrome stays in its
                own tracks and no page has to manage window overflow. */}
                <div className={`page-scroll${browsing && page === 'Voice' ? ' has-browser' : ''}`}>
                  {page === 'Overview' ? (
                    <OverviewPage
                      device={(which) => deviceState(runtime, which)}
                      onOpenMind={() => navigate('Mind')}
                      runtime={runtime}
                      voice={voice}
                    />
                  ) : page === 'Room' ? (
                    <RoomPanel runtime={runtime} view="room" />
                  ) : page === 'Vision' ? (
                    <RoomPanel runtime={runtime} view="vision" />
                  ) : page === 'Voice' ? (
                    <VoicePanel runtime={runtime} />
                  ) : page === 'Activity' ? (
                    <ActivityPage />
                  ) : page === 'DMN' ? (
                    <div className="dmn-page">
                      <PersonaPicker />
                      <IdentityPanel />
                    </div>
                  ) : page === 'Graph' ? (
                    <MemoryPanel />
                  ) : page === 'Mind' ? (
                    <MindPage />
                  ) : page === 'Resources' ? (
                    <ResourcesPage />
                  ) : page === 'Meetings' ? (
                    <MeetingsPage />
                  ) : page === 'Cronjobs' ? (
                    <CronjobsPage />
                  ) : page === 'Workflows' ? (
                    <WorkflowsPage />
                  ) : page === 'Skills' ? (
                    <SkillsPanel />
                  ) : page === 'Connectors' ? (
                    <ConnectorsPanel />
                  ) : page === 'Channels' ? (
                    <ChannelsPanel />
                  ) : page === 'MCP' ? (
                    <McpPanel />
                  ) : page === 'Plugins' ? (
                    <CapabilityPluginsPanel />
                  ) : (
                    <PagePanel page={page} />
                  )}
                  {/* Beside the conversation, not instead of it. Only mounted
                      while there is a browser to show, so a session that never
                      opens one pays nothing. */}
                  {browsing && page === 'Voice' ? (
                    <aside className="browser-pane">
                      <BrowserPage onClose={() => setBrowsing(false)} />
                    </aside>
                  ) : null}
                </div>
              </main>
            </>
          )}
        </div>

        {statusbar}

        {settings ? (
          <SettingsShell
            onClose={() => setSettings(null)}
            onHotkeys={() => setHotkeysOpen(true)}
            onNavigate={setSettings}
            page={settings}
            runtime={runtime}
            version={version}
          />
        ) : null}

        {hotkeysOpen ? <HotkeysWindow onClose={() => setHotkeysOpen(false)} /> : null}

        <ConnectingOverlay />
        <BootFailureOverlay />
        {/* Whoever was in the room. At shell level rather than on the Room
            page, because "somebody came in while you were out" is not news you
            should have to navigate to. */}
        <VisitorWatch />
      </div>
    </ShellContextMenu>
  )
}

function StatusHealthItem({
  detail,
  icon: Icon,
  label,
  onOpen,
  state
}: {
  detail?: string
  icon: LucideIcon
  label: string
  onOpen: () => void
  state?: string
}): React.JSX.Element {
  const tone = stateTone(state)
  const readableState = state || 'unknown'
  return (
    <UiTooltip label={detail || interpolate('{label} is {state}', { label, state: t(readableState) })} side="top">
      <button
        aria-label={`${label} ${t(readableState)}`}
        className="status-item status-health"
        onClick={onOpen}
        type="button"
      >
        <Icon aria-hidden="true" />
        <span aria-hidden="true" className={`status-health-dot tone-${tone}`} />
      </button>
    </UiTooltip>
  )
}

/**
 * Live voice-level meter in the status bar — the the predecessor assistant-style context meter
 * adapted to the always-on voice loop: 8 ASCII cells filling with the current
 * assistant audio level so the shell reads "alive" at a glance.
 */
function VoiceLevelMeter({ level }: { level: number }): React.JSX.Element {
  const cells = 8
  const value = Math.min(1, Math.max(0, level))
  const scaled = value * cells
  const full = Math.floor(scaled)
  const partial = scaled - full
  // A shade ramp reads as a continuous meter: ░ light → ▒ → ▓ dark → █ full.
  const shades = ['░', '▒', '▓'] as const
  const partialGlyph = partial > 0 ? shades[Math.min(2, Math.floor(partial * 3))] : ''
  const blocks = '█'.repeat(full) + partialGlyph + '░'.repeat(cells - full - (partialGlyph ? 1 : 0))
  const percentage = Math.round(value * 100)
  return (
    <UiTooltip label={interpolate('Live voice level · {value}%', { value: percentage })} side="top">
      <span
        aria-label={interpolate('Voice level {value}%', { value: percentage })}
        aria-valuemax={100}
        aria-valuemin={0}
        aria-valuenow={percentage}
        className="voice-level-meter"
        role="meter"
        tabIndex={0}
      >
        {blocks}
      </span>
    </UiTooltip>
  )
}

interface RoomSnapshot {
  live: boolean
  stale?: boolean
  state: Record<string, unknown>
  /**
   * Why the light in this state must not be reported as fact. Set by the
   * Gateway when the bulb is unconfigured, unreachable, or has not
   * acknowledged the state - all of which came back as a plain `on: false`
   * that this page rendered as "OFF" while the lamp was on.
   */
  caveat?: string
}

type RoomView = 'room' | 'vision'

const LIGHT_COLORS = [
  '#ff8c2a',
  '#ffd0a0',
  '#fff1dc',
  '#ffffff',
  '#7ca9ff',
  '#ad72ff',
  '#ed78d1',
  '#ff6d55'
]

const ROOM_MODES = [
  { id: 'normal', label: 'Normal', detail: '4000K · 70%' },
  { id: 'reading', label: 'Reading', detail: '3000K · 70%' },
  { id: 'focus', label: 'Focus', detail: '5000K · 100%' },
  { id: 'relax', label: 'Relax', detail: '2700K · 40%' },
  { id: 'night', label: 'Night', detail: 'Warm · 15%' },
  { id: 'sleep', label: 'Sleep', detail: 'Lights off' },
  { id: 'alarm', label: 'Alarm', detail: 'Bright alert' },
  { id: 'off', label: 'Off', detail: 'Lights off' }
] as const

function rgbToHex(value: unknown): string {
  if (!Array.isArray(value) || value.length !== 3) return '#ffffff'
  return `#${value
    .map((channel) =>
      Math.max(0, Math.min(255, Number(channel) || 0))
        .toString(16)
        .padStart(2, '0')
    )
    .join('')}`
}

function hexToRgb(value: string): number[] {
  return [1, 3, 5].map((offset) => Number.parseInt(value.slice(offset, offset + 2), 16))
}

function readRecord(source: Record<string, unknown>, key: string): Record<string, unknown> {
  const value = source[key]
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {}
}

function RoomPanel({
  runtime,
  view
}: {
  runtime: RuntimeStatus
  view: RoomView
}): React.JSX.Element {
  const [snapshot, setSnapshot] = useState<RoomSnapshot | null>(null)
  const [events, setEvents] = useState<RoomEvent[]>([])
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)
  const [lastRoomRefresh, setLastRoomRefresh] = useState<string>('waiting')
  const [busy, setBusy] = useState('')
  const [pressed, setPressed] = useState('')
  // `configured` and the broker come from `room_health`; `room_state` has the
  // failure counters. Reading either from the other is what showed every
  // device as "not set up" and the broker as `?:?`.
  const [health, setHealth] = useState<Record<string, unknown>>({})
  const [enrolling, setEnrolling] = useState(false)
  const [faceName, setFaceName] = useState('')
  const [library, setLibrary] = useState<FaceLibrary | null>(null)
  const [visitorNames, setVisitorNames] = useState<Record<number, string>>({})
  const [visitorOwners, setVisitorOwners] = useState<Record<number, boolean>>({})
  const [reviewPage, setReviewPage] = useState(0)
  const [expandedSighting, setExpandedSighting] = useState<FaceLibrary['pending'][number] | null>(
    null
  )
  const [expandedImageSize, setExpandedImageSize] = useState<{
    width: number
    height: number
  } | null>(null)
  const reviewDialogRef = useRef<HTMLDialogElement>(null)
  const [lightDraft, setLightDraft] = useState({
    brightness: 70,
    colorTemp: 3000,
    color: '#ffffff'
  })

  const loadRoom = useCallback(async (accept: () => boolean = () => true): Promise<void> => {
    const [response, history, live] = await Promise.all([
      window.marvi?.getRoomState(),
      window.marvi?.getRoomEvents(),
      window.marvi?.getRoomHealth()
    ])
    if (!accept()) return
    if (history) setEvents(history)
    setHealth((live ?? {}) as Record<string, unknown>)
    if (!response || response.status !== 'executed' || !response.result) {
      setSnapshot(null)
      setError(response?.error ?? 'Marvi Gateway is unavailable')
      return
    }
    const nextLight = readRecord(response.result.state, 'light')
    setLightDraft({
      brightness: Number(nextLight.brightness ?? 70),
      colorTemp: Number(nextLight.color_temp ?? 3000),
      color: rgbToHex(nextLight.rgb)
    })
    setSnapshot(response.result)
    setError(null)
    setLastRoomRefresh(formatDate(new Date(), { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }))
  }, [])

  useEffect(() => {
    let active = true
    let running = false
    const refresh = async (): Promise<void> => {
      if (!active || running) return
      running = true
      try {
        await loadRoom(() => active)
      } finally {
        running = false
      }
    }
    void refresh()
    const timer = setInterval(() => void refresh(), 4_000)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [loadRoom])

  useEffect(() => {
    const dialog = reviewDialogRef.current
    if (!dialog || !expandedSighting || dialog.open) return
    dialog.showModal()
  }, [expandedSighting])

  useEffect(() => {
    let disposed = false
    const load = async (): Promise<void> => {
      const known = await window.marvi?.getFaceLibrary()
      if (!disposed) setLibrary(known ?? null)
    }
    void load()
    // Slower than the state poll: these are images, and a face crop is written
    // when somebody is recognised rather than continuously.
    const timer = setInterval(() => void load(), 15_000)
    return () => {
      disposed = true
      clearInterval(timer)
    }
  }, [])

  const state = snapshot?.state ?? {}
  const light = readRecord(state, 'light')
  const presence = readRecord(state, 'presence')
  const modes = readRecord(state, 'modes')
  const location = readRecord(state, 'location')
  const vision = readRecord(state, 'vision')
  const mqtt = readRecord(health, 'mqtt')
  // Which Python libraries the sidecar is actually missing. Absent ones are
  // the reason for every failure beneath them, so they are said first.
  const libraries = readRecord(health, 'dependencies')
  const missing = {
    tuya: libraries.tinytuya === false ? 'tinytuya' : '',
    mqtt: libraries.paho_mqtt === false ? 'paho-mqtt' : ''
  }

  const identityResult = (
    answer: { status?: string; error?: string } | undefined,
    success: string,
    failure: string
  ): string =>
    answer?.status === 'executed'
      ? success
      : answer?.status === 'confirmation_required'
        ? 'Waiting for confirmation in the Dynamic Island.'
        : (answer?.error ?? failure)

  const refreshRoom = async (): Promise<void> => {
    if (refreshing) return
    setRefreshing(true)
    try {
      const answer = await window.marvi?.roomCommand('room_refresh', {})
      await loadRoom()
      setPressed(
        answer?.status === 'executed'
          ? 'Room devices refreshed.'
          : (answer?.error ?? 'The room could not refresh its devices.')
      )
    } finally {
      setRefreshing(false)
    }
  }

  // The plugin has had `smart_room_vision_identity` all along and nothing in
  // the app ever called it, so the only way to teach the camera a face was to
  // ask out loud and hope. Enrolment reads several frames, so it takes a few
  // seconds and has to say so.
  const enrol = async (): Promise<void> => {
    const name = faceName.trim()
    if (!name) return
    setEnrolling(true)
    try {
      const answer = await window.marvi?.roomCommand('smart_room_vision_identity', {
        action: 'enroll_owner',
        name,
        seconds: 5
      })
      setPressed(
        identityResult(answer, `Enrolled ${name}.`, 'The camera could not enrol that face.')
      )
      if (answer?.status === 'executed') setFaceName('')
      setLibrary((await window.marvi?.getFaceLibrary()) ?? null)
    } finally {
      setEnrolling(false)
    }
  }

  // Naming a face the camera did not recognise, or saying it is not one worth
  // keeping. The sighting carries its own crop, so this is a decision about a
  // picture rather than about a row number.
  // What the card is actually offering to store: what was typed, or the name
  // it filled in from the nearest match when nothing was.
  const nameFor = (id: number): string =>
    (
      visitorNames[id] ??
      (library?.pending ?? []).find((entry) => entry.id === id)?.nearest?.name ??
      ''
    ).trim()

  const review = async (id: number, action: 'approve' | 'reject'): Promise<void> => {
    setEnrolling(true)
    try {
      const answer = await window.marvi?.roomCommand('smart_room_vision_identity', {
        action,
        sighting_id: id,
        ...(action === 'approve'
          ? {
              name: nameFor(id),
              owner:
                visitorOwners[id] ??
                (library?.pending ?? []).find((entry) => entry.id === id)?.nearest?.name ===
                  library?.owner
            }
          : {})
      })
      setPressed(
        identityResult(
          answer,
          action === 'approve' ? `Saved ${nameFor(id)}.` : 'Sighting rejected.',
          'The room refused that.'
        )
      )
      if (answer?.status === 'executed') {
        setVisitorNames((names) => {
          const next = { ...names }
          delete next[id]
          return next
        })
        setVisitorOwners((owners) => {
          const next = { ...owners }
          delete next[id]
          return next
        })
      }
      setLibrary((await window.marvi?.getFaceLibrary()) ?? null)
    } finally {
      setEnrolling(false)
    }
  }

  // Emptying the queue in one action, because the queue filling with things
  // that are not faces is a bug, and undoing a bug should not be forty clicks.
  const rejectAll = async (): Promise<void> => {
    setEnrolling(true)
    try {
      const answer = await window.marvi?.roomCommand('smart_room_vision_identity', {
        action: 'reject_all'
      })
      setPressed(identityResult(answer, 'Review queue cleared.', 'The room refused that.'))
      setLibrary((await window.marvi?.getFaceLibrary()) ?? null)
    } finally {
      setEnrolling(false)
    }
  }

  const setOwner = async (name: string): Promise<void> => {
    setEnrolling(true)
    try {
      const answer = await window.marvi?.roomCommand('smart_room_vision_identity', {
        action: 'set_owner',
        name
      })
      setPressed(
        identityResult(answer, `${name} is now the owner.`, 'The owner could not be changed.')
      )
      setLibrary((await window.marvi?.getFaceLibrary()) ?? null)
    } finally {
      setEnrolling(false)
    }
  }

  const press = async (tool: string, args: Record<string, unknown>): Promise<void> => {
    setBusy(tool)
    try {
      const answer = await window.marvi?.roomCommand(tool, args)
      // A refusal is the interesting outcome: an unreachable bulb, a device
      // that has given up. Saying "done" over any of those is the same fault
      // as reporting a default as a reading.
      setPressed(
        answer?.status === 'executed'
          ? 'Accepted.'
          : answer?.status === 'confirmation_required'
            ? 'Waiting for your confirmation.'
            : (answer?.error ?? 'The room refused that.')
      )
    } finally {
      setBusy('')
    }
  }

  const camera = vision.camera_open
    ? 'ONLINE'
    : vision.running
      ? 'CONNECTING'
      : vision.enabled
        ? `OFF${vision.error ? ` — ${String(vision.error).toUpperCase()}` : ''}`
        : 'DISABLED'
  const people = Number(vision.person_count ?? 0)
  // "By outfit" is a weaker claim than "by face", so it says which.
  const owner = vision.owner_visible
    ? `OWNER VISIBLE${vision.owner_seen_by ? ` BY ${String(vision.owner_seen_by).toUpperCase()}` : ''}`
    : 'OWNER NOT VISIBLE'
  const gesture = vision.gesture
    ? String(vision.gesture).replaceAll('_', ' ').toUpperCase()
    : 'NONE'

  const roomRows: Array<[string, string]> = [
    ['MODE', String(modes.active_mode ?? 'unknown').toUpperCase()],
    [
      'LIGHT',
      // The Gateway says when this is a default rather than a reading: with no
      // broker and no key the sidecar returns on:false, brightness:0,
      // confirmed:false. Showing that as "OFF" is how the page came to
      // disagree with the lamp in the room.
      snapshot?.caveat
        ? 'UNKNOWN — NOT CONFIRMED'
        : light.on
          ? `ON ${String(light.brightness ?? '?')}% ${String(light.scene ?? 'custom').toUpperCase()}`
          : 'OFF'
    ],
    ['PRESENCE', presence.detected ? 'IN ROOM' : 'AWAY'],
    ['PHONE', location.home ? 'HOME' : String(location.zone ?? 'unknown').toUpperCase()]
  ]

  const visionRows: Array<[string, string]> = [
    ['VISION', camera],
    ['SEEN', `${people} ${people === 1 ? 'PERSON' : 'PEOPLE'} / ${owner}`],
    [
      'ACTIVITY',
      `${String(vision.activity ?? 'unknown').toUpperCase()} / ${String(vision.sleep_state ?? 'unknown').toUpperCase()}`
    ],
    ['GESTURE', gesture],
    ['WHERE', vision.place ? String(vision.place).toUpperCase() : 'NOT IN A ZONE'],
    [
      'LIGHT LEVEL',
      // What decides whether she may light the room to see.
      `${Math.round(Number(vision.brightness ?? 0))} / ${vision.dark ? 'TOO DARK TO SEE' : 'CAN SEE'}`
    ],
    ['VISITORS', `${Number(vision.pending_visitors ?? 0)} PENDING`]
  ]
  // The sidecar reports what it loaded; this is only for one too old to say.
  const faceModel = String(vision.face_model ?? 'ArcFace R50 · SCRFD-10G')
  const faceProvider = String(vision.face_provider ?? 'CPUExecutionProvider')
  const faceModelLoaded = vision.face_model_loaded === true

  const visionEvents = events.filter((event) =>
    /vision|camera|face|gesture|presence|sleep|person/i.test(`${event.type} ${event.summary}`)
  )
  const pendingFaces = library?.pending ?? []
  const reviewPageSize = 6
  const reviewPageCount = Math.max(1, Math.ceil(pendingFaces.length / reviewPageSize))
  const safeReviewPage = Math.min(reviewPage, reviewPageCount - 1)
  const visiblePendingFaces = pendingFaces.slice(
    safeReviewPage * reviewPageSize,
    (safeReviewPage + 1) * reviewPageSize
  )
  const lightKnown = Boolean(snapshot && !snapshot.caveat)
  const roomControlsDisabled = busy !== '' || !snapshot?.live

  const pageComponent = view === 'vision' ? runtime.components.vision : runtime.components.room
  const pageState = pageComponent?.state ?? 'offline'
  const pageDetail =
    gatewayCopy(pageComponent?.detail) ||
    (view === 'vision' ? 'Room camera processing unavailable' : 'Smart Room unavailable')

  return (
    <ControlPage
      className={`room-page is-${view}`}
      description={
        view === 'vision'
          ? 'Local camera perception, identity review, and gesture observations.'
          : 'Live room state, direct controls, device health, and notable events.'
      }
      title={view === 'vision' ? 'Vision' : 'Room'}
    >
      <div className="room-runtime-head">
        <div className="room-runtime-copy">
          {view === 'vision' ? <Camera aria-hidden="true" /> : <House aria-hidden="true" />}
          <div>
            <strong>{view === 'vision' ? 'Room perception' : 'Smart Room'}</strong>
            <span>{snapshot?.stale ? 'Last known state · live feed unavailable' : pageDetail}</span>
          </div>
        </div>
        <div className="room-runtime-actions">
          {view === 'room' ? (
            <>
              <span className="room-auto-refresh">
                <Tr text={'Auto · 4s ·'} after />
                {lastRoomRefresh}
              </span>
              <ControlButton disabled={refreshing} onClick={() => void refreshRoom()}>
                <RefreshCw aria-hidden="true" className={refreshing ? 'is-spinning' : ''} />
                {refreshing ? 'Refreshing' : 'Refresh'}
              </ControlButton>
            </>
          ) : null}
          <ControlPill tone={stateTone(pageState)}>{pageState}</ControlPill>
        </div>
      </div>

      {view === 'room' ? (
        <>
          <div className="room-workspace-grid">
            <ControlSection icon={Gauge} title={t('Live room')}>
              {error ? (
                <ControlEmpty
                  description={error}
                  icon={ShieldAlert}
                  title={t('Room state unavailable')}
                />
              ) : (
                roomRows.map(([label, value]) => (
                  <ControlRow
                    action={<span className="control-value">{value}</span>}
                    key={label}
                    title={label.toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase())}
                  />
                ))
              )}
            </ControlSection>

            <section className="room-light-console" aria-labelledby="room-light-title">
              <header className="room-light-head">
                <div>
                  <Lightbulb aria-hidden="true" />
                  <div>
                    <h3 id="room-light-title">
                      <Tr text={'Light control'} />
                    </h3>
                    <p>
                      <Tr text={'Live control of the bulb, through the same tool Marvi uses.'} />
                    </p>
                  </div>
                </div>
                <ControlPill tone={lightKnown && light.on ? 'ready' : 'neutral'}>
                  {lightKnown ? (light.on ? 'powered on' : 'powered off') : 'unavailable'}
                </ControlPill>
              </header>

              {snapshot?.caveat ? (
                <div className="room-light-warning">
                  <ShieldAlert aria-hidden="true" />
                  <span>{snapshot.caveat}</span>
                </div>
              ) : null}

              <div className="room-light-layout">
                <div className="room-light-power">
                  <div
                    className={lightKnown && light.on ? 'room-light-orb is-on' : 'room-light-orb'}
                    style={{ backgroundColor: lightDraft.color }}
                  >
                    <Power aria-hidden="true" />
                  </div>
                  <strong>{lightKnown ? `${lightDraft.brightness}%` : '—'}</strong>
                  <span>
                    {lightKnown
                      ? `${lightDraft.colorTemp}K · ${String(light.scene ?? 'custom')}`
                      : 'No current reading'}
                  </span>
                  <div className="room-power-actions">
                    <ControlButton
                      aria-pressed={lightKnown && light.on === true}
                      className={lightKnown && light.on ? 'is-selected' : ''}
                      disabled={roomControlsDisabled}
                      onClick={() => void press('room_set_light', { on: true })}
                    >
                      <Tr text={'On'} />
                    </ControlButton>
                    <ControlButton
                      aria-pressed={lightKnown && light.on === false}
                      className={lightKnown && !light.on ? 'is-selected' : ''}
                      disabled={roomControlsDisabled}
                      onClick={() => void press('room_set_light', { on: false })}
                    >
                      <Tr text={'Off'} />
                    </ControlButton>
                  </div>
                </div>

                <div className="room-light-settings">
                  <label className="room-light-slider">
                    <span>
                      <b>
                        <Tr text={'Brightness'} />
                      </b>
                      <output>{lightDraft.brightness}%</output>
                    </span>
                    <input
                      aria-label={t('Light brightness')}
                      disabled={roomControlsDisabled}
                      max={100}
                      min={1}
                      onChange={(event) =>
                        setLightDraft((current) => ({
                          ...current,
                          brightness: Number(event.target.value)
                        }))
                      }
                      onKeyUp={(event) =>
                        void press('room_set_light', {
                          on: true,
                          brightness: Number(event.currentTarget.value)
                        })
                      }
                      onPointerUp={(event) =>
                        void press('room_set_light', {
                          on: true,
                          brightness: Number(event.currentTarget.value)
                        })
                      }
                      type="range"
                      value={lightDraft.brightness}
                    />
                  </label>
                  <label className="room-light-slider is-temperature">
                    <span>
                      <b>
                        <Tr text={'White temperature'} />
                      </b>
                      <output>
                        {lightDraft.colorTemp}
                        <Tr text={'K'} />
                      </output>
                    </span>
                    <input
                      aria-label={t('Light white temperature')}
                      disabled={roomControlsDisabled}
                      max={6500}
                      min={2700}
                      onChange={(event) =>
                        setLightDraft((current) => ({
                          ...current,
                          colorTemp: Number(event.target.value)
                        }))
                      }
                      onKeyUp={(event) =>
                        void press('room_set_light', {
                          on: true,
                          color_temp: Number(event.currentTarget.value)
                        })
                      }
                      onPointerUp={(event) =>
                        void press('room_set_light', {
                          on: true,
                          color_temp: Number(event.currentTarget.value)
                        })
                      }
                      step={100}
                      type="range"
                      value={lightDraft.colorTemp}
                    />
                  </label>
                  <div className="room-light-color-row">
                    <span>
                      <Palette aria-hidden="true" /> <Tr text={'Color'} before after />
                    </span>
                    <div className="room-light-swatches">
                      <input
                        aria-label={t('Custom light color')}
                        disabled={roomControlsDisabled}
                        onChange={(event) => {
                          const color = event.target.value
                          setLightDraft((current) => ({ ...current, color }))
                          void press('room_set_light', { on: true, rgb: hexToRgb(color) })
                        }}
                        type="color"
                        value={lightDraft.color}
                      />
                      {LIGHT_COLORS.map((color) => (
                        <button
                          aria-label={`Set light color ${color}`}
                          aria-pressed={lightDraft.color.toLowerCase() === color}
                          className="room-light-swatch"
                          disabled={roomControlsDisabled}
                          key={color}
                          onClick={() => {
                            setLightDraft((current) => ({ ...current, color }))
                            void press('room_set_light', { on: true, rgb: hexToRgb(color) })
                          }}
                          style={{ backgroundColor: color }}
                          type="button"
                        />
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <div className="room-mode-grid" aria-label={t('Room modes')}>
                {ROOM_MODES.map((mode) => (
                  <button
                    aria-pressed={modes.active_mode === mode.id}
                    className={modes.active_mode === mode.id ? 'room-mode active' : 'room-mode'}
                    disabled={roomControlsDisabled}
                    key={mode.id}
                    onClick={() => void press('room_set_mode', { mode: mode.id })}
                    type="button"
                  >
                    <strong>{mode.label}</strong>
                    <span>{mode.detail}</span>
                  </button>
                ))}
              </div>
              {pressed ? <p className="room-command-result">{pressed}</p> : null}
            </section>
          </div>

          <ControlSection icon={Wifi} title={t('Devices and presence')}>
            {[
              ['Light (Tuya bulb)', 'tuya_bulb'],
              ['Socket (Tuya HE20)', 'tuya_he20'],
              ['Presence sensor (ESP32)', 'esp32']
            ].map(([label, key]) => {
              const device = readRecord(readRecord(health, 'devices'), key)
              const counters = readRecord(readRecord(state, 'devices'), key)
              const driver = key === 'esp32' ? '' : missing.tuya
              return (
                <ControlRow
                  action={
                    <ControlPill tone={deviceTone(driver, device)}>
                      {deviceStanding(driver, device)}
                    </ControlPill>
                  }
                  description={deviceStory(driver, device, counters)}
                  key={key}
                  title={label}
                />
              )
            })}
            <ControlRow
              action={
                <ControlPill tone={mqtt.connected ? 'ready' : missing.mqtt ? 'neutral' : 'danger'}>
                  {mqtt.connected ? 'connected' : 'disconnected'}
                </ControlPill>
              }
              description={
                missing.mqtt
                  ? `${missing.mqtt} is not installed, so MQTT is disabled.`
                  : mqtt.broker
                    ? `${String(mqtt.broker)}:${String(mqtt.port ?? 1883)}${
                        mqtt.connected ? '' : ' · no response'
                      }`
                    : 'No broker configured. Presence and phone location both depend on MQTT.'
              }
              title={t('MQTT broker')}
            />
            <ControlRow
              action={
                <ControlPill tone={location.home ? 'ready' : 'neutral'}>
                  {location.home ? 'home' : String(location.zone ?? 'unknown')}
                </ControlPill>
              }
              description={
                location.source && location.source !== 'unknown'
                  ? `Reported by ${String(location.source)}`
                  : 'Nothing has reported a phone location yet.'
              }
              title={t('Phone (OwnTracks)')}
            />
          </ControlSection>

          <ControlSection icon={History} title={t('Recent room events')}>
            {events.length === 0 ? (
              <ControlEmpty
                description={t('Notable presence, device, and room changes will appear here.')}
                icon={Clock3}
                title={t('No room events yet')}
              />
            ) : (
              events.map((event) => (
                <ControlRow
                  action={<span className="control-time">{event.at.slice(11, 19)}</span>}
                  description={event.summary}
                  key={event.id}
                  title={event.type.replaceAll('_', ' ')}
                />
              ))
            )}
          </ControlSection>
        </>
      ) : (
        <>
          <div className="vision-workspace-grid">
            <section
              className="vision-signal-board"
              aria-label={t('Local camera processing status')}
            >
              <header>
                <div>
                  <Camera aria-hidden="true" />
                  <span>
                    <Tr text={'Camera perception'} />
                  </span>
                </div>
                <ControlPill tone={camera === 'ONLINE' ? 'ready' : 'warning'}>
                  {camera.toLowerCase()}
                </ControlPill>
              </header>
              <div className="vision-signal-primary">
                <strong>{people}</strong>
                <div>
                  <span>{people === 1 ? 'person detected' : 'people detected'}</span>
                  <b>{vision.owner_visible ? 'Owner recognised' : 'Owner not recognised'}</b>
                </div>
              </div>
              <dl className="vision-signal-facts">
                <div>
                  <dt>
                    <Tr text={'Identity'} />
                  </dt>
                  <dd>
                    {Array.isArray(vision.identities) && vision.identities.length > 0
                      ? vision.identities.join(', ')
                      : 'No recognised identity'}
                  </dd>
                </div>
                <div>
                  <dt>
                    <Tr text={'Last analysis'} />
                  </dt>
                  <dd>
                    {vision.last_inference_at
                      ? String(vision.last_inference_at).slice(11, 19)
                      : 'Waiting'}
                  </dd>
                </div>
                <div>
                  <dt>
                    <Tr text={'Motion'} />
                  </dt>
                  <dd>{String(vision.activity ?? 'unknown')}</dd>
                </div>
              </dl>
            </section>

            <ControlSection icon={Eye} title={t('Live perception')}>
              {error ? (
                <ControlEmpty
                  description={error}
                  icon={ShieldAlert}
                  title={t('Vision state unavailable')}
                />
              ) : (
                visionRows.map(([label, value]) => (
                  <ControlRow
                    action={<span className="control-value">{value}</span>}
                    key={label}
                    title={label.toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase())}
                  />
                ))
              )}
            </ControlSection>
          </div>

          <ControlSection
            description={
              library?.owner
                ? `Owner: ${library.owner}`
                : 'No owner enrolled — the camera cannot distinguish you from visitors yet.'
            }
            icon={Users}
            title={t('Face identity')}
          >
            <ControlRow
              action={
                <ControlPill tone={faceModelLoaded ? 'ready' : 'danger'}>
                  {faceModelLoaded ? 'loaded' : 'not loaded'}
                </ControlPill>
              }
              description={`${faceModel} · ${faceProvider}${
                !faceModelLoaded && vision.error ? ` · ${String(vision.error)}` : ''
              }`}
              icon={Brain}
              title={t('Face recognition model')}
            />
            <div className="face-identity-workspace">
              <div className="face-enrollment-card">
                <div className="face-enrollment-copy">
                  <span className="face-kicker">
                    <Tr text={'Enroll owner'} />
                  </span>
                  <strong>
                    <Tr text={'Stand alone in front of the room camera'} />
                  </strong>
                  <p>
                    <Tr
                      text={
                        'Marvi accepts only clear, centered face samples. Images and embeddings remain in the Smart Room sidecar.'
                      }
                    />
                  </p>
                  <div className="face-enrollment-readiness">
                    <span className={camera === 'ONLINE' ? 'is-ready' : ''}>
                      <i /> <Tr text={'Camera'} before after />
                      {camera.toLowerCase()}
                    </span>
                    <span className={people === 1 ? 'is-ready' : ''}>
                      <i /> {people === 1 ? 'One face ready' : `${people} faces detected`}
                    </span>
                  </div>
                  <div className="vision-enrol-actions">
                    <input
                      className="control-input"
                      disabled={enrolling}
                      onChange={(event) => setFaceName(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') void enrol()
                      }}
                      placeholder={t('Person name')}
                      value={faceName}
                    />
                    <ControlButton
                      className="is-primary"
                      disabled={
                        enrolling || !faceName.trim() || camera !== 'ONLINE' || people !== 1
                      }
                      onClick={() => void enrol()}
                    >
                      {enrolling ? 'Sampling…' : 'Enroll current face'}
                    </ControlButton>
                  </div>
                  {vision.error ? (
                    <span className="face-error">
                      <Tr text={'Camera unavailable:'} after />
                      {String(vision.error)}
                    </span>
                  ) : null}
                </div>
              </div>

              <div className="face-known-panel">
                <header>
                  <span className="face-kicker">
                    <Tr text={'Known people'} />
                  </span>
                  <strong>
                    {library?.people.length ?? 0} <Tr text={'enrolled'} before />
                  </strong>
                </header>
                <div>
                  {(library?.people ?? []).length === 0 ? (
                    <p>
                      <Tr text={'No reviewed identities yet.'} />
                    </p>
                  ) : (
                    (library?.people ?? []).map((person) => (
                      <div className="face-known-row" key={person.name}>
                        <span className="face-avatar">{person.name.slice(0, 1).toUpperCase()}</span>
                        <div>
                          <strong>{person.name}</strong>
                          <span>{person.owner ? 'Owner' : 'Known person'}</span>
                          <span className="face-known-facts">{facesFacts(person)}</span>
                        </div>
                        <div className="face-known-actions">
                          <output>
                            {person.samples} <Tr text={'samples'} before />
                          </output>
                          {person.owner ? (
                            <ControlPill tone="ready">
                              <Tr text={'owner'} />
                            </ControlPill>
                          ) : (
                            <ControlButton
                              disabled={enrolling}
                              onClick={() => void setOwner(person.name)}
                            >
                              <Tr text={'Make owner'} />
                            </ControlButton>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>

            {(library?.pending ?? []).length > 0 ? (
              <div className="face-review-head">
                <div>
                  <span className="face-kicker">
                    <Tr text={'Review queue'} />
                  </span>
                  <strong>
                    {library?.pending.length ?? 0} <Tr text={'awaiting review'} before />
                  </strong>
                </div>
                <p>
                  <Tr
                    text={
                      'Name a sighting to teach Marvi, or reject it without storing an identity.'
                    }
                  />
                </p>
                <div className="face-review-toolbar">
                  <span>
                    {safeReviewPage + 1} / {reviewPageCount}
                  </span>
                  <ControlButton
                    disabled={enrolling || safeReviewPage === 0}
                    onClick={() => setReviewPage((page) => Math.max(0, page - 1))}
                  >
                    <Tr text={'Previous'} />
                  </ControlButton>
                  <ControlButton
                    disabled={enrolling || safeReviewPage >= reviewPageCount - 1}
                    onClick={() => setReviewPage((page) => Math.min(reviewPageCount - 1, page + 1))}
                  >
                    <Tr text={'Next'} />
                  </ControlButton>
                  <ControlButton destructive disabled={enrolling} onClick={() => void rejectAll()}>
                    <Tr text={'Reject all'} />
                  </ControlButton>
                </div>
              </div>
            ) : null}
            <div className="face-review-list">
              {visiblePendingFaces.map((sighting, index) => (
                <article className="face-review-item" key={sighting.id}>
                  <button
                    aria-label={`Open full preview for sighting ${sighting.id}`}
                    className="face-review-preview"
                    disabled={!sighting.image}
                    onClick={() => {
                      setExpandedImageSize(null)
                      setExpandedSighting(sighting)
                    }}
                    type="button"
                  >
                    {sighting.image ? (
                      <img alt={t('An unrecognised face awaiting review')} src={sighting.image} />
                    ) : (
                      <Users aria-hidden="true" />
                    )}
                    <span>{safeReviewPage * reviewPageSize + index + 1}</span>
                  </button>
                  <div className="face-review-body">
                    <div className="face-review-summary">
                      <div>
                        <strong>
                          {sighting.nearest?.name
                            ? `Looks like ${sighting.nearest.name}`
                            : 'Unknown face'}
                        </strong>
                        <span>
                          {sighting.at
                            ? String(sighting.at).slice(11, 19)
                            : `Sighting #${sighting.id}`}
                        </span>
                      </div>
                      <ControlPill tone={sighting.nearest?.name ? 'warning' : 'neutral'}>
                        {sighting.nearest?.name && typeof sighting.nearest.score === 'number'
                          ? `${Math.round(sighting.nearest.score * 100)}% match`
                          : 'new face'}
                      </ControlPill>
                    </div>
                    <div className="face-review-decision">
                      <input
                        aria-label={`Name sighting ${sighting.id}`}
                        className="control-input"
                        disabled={enrolling}
                        onChange={(event) =>
                          setVisitorNames((names) => ({
                            ...names,
                            [sighting.id]: event.target.value
                          }))
                        }
                        placeholder={t('Person name')}
                        value={visitorNames[sighting.id] ?? sighting.nearest?.name ?? ''}
                      />
                      <label className="face-review-owner">
                        <input
                          checked={
                            visitorOwners[sighting.id] ?? sighting.nearest?.name === library?.owner
                          }
                          disabled={enrolling}
                          onChange={(event) =>
                            setVisitorOwners((owners) => ({
                              ...owners,
                              [sighting.id]: event.target.checked
                            }))
                          }
                          type="checkbox"
                        />
                        <Tr text={'Set as owner'} after />
                      </label>
                    </div>
                    <div className="face-review-actions">
                      <ControlButton
                        className="is-primary"
                        disabled={
                          enrolling ||
                          !(visitorNames[sighting.id] ?? sighting.nearest?.name ?? '').trim()
                        }
                        onClick={() => void review(sighting.id, 'approve')}
                      >
                        <Tr text={'Save identity'} />
                      </ControlButton>
                      <ControlButton
                        destructive
                        disabled={enrolling}
                        onClick={() => void review(sighting.id, 'reject')}
                      >
                        <Tr text={'Reject'} />
                      </ControlButton>
                    </div>
                  </div>
                </article>
              ))}
            </div>

            {expandedSighting ? (
              <dialog
                aria-label={`Full face preview for sighting ${expandedSighting.id}`}
                className="face-review-lightbox"
                onCancel={() => setExpandedSighting(null)}
                onClick={(event) => {
                  if (event.target === event.currentTarget) setExpandedSighting(null)
                }}
                onClose={() => setExpandedSighting(null)}
                ref={reviewDialogRef}
              >
                <div className="face-review-lightbox-frame">
                  <header>
                    <div>
                      <span>
                        <Tr text={'Face review'} />
                      </span>
                      <strong>
                        {expandedSighting.nearest?.name
                          ? `Looks like ${expandedSighting.nearest.name}`
                          : `Sighting #${expandedSighting.id}`}
                      </strong>
                    </div>
                    <button
                      aria-label={t('Close full face preview')}
                      className="face-review-lightbox-close"
                      onClick={() => setExpandedSighting(null)}
                      type="button"
                    >
                      <X aria-hidden="true" />
                    </button>
                  </header>
                  <div className="face-review-lightbox-image">
                    <img
                      alt={`Full preview of unrecognised face ${expandedSighting.id}`}
                      onLoad={(event) =>
                        setExpandedImageSize({
                          width: event.currentTarget.naturalWidth,
                          height: event.currentTarget.naturalHeight
                        })
                      }
                      src={expandedSighting.image}
                    />
                  </div>
                  <footer>
                    <span>
                      {expandedSighting.at
                        ? String(expandedSighting.at).replace('T', ' ').slice(0, 19)
                        : `Sighting #${expandedSighting.id}`}
                    </span>
                    <span>
                      {expandedImageSize
                        ? `${expandedImageSize.width} × ${expandedImageSize.height} source`
                        : 'Reading source size…'}
                    </span>
                    <span>
                      <Tr text={'Esc or click outside to close'} />
                    </span>
                  </footer>
                </div>
              </dialog>
            ) : null}

            {pressed ? (
              <ControlRow description={pressed} icon={Clock3} title={t('Last camera action')} />
            ) : null}
            {library && !library.ok ? (
              <ControlEmpty
                description={library.detail ?? 'The room is not answering.'}
                icon={ShieldAlert}
                title={t('Cannot read the face library')}
              />
            ) : null}
          </ControlSection>

          <ControlSection icon={History} title={t('Recent observations')}>
            {visionEvents.length === 0 ? (
              <ControlEmpty
                description={t(
                  'Camera, presence, face, sleep, and gesture changes will appear here.'
                )}
                icon={Clock3}
                title={t('No vision observations yet')}
              />
            ) : (
              visionEvents.map((event) => (
                <ControlRow
                  action={<span className="control-time">{event.at.slice(11, 19)}</span>}
                  description={event.summary}
                  key={event.id}
                  title={event.type.replaceAll('_', ' ')}
                />
              ))
            )}
          </ControlSection>
        </>
      )}
    </ControlPage>
  )
}

function MemorySettingsSection({
  which = 'recall'
}: {
  which?: 'storage' | 'recall'
}): React.JSX.Element {
  const [policy, setPolicy] = useState<MemoryPolicy | null>(null)
  const [url, setUrl] = useState('')
  const [key, setKey] = useState('')
  const [model, setModel] = useState('')
  const [providerUrl, setProviderUrl] = useState('')
  const [providerKey, setProviderKey] = useState('')
  const [userId, setUserId] = useState('marvi-user')
  const [workspace, setWorkspace] = useState('marvi-os')

  useEffect(() => {
    let gone = false
    void (async () => {
      const next = await window.marvi?.getMemorySettings()
      if (gone || !next) return
      setPolicy(next)
      setUrl(next.url)
      setModel(next.model)
      setProviderUrl(next.providerUrl)
      setUserId(next.userId)
      setWorkspace(next.workspace)
    })()
    return () => {
      gone = true
    }
  }, [])

  const apply = (update: MemorySettingsUpdate): void => {
    void (async () => {
      const next = await window.marvi?.setMemorySettings(update)
      if (next) {
        setPolicy(next)
        setModel(next.model)
        setProviderUrl(next.providerUrl)
        setUserId(next.userId)
        setWorkspace(next.workspace)
      }
    })()
  }

  const source = policy?.source ?? 'off'
  const provider = policy?.provider ?? 'local'

  // Two sections, not one. Where memory lives and how it is searched are
  // different decisions -- the first is chosen once, the second when recall is
  // not finding things -- and one panel holding a provider picker, two
  // connection forms, an embedding source and a model form was a wall nobody
  // could find anything in.
  const whereItLives = (
    <ControlSection
      description={t('Which store holds what Marvi remembers. Only one is ever active.')}
      icon={Database}
      title={t('Where memory lives')}
    >
      <ControlRow
        action={
          <Picker
            options={[
              { value: 'local', label: 'Marvi local', detail: 'SQLite, on this machine' },
              { value: 'mem0', label: 'Mem0', detail: 'Pinned OSS or managed' },
              { value: 'honcho', label: 'Honcho', detail: 'Derived, traceable memory' }
            ]}
            value={provider}
            onChange={(next) => apply({ provider: next })}
            placeholder={t('Marvi local')}
          />
        }
        description={t(
          'Only one provider is active. Switching changes where new turns and recall go; it does not merge stores.'
        )}
        title={t('Memory provider')}
      />
      {provider !== 'local' ? (
        <ControlRow
          description={
            provider === 'honcho'
              ? 'Leave the endpoint blank for managed Honcho, or enter the base URL of a self-hosted server.'
              : 'Enter “local” for pinned four-operation OSS, use a self-hosted base URL, or leave blank for ADD-only Mem0 Platform.'
          }
          title={`${provider === 'honcho' ? 'Honcho' : 'Mem0'} connection`}
        >
          <form
            className="workspace-add"
            onSubmit={(event) => {
              event.preventDefault()
              apply({
                provider,
                provider_url: providerUrl,
                ...(providerKey ? { provider_key: providerKey } : {}),
                user_id: userId,
                ...(provider === 'honcho' ? { workspace } : {})
              })
              setProviderKey('')
            }}
          >
            <input
              aria-label={t('Memory provider endpoint')}
              onChange={(event) => setProviderUrl(event.target.value)}
              placeholder={
                provider === 'honcho' ? 'https://api.honcho.dev' : 'managed, local, or URL'
              }
              value={providerUrl}
            />
            <input
              aria-label={t('Memory provider API key')}
              onChange={(event) => setProviderKey(event.target.value)}
              placeholder={policy?.providerKeySet ? 'key saved' : 'API key'}
              type="password"
              value={providerKey}
            />
            <input
              aria-label={t('Memory user ID')}
              onChange={(event) => setUserId(event.target.value)}
              placeholder={t('marvi-user')}
              value={userId}
            />
            {provider === 'honcho' ? (
              <input
                aria-label={t('Honcho workspace')}
                onChange={(event) => setWorkspace(event.target.value)}
                placeholder={t('marvi-os')}
                value={workspace}
              />
            ) : null}
            <button className="ghost-button" type="submit">
              <Tr text={'Save'} />
            </button>
          </form>
        </ControlRow>
      ) : null}
    </ControlSection>
  )

  const howRecallWorks = (
    <ControlSection
      description={t('What gets kept from a conversation, and how it is found again.')}
      icon={Brain}
      title={t('How recall works')}
    >
      <ControlRow
        description={
          provider !== 'local'
            ? `${provider === 'honcho' ? 'Honcho' : 'Mem0'} extracts memories from completed turns.`
            : policy?.roleConfigured
              ? 'A model reads each finished exchange and decides what to keep. Chosen in Settings › Models.'
              : 'No model is set for this, so the main one does it. Choose a cheaper one in Settings › Models › Memory.'
        }
        title={t('Deciding what to remember')}
      />
      {/* Measured against the real store: the answer was inside the top five
          for every question it could answer, but ranked first for only half of
          them, and a search cannot say "I do not know" — it returns its five
          nearest rows whatever it was asked. That is where the confident wrong
          answers came from. */}
      <ControlRow
        action={
          <Picker
            options={[
              {
                value: 'on',
                label: 'Answer',
                detail: 'A model reads them and answers, or says it does not know'
              },
              {
                value: 'off',
                label: 'Hand them over',
                detail: 'The nearest few memories, as they are'
              }
            ]}
            value={policy?.reader === false ? 'off' : 'on'}
            onChange={(next) => apply({ reader: next === 'on' })}
            placeholder={t('Answer')}
          />
        }
        description={
          policy?.reader === false
            ? 'The nearest memories go straight to Marvi, who has to work out which of them bears on the question while also holding a conversation.'
            : 'Asked while you are still speaking, so it costs the turn nothing. It is the only part of memory that can answer “I do not know” instead of using the closest thing it found.'
        }
        title={t('Reading the memories')}
      />
      {provider === 'local' ? (
        <ControlRow
          action={
            <Picker
              options={[
                { value: 'off', label: 'Words only', detail: 'Keyword search. No model, no cost' },
                {
                  value: 'local',
                  label: 'On this machine',
                  detail: '10ms a search, 23M parameters, nothing leaves'
                },
                {
                  value: 'provider',
                  label: 'An API',
                  detail: 'Anything OpenAI-compatible, including a local server'
                }
              ]}
              value={source}
              onChange={(next) => apply({ source: next })}
              placeholder={t('Words only')}
            />
          }
          description={
            source === 'off'
              ? 'Today “who am I” does not match “the user’s name is …”, because they share no words. An embedding fixes that.'
              : source === 'local'
                ? 'Runs on the processor, beside speech recognition. The graphics card stays free for the voice.'
                : 'Your memories are sent to whichever endpoint you name, on every recall.'
          }
          title={t('Searching by meaning')}
        />
      ) : null}
      {provider === 'local' && source !== 'off' ? (
        <ControlRow
          description={
            source === 'local'
              ? `Downloaded on first use. Default: ${policy?.defaultLocalModel ?? ''}`
              : 'The endpoint and model. Any server that answers POST /v1/embeddings.'
          }
          title={t('Model')}
        >
          <form
            className="workspace-add"
            onSubmit={(event) => {
              event.preventDefault()
              apply({
                model,
                ...(source === 'provider' ? { url, ...(key ? { key } : {}) } : {})
              })
              setKey('')
            }}
          >
            <input
              aria-label={t('Embedding model')}
              onChange={(event) => setModel(event.target.value)}
              placeholder={policy?.defaultLocalModel ?? 'model'}
              value={model}
            />
            {source === 'provider' ? (
              <>
                <input
                  aria-label={t('Endpoint')}
                  onChange={(event) => setUrl(event.target.value)}
                  placeholder={t('http://127.0.0.1:11434/v1')}
                  value={url}
                />
                <input
                  aria-label={t('API key')}
                  onChange={(event) => setKey(event.target.value)}
                  placeholder={policy?.keySet ? 'key saved' : 'key, if needed'}
                  type="password"
                  value={key}
                />
              </>
            ) : null}
            <button className="ghost-button" type="submit">
              <Tr text={'Save'} />
            </button>
          </form>
        </ControlRow>
      ) : null}
    </ControlSection>
  )

  return which === 'storage' ? whereItLives : howRecallWorks
}

function MemoryPanel(): React.JSX.Element {
  const [page, setPage] = useState<MemoryPage>({ total: 0, entries: [], summary: {} })
  const [mode, setMode] = useState<MemoryGraphMode>('tree')
  const [graph, setGraph] = useState<MemoryGraphPage>({ mode: 'tree', nodes: [], edges: [] })
  const [graphLoading, setGraphLoading] = useState(true)
  const [confirmClear, setConfirmClear] = useState(false)
  const [reload, setReload] = useState(0)
  /** The node whose panel is open. Null is the resting state. */
  const [picked, setPicked] = useState<MemoryGraphNode | null>(null)

  useEffect(() => {
    let disposed = false
    const load = async (): Promise<void> => {
      const [next, nextGraph] = await Promise.all([
        window.marvi?.getMemory(),
        window.marvi?.getMemoryGraph(mode)
      ])
      if (disposed) return
      if (next) setPage(next)
      if (nextGraph) setGraph(nextGraph)
      setGraphLoading(false)
    }
    void load()
    const timer = setInterval(() => {
      if (!document.hidden) void load()
    }, 30_000)
    return () => {
      disposed = true
      clearInterval(timer)
    }
  }, [mode, reload])

  const clearAll = async (): Promise<void> => {
    await window.marvi?.clearMemory()
    setConfirmClear(false)
    setGraphLoading(true)
    setReload((n) => n + 1)
  }

  return (
    <ControlPage
      description={t(
        'Marvi Cortex turns observations into durable context, then keeps every source and relationship inspectable.'
      )}
      title={t('Marvi Cortex Memory')}
    >
      <div className="arc-memory-workspace">
        <div className="arc-memory-toolbar">
          <div className="arc-memory-toolbar-copy">
            <strong>
              <Tr text={'MEMORY GRAPH'} />
            </strong>
            <small>
              <Tr
                text={'Local-only graph projection · provenance remains attached to every node'}
              />
            </small>
          </div>
          <div className="arc-memory-modes" aria-label={t('Memory graph mode')}>
            <button
              aria-pressed={mode === 'tree'}
              onClick={() => {
                setGraphLoading(true)
                setMode('tree')
              }}
              type="button"
            >
              <Tr text={'TREE'} />
            </button>
            <button
              aria-pressed={mode === 'contacts'}
              onClick={() => {
                setGraphLoading(true)
                setMode('contacts')
              }}
              type="button"
            >
              <Tr text={'CONNECTIONS'} />
            </button>
          </div>
        </div>
        <ArcMemoryGraph graph={graph} loading={graphLoading} onSelect={setPicked} />
        {picked ? (
          <GraphNodePanel
            entries={page.entries}
            key={picked.id}
            node={picked}
            onChanged={() => setReload((n) => n + 1)}
            onClose={() => setPicked(null)}
          />
        ) : null}
      </div>

      <ControlSection
        action={
          confirmClear ? (
            <div className="control-actions">
              <ControlButton destructive onClick={() => void clearAll()}>
                <Trash2 aria-hidden="true" /> <Tr text={'Delete everything'} before after />
              </ControlButton>
              <ControlButton onClick={() => setConfirmClear(false)}>
                <Tr text={'Cancel'} />
              </ControlButton>
            </div>
          ) : (
            <ControlButton destructive onClick={() => setConfirmClear(true)}>
              <Trash2 aria-hidden="true" /> <Tr text={'Forget everything'} before after />
            </ControlButton>
          )
        }
        icon={Database}
        title={t('Local store')}
      >
        {/* Three counters said how much was in there and nothing about what.
            See `MemoryHealth`: the same store read by source is where 55
            conversation transcripts masquerading as facts became visible. */}
        <MemoryHealth page={page} />
      </ControlSection>

      <MemoryList entries={page.entries} />
    </ControlPage>
  )
}

/**
 * Everything about memory that is a setting rather than a picture.
 *
 * Split off the graph page because the two answer different questions. The
 * graph is something you look at; this is something you change, and having
 * both on one page meant scrolling past a canvas to reach a dropdown.
 *
 * Tabs rather than sections stacked down the page: there are three unrelated
 * subjects here and only one of them is ever the reason somebody came.
 */
const MEMORY_TABS = ['Storage', 'Recall', 'Remembered', 'Import'] as const

function MemorySettingsPanel(): React.JSX.Element {
  const [tab, setTab] = useState<(typeof MEMORY_TABS)[number]>('Storage')
  const [page, setPage] = useState<MemoryPage>({ total: 0, entries: [], summary: {} })

  useEffect(() => {
    let gone = false
    void (async () => {
      const next = await window.marvi?.getMemory()
      if (!gone && next) setPage(next)
    })()
    return () => {
      gone = true
    }
  }, [tab])

  return (
    <ControlPage
      className="settings-page"
      description={t(
        'What Marvi keeps from a conversation, how she finds it again, and what she already knows.'
      )}
      title={t('Memory')}
    >
      <div className="arc-memory-modes" aria-label={t('Memory settings')}>
        {MEMORY_TABS.map((name) => (
          <button aria-pressed={tab === name} key={name} onClick={() => setTab(name)} type="button">
            {name.toUpperCase()}
          </button>
        ))}
      </div>

      {tab === 'Storage' ? <MemorySettingsSection which="storage" /> : null}
      {tab === 'Recall' ? <MemorySettingsSection which="recall" /> : null}
      {tab === 'Remembered' ? (
        <>
          <ControlSection icon={Database} title={t('Local store')}>
            <ControlRow
              action={<span className="control-value">{page.total}</span>}
              title={t('Entries')}
            />
            <ControlRow
              action={
                <span className="control-value">
                  {page.summary.graph?.entities ?? 0} / {page.summary.graph?.relations ?? 0}
                </span>
              }
              description={t('Entities / relationships. Filled by dreaming, not by hand.')}
              title={t('Knowledge graph')}
            />
          </ControlSection>
          <MemoryList entries={page.entries} />
        </>
      ) : null}
      {tab === 'Import' ? <MemoryImportSection /> : null}
    </ControlPage>
  )
}

/**
 * Bringing memories in from another assistant.
 *
 * Three shapes, because assistants differ in what they can give you:
 *
 * * **A chat assistant** — ChatGPT, Claude, Gemini, Grok — cannot export, but
 *   it can be asked. The prompt below is copied into that chat; what comes
 *   back is a file, and the file goes through the same pipeline as everything
 *   else. The prompt is served by the Gateway rather than written here, so the
 *   format it asks for and the parser that reads it cannot drift apart.
 * * **An agent that keeps files** hands over `MEMORY.md`
 *   directly.
 * * **A memory service** — Honcho, Mem0 — is read over its API.
 *
 * Two steps in every case. Picking the wrong file fails silently — a config
 * file reads as empty and an import would report success — so what was found
 * is shown first, along with anything the credential gate will refuse.
 */
const IMPORT_SOURCES = [
  {
    key: 'chat',
    label: 'A chat assistant',
    detail: 'ChatGPT, Claude, Gemini, Grok — copy a prompt, save the reply'
  },
  { key: 'file', label: 'A memory file', detail: 'MEMORY.md or USER.md from another assistant' },
  { key: 'honcho', label: 'Honcho', detail: 'Read from your account' },
  { key: 'mem0', label: 'Mem0', detail: 'Read from your account' }
] as const

function MemoryImportSection(): React.JSX.Element {
  const [kind, setKind] = useState<(typeof IMPORT_SOURCES)[number]['key']>('chat')
  const [sources, setSources] = useState<MemoryImportSources | null>(null)
  const [workspaces, setWorkspaces] = useState<string[]>([])
  const [scope, setScope] = useState('')
  const [request, setRequest] = useState<MemoryImportRequest | null>(null)
  const [found, setFound] = useState<MemoryImportPreview | null>(null)
  const [result, setResult] = useState<MemoryImportResult | null>(null)
  const [copied, setCopied] = useState(false)
  const [busy, setBusy] = useState('')

  useEffect(() => {
    let gone = false
    void (async () => {
      const next = await window.marvi?.getImportSources()
      if (!gone) setSources(next ?? null)
    })()
    return () => {
      gone = true
    }
  }, [])

  // Asked rather than assumed: on a real account the default workspace was
  // empty and everything was in one named after the assistant that wrote it.
  useEffect(() => {
    if (kind !== 'honcho') return
    let gone = false
    void (async () => {
      const next = await window.marvi?.getHonchoWorkspaces()
      if (gone) return
      setWorkspaces(next?.workspaces ?? [])
      setScope((current) => current || next?.workspaces?.[0] || '')
    })()
    return () => {
      gone = true
    }
  }, [kind])

  const look = async (next: MemoryImportRequest): Promise<void> => {
    setRequest(next)
    setResult(null)
    setBusy('reading')
    try {
      setFound((await window.marvi?.previewMemoryImport(next)) ?? null)
    } finally {
      setBusy('')
    }
  }

  const chooseFiles = async (): Promise<void> => {
    const chosen = (await window.marvi?.chooseMemoryFiles()) ?? []
    if (chosen.length > 0) await look({ paths: chosen })
  }

  const run = async (): Promise<void> => {
    if (!request) return
    setBusy('importing')
    try {
      setResult((await window.marvi?.importMemories(request)) ?? null)
      setFound(null)
      setRequest(null)
    } finally {
      setBusy('')
    }
  }

  const reachable = kind === 'honcho' ? sources?.honcho : kind === 'mem0' ? sources?.mem0 : true

  return (
    <>
      <ControlSection
        description={t(
          'Marvi rewrites each memory to fit rather than pasting it in, leaves out what she already knows, and refuses anything that looks like a credential.'
        )}
        icon={Database}
        title={t('Import from another assistant')}
      >
        <Picker
          options={IMPORT_SOURCES.map((source) => ({
            value: source.key,
            label: source.label,
            detail: source.detail
          }))}
          value={kind}
          onChange={(next) => {
            setKind(next as typeof kind)
            setFound(null)
            setResult(null)
            setRequest(null)
          }}
          placeholder={t('Where from')}
        />

        {kind === 'chat' && sources ? (
          <>
            <ControlRow
              action={
                <ControlButton
                  onClick={() => {
                    void navigator.clipboard.writeText(sources.packPrompt)
                    setCopied(true)
                    window.setTimeout(() => setCopied(false), 2000)
                  }}
                >
                  {copied ? 'Copied' : 'Copy the prompt'}
                </ControlButton>
              }
              description={t(
                'Paste it into ChatGPT, Claude, Gemini or Grok, save the JSON it replies with, then choose that file below.'
              )}
              title={t('Ask it to write down everything it knows')}
            />
            <pre className="service-output skill-body">{sources.packPrompt}</pre>
          </>
        ) : null}

        {kind === 'honcho' ? (
          workspaces.length > 0 ? (
            <Picker
              options={workspaces.map((name) => ({ value: name, label: name, detail: '' }))}
              value={scope}
              onChange={setScope}
              placeholder={t('Workspace')}
            />
          ) : (
            <p className="notice">
              {reachable
                ? 'Looking for your workspaces…'
                : 'No Honcho key found. Set HONCHO_API_KEY, or choose Honcho as your memory provider and give it a key.'}
            </p>
          )
        ) : null}

        {kind === 'mem0' && !reachable ? (
          <p className="notice">
            <Tr
              text={'No Mem0 key found. Set MEM0_API_KEY, or choose Mem0 as your memory provider.'}
            />
          </p>
        ) : null}

        <div className="provider-actions">
          {kind === 'honcho' || kind === 'mem0' ? (
            <ControlButton
              disabled={!!busy || !reachable || (kind === 'honcho' && !scope)}
              onClick={() => void look({ provider: kind, scope })}
            >
              {busy === 'reading' ? 'Reading' : 'Look at what is there'}
            </ControlButton>
          ) : (
            <ControlButton disabled={!!busy} onClick={() => void chooseFiles()}>
              {busy === 'reading' ? 'Reading' : 'Choose files'}
            </ControlButton>
          )}
        </div>
      </ControlSection>

      {found ? (
        <ControlSection icon={Database} title={t('Before importing')}>
          <ControlRow
            action={<span className="control-value">{found.found}</span>}
            description={found.files.map((file) => `${file.name} (${file.found})`).join(' · ')}
            title={t('Memories found')}
          />
          {found.refused.length > 0 ? (
            <ControlRow
              action={<span className="control-value">{found.refused.length}</span>}
              description={`Left out. An assistant that is told a password writes it down like anything else, and these carry one — ${found.refused
                .slice(0, 3)
                .map((row) => row.quote.slice(0, 56))
                .join(' · ')}`}
              icon={ShieldAlert}
              title={t('Refused as credentials')}
            />
          ) : null}
          {found.sample.length > 0 ? (
            <pre className="service-output skill-body">{found.sample.join('\n')}</pre>
          ) : null}
          <div className="provider-actions">
            <ControlButton disabled={found.found === 0 || !!busy} onClick={() => void run()}>
              {busy === 'importing' ? 'Importing' : `Import ${found.found - found.refused.length}`}
            </ControlButton>
            <ControlButton
              onClick={() => {
                setFound(null)
                setRequest(null)
              }}
            >
              <Tr text={'Cancel'} />
            </ControlButton>
          </div>
          {busy === 'importing' ? (
            <p className="notice">
              <Tr
                text={
                  'A model is rewriting each one to fit Marvi, then dreaming over the result to draw the relations between them. Hundreds of memories take a few minutes.'
                }
              />
            </p>
          ) : null}
        </ControlSection>
      ) : null}

      {result ? (
        <ControlSection icon={result.imported > 0 ? Database : ShieldAlert} title={t('Imported')}>
          <ControlRow
            description={
              result.imported > 0
                ? `${result.imported} of ${result.found} kept${
                    result.dreamt?.linked
                      ? `, and ${result.dreamt.linked} relationship${
                          result.dreamt.linked === 1 ? '' : 's'
                        } drawn between them`
                      : ''
                  }. The rest were duplicates of what she already knew, or not about you.`
                : result.detail || 'Nothing in that looked like a memory.'
            }
            title={result.imported > 0 ? 'Done' : 'Nothing imported'}
          />
          {result.refused && result.refused.length > 0 ? (
            <ControlRow
              action={<span className="control-value">{result.refused.length}</span>}
              description={t('Left out because they carried a password, key or identity number.')}
              icon={ShieldAlert}
              title={t('Refused')}
            />
          ) : null}
        </ControlSection>
      ) : null}
    </>
  )
}

/**
 * What is remembered, newest first, filtered.
 *
 * A flat list was fine at four memories and unusable at 147: an import brings
 * years of another assistant's notes in one go, and scrolling is not a way to
 * find out whether Marvi knows something. Search and a source filter, both
 * client-side because the whole list is already here.
 */
function MemoryList({ entries }: { entries: MemoryEntry[] }): React.JSX.Element {
  const [query, setQuery] = useState('')
  const [source, setSource] = useState('')

  // Named by where it came from rather than by kind: "which of these did the
  // import bring in" is the question people actually have after one.
  const sources = Array.from(new Set(entries.map((entry) => entry.source))).sort()
  const shown = entries.filter(
    (entry) =>
      (!source || entry.source === source) &&
      (!query ||
        entry.subject.toLowerCase().includes(query.toLowerCase()) ||
        entry.body.toLowerCase().includes(query.toLowerCase()))
  )

  return (
    <ControlSection
      action={
        sources.length > 1 ? (
          <Picker
            options={[
              { value: '', label: `All ${entries.length}`, detail: '' },
              ...sources.map((name) => ({
                value: name,
                label: name.replace('import:', ''),
                detail: `${entries.filter((entry) => entry.source === name).length}`
              }))
            ]}
            value={source}
            onChange={setSource}
            placeholder={`All ${entries.length}`}
          />
        ) : null
      }
      icon={History}
      title={t('Stored memories')}
    >
      {entries.length > 8 ? (
        <input
          className="skill-search"
          type="text"
          placeholder={t('Search what Marvi remembers')}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      ) : null}
      {entries.length === 0 ? (
        <ControlEmpty
          description={t(
            'Useful preferences and facts will appear after Marvi has something worth retaining.'
          )}
          icon={Database}
          title={t('Nothing remembered yet')}
        />
      ) : shown.length === 0 ? (
        <ControlEmpty
          description={t('Nothing here matches that.')}
          icon={Database}
          title={t('No match')}
        />
      ) : (
        shown.slice(0, 200).map((entry) => (
          <ControlRow
            action={
              <ControlPill
                tone={
                  entry.source === 'dreaming' ? 'neutral' : entry.trusted ? 'neutral' : 'danger'
                }
              >
                {/* Something Marvi worked out is neither a fact she was told
                    nor content from outside, and calling it "Untrusted"
                    alongside an imported email said the wrong thing about
                    both. */}
                {entry.source === 'dreaming'
                  ? 'Worked out'
                  : entry.trusted
                    ? entry.kind
                    : 'From outside'}
              </ControlPill>
            }
            description={`${entry.at.slice(0, 10)} · ${entry.source}`}
            key={entry.id}
            title={entry.subject}
          />
        ))
      )}
    </ControlSection>
  )
}

const ACCESS_LABEL: Record<string, string> = {
  api: 'Pay as you go',
  plan: 'Subscription plan',
  local: 'Local'
}

function ProviderCard({
  provider,
  onSave,
  onRefresh
}: {
  provider: ProviderRow
  onSave: (values: Record<string, string>) => Promise<void>
  onRefresh: () => Promise<void>
}): React.JSX.Element {
  const [open, setOpen] = useState(false)
  const [secret, setSecret] = useState('')
  const [model, setModel] = useState(provider.models.main)
  const [url, setUrl] = useState(provider.baseUrl)
  const [acknowledged, setAcknowledged] = useState(provider.configured)
  const [busy, setBusy] = useState(false)
  const [signIn, setSignIn] = useState('')

  const keyEnv = provider.env.key
  const modelEnv = provider.env.model
  const oauth = provider.oauth
  const needsKey = provider.authType !== 'none' && keyEnv !== '' && oauth === null
  // A plan cannot be connected until its terms warning has actually been read.
  const blocked = provider.warning !== null && !acknowledged

  const save = async (values: Record<string, string>): Promise<void> => {
    setBusy(true)
    try {
      await onSave(values)
      setSecret('')
    } finally {
      setBusy(false)
    }
  }

  // Poll while a browser sign-in is in flight. The Gateway holds the flow; this
  // only asks whether the user has come back yet.
  useEffect(() => {
    if (signIn !== 'waiting') return undefined
    const timer = setInterval(async () => {
      const status = (await window.marvi?.pollOauth(provider.name)) as {
        state?: string
        detail?: string
      } | null
      if (!status) return
      if (status.state === 'connected') {
        setSignIn('')
        await onRefresh()
      } else if (status.state === 'failed' || status.state === 'timed out') {
        setSignIn(status.detail ?? status.state)
      }
    }, 1_500)
    return () => clearInterval(timer)
  }, [signIn, provider.name, onRefresh])

  const connectPlan = async (): Promise<void> => {
    setBusy(true)
    try {
      const started = await window.marvi?.startOauth(provider.name)
      setSignIn(started?.ok ? 'waiting' : (started?.detail ?? 'could not start sign-in'))
    } finally {
      setBusy(false)
    }
  }

  const disconnect = async (): Promise<void> => {
    setBusy(true)
    try {
      await window.marvi?.disconnectProvider(provider.name)
      setSignIn('')
      await onRefresh()
    } finally {
      setBusy(false)
    }
  }

  // A local provider is connected only once it has answered with a model
  // list. It used to count the moment it had a default URL -- which every one
  // of them ships with -- so LM Studio and Ollama read CONNECTED on a machine
  // where neither was running, won the fallback, and answered turns with
  // nothing behind them.
  const offline = provider.reachable === false
  const ready = provider.configured && !offline

  return (
    <div className="service-row provider-row">
      <span className="service-name service-name-with-logo">
        <ServiceLogo className="service-brand-logo" height={18} name={provider.name} width={18} />
        <span>{provider.label}</span>
      </span>
      <span className={`service-state state-${ready ? 'ready' : 'pending'}`}>
        {provider.cooldown
          ? `COOLING DOWN ${Math.round(provider.cooldown.seconds_remaining)}S`
          : offline
            ? 'Not running'
            : oauth
              ? oauth.state.toUpperCase()
              : provider.configured
                ? 'Connected'
                : 'Not connected'}
      </span>
      {offline ? (
        <small className="provider-cooldown">
          <Tr text={'Nothing is listening on'} after />
          {provider.baseUrl} <Tr text={'— start it, or point'} before />{' '}
          {provider.env.url || 'the URL'} <Tr text={'somewhere else.'} before after />
        </small>
      ) : null}
      {provider.accessPath === 'local' && !provider.configured ? (
        <LocalConnect name={provider.name} label={provider.label} onDone={onRefresh} />
      ) : null}
      <small>
        {ACCESS_LABEL[provider.accessPath]} · {provider.apiMode.replace(/_/g, ' ')} ·{' '}
        {provider.models.main || 'no model'}
      </small>
      {provider.cooldown ? (
        <small className="provider-cooldown">{provider.cooldown.reason}</small>
      ) : null}

      {provider.limits.windows.length > 0 ? (
        <small>
          <Tr text={'Limits'} after />
          {provider.limits.windows.map(([win, cap]) => `${cap} / ${win}`).join(', ')}
          {provider.limits.readable ? '' : ' (not published over the API)'}
        </small>
      ) : null}

      <button className="phase" type="button" onClick={() => setOpen(!open)}>
        {open
          ? 'Close'
          : provider.configured
            ? 'Edit'
            : window.marvi?.isMac && provider.accessPath === 'local'
              ? 'Edit endpoint'
              : 'Connect'}
      </button>

      {open ? (
        <div className="provider-form">
          {provider.warning ? (
            <label className="provider-warning">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) => setAcknowledged(event.target.checked)}
              />
              <span>{provider.warning}</span>
            </label>
          ) : null}

          {oauth ? (
            <>
              <small>
                <Tr text="Marvi never sees your password. Sign-in happens on the provider's own page in your browser; Marvi only receives the result" />
                {oauth.encrypted_at_rest && !window.marvi?.isMac
                  ? ', encrypted to this Windows account'
                  : ''}
                .
              </small>
              {oauth.client_id_set ? null : (
                <small className="provider-cooldown">
                  <Tr text={'Set'} after />
                  {oauth.client_id_env}{' '}
                  <Tr text={'first — Marvi does not ship vendor client IDs.'} before after />
                </small>
              )}
              <div className="provider-actions">
                <button
                  className="phase"
                  type="button"
                  disabled={busy || blocked || !oauth.client_id_set || signIn === 'waiting'}
                  onClick={() => void connectPlan()}
                >
                  {blocked
                    ? 'Read the warning first'
                    : signIn === 'waiting'
                      ? 'Waiting for sign-in'
                      : oauth.connected
                        ? 'Sign in again'
                        : 'Sign in'}
                </button>
                {oauth.connected ? (
                  <button
                    className="phase danger"
                    type="button"
                    disabled={busy}
                    onClick={() => void disconnect()}
                  >
                    <Tr text={'Disconnect'} />
                  </button>
                ) : null}
              </div>
              {signIn && signIn !== 'waiting' ? (
                <small className="provider-cooldown">{signIn}</small>
              ) : null}
            </>
          ) : needsKey ? (
            <input
              type="password"
              placeholder={provider.configured ? 'Replace the saved key' : keyEnv}
              value={secret}
              onChange={(event) => setSecret(event.target.value)}
            />
          ) : (
            <small>
              <Tr text={'No credential needed. Start the server and Marvi will find it.'} />
            </small>
          )}

          {provider.accessPath === 'local' ? (
            <input
              type="url"
              placeholder={provider.env.url || 'Server URL'}
              value={url}
              onChange={(event) => setUrl(event.target.value)}
            />
          ) : null}

          <input
            type="text"
            placeholder={t('Model')}
            value={model}
            onChange={(event) => setModel(event.target.value)}
          />

          <div className="provider-actions">
            <button
              className="phase"
              type="button"
              disabled={
                busy ||
                blocked ||
                (needsKey && !secret && model === provider.models.main) ||
                (provider.accessPath === 'local' &&
                  url === provider.baseUrl &&
                  model === provider.models.main)
              }
              onClick={() =>
                void save({
                  ...(secret ? { [keyEnv]: secret } : {}),
                  ...(provider.accessPath === 'local' && provider.env.url
                    ? { [provider.env.url]: url }
                    : {}),
                  ...(model !== provider.models.main ? { [modelEnv]: model } : {})
                })
              }
            >
              {blocked ? 'Read the warning first' : busy ? 'Saving' : 'Save'}
            </button>
            {provider.configured && needsKey ? (
              <button
                className="phase danger"
                type="button"
                disabled={busy}
                onClick={() => void save({ [keyEnv]: '' })}
              >
                <Tr text={'Disconnect'} />
              </button>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}

function ProvidersPanel(): React.JSX.Element {
  const [page, setPage] = useState<ProviderPage | null>(null)
  const [error, setError] = useState('')

  // Used by a card after a sign-in completes, so the page reflects it at once
  // rather than on the next poll.
  const load = useCallback(async (): Promise<void> => {
    const next = await window.marvi?.getProviders()
    setPage(next ?? null)
    setError(next ? '' : 'Marvi Gateway is unavailable')
  }, [])

  useEffect(() => {
    let disposed = false
    const poll = async (): Promise<void> => {
      const next = await window.marvi?.getProviders()
      if (disposed) return
      setPage(next ?? null)
      setError(next ? '' : 'Marvi Gateway is unavailable')
    }
    const timer = setInterval(() => void poll(), 20_000)
    void poll()
    return () => {
      disposed = true
      clearInterval(timer)
    }
  }, [])

  const save = async (values: Record<string, string>): Promise<void> => {
    const next = await window.marvi?.setProviderSettings(values)
    if (next) setPage(next)
    else setError('Could not save; the Gateway did not accept the change')
  }

  const groups: Array<[string, ProviderRow['accessPath']]> = [
    ['Local', 'local'],
    ['Pay as you go', 'api'],
    ['Subscription plans', 'plan']
  ]

  return (
    <ControlPage
      description={t('Connect a model service and choose where each request runs.')}
      title={t('Providers')}
    >
      {!page && !error ? (
        <ProcessingCard
          compact
          detail="Checking configured endpoints and connection state."
          title={t('Loading providers')}
        />
      ) : null}
      {error ? <p className="notice notice-warn">{error}</p> : null}

      {groups.map(([label, path]) => {
        const rows = (page?.providers ?? []).filter((row) => row.accessPath === path)
        if (rows.length === 0) return null
        return (
          <ControlSection icon={path === 'local' ? Server : Wifi} key={path} title={label}>
            <div className="service-list">
              {rows.map((provider) => (
                <ProviderCard
                  key={provider.name}
                  provider={provider}
                  onSave={save}
                  onRefresh={load}
                />
              ))}
            </div>
          </ControlSection>
        )
      })}
    </ControlPage>
  )
}

/**
 * Connect a local provider by asking it for its models.
 *
 * A base URL is not evidence that anything is there. The only proof that
 * matters is a model list coming back, so that is what the button waits for --
 * and a provider that does not answer stays disconnected and says why.
 */
function LocalConnect({
  name,
  label,
  onDone
}: {
  name: string
  label: string
  onDone: () => void
}): React.JSX.Element {
  const [busy, setBusy] = useState(false)
  const [detail, setDetail] = useState('')

  const connect = async (): Promise<void> => {
    setBusy(true)
    setDetail('')
    const result = await window.marvi?.connectLocal(name)
    setBusy(false)
    if (result?.connected) {
      setDetail(`${label} answered with ${result.models} models.`)
      onDone()
      return
    }
    setDetail(result?.detail || `${label} did not answer.`)
  }

  return (
    <div className="provider-connect">
      <button className="phase" disabled={busy} onClick={() => void connect()} type="button">
        {busy ? 'ASKING…' : 'CONNECT'}
      </button>
      {detail ? <small className="provider-cooldown">{detail}</small> : null}
    </div>
  )
}

function IdentityPanel(): React.JSX.Element {
  const [identity, setIdentity] = useState<IdentityStatus | null>(null)
  const [soul, setSoul] = useState('')
  const [user, setUser] = useState('')
  const [saved, setSaved] = useState(true)

  useEffect(() => {
    let disposed = false
    void (async () => {
      const next = await window.marvi?.getIdentity()
      if (disposed || !next) return
      setIdentity(next)
      setSoul(next.soul)
      setUser(next.user)
    })()
    return () => {
      disposed = true
    }
  }, [])

  const save = async (): Promise<void> => {
    const next = await window.marvi?.setIdentity({ soul, user })
    if (next) {
      setIdentity(next)
      setSaved(true)
    }
  }

  return (
    <ControlPage
      description={t(
        "Compose Marvi's identity and your standing preferences from SOUL.md and USER.md."
      )}
      title={t("Marvi's DMN")}
    >
      <ControlSection
        action={
          <ControlButton disabled={saved} onClick={() => void save()}>
            {saved ? <CheckCircle2 aria-hidden="true" /> : null}
            {saved ? 'Saved' : 'Save changes'}
          </ControlButton>
        }
        icon={Sparkles}
        title={t('DMN identity files')}
      >
        {identity ? (
          <ControlRow
            action={
              <span className="control-value">
                {identity.tokens} / {identity.budget} <Tr text={'tokens'} before after />
                {identity.truncated ? ' · Truncated' : ''}
              </span>
            }
            description={identity.directory}
            title={t('Prompt budget')}
          />
        ) : null}
        <label className="control-editor">
          <span>
            <Tr text={'Soul'} />
          </span>
          <small>
            <Tr text={'Voice, temperament, and refusals'} />
          </small>
          <textarea
            rows={10}
            value={soul}
            onChange={(event) => {
              setSoul(event.target.value)
              setSaved(false)
            }}
          />
        </label>
        <label className="control-editor">
          <span>
            <Tr text={'User'} />
          </span>
          <small>
            <Tr text={'Name, hours, and standing preferences'} />
          </small>
          <textarea
            rows={10}
            value={user}
            onChange={(event) => {
              setUser(event.target.value)
              setSaved(false)
            }}
          />
        </label>
      </ControlSection>
    </ControlPage>
  )
}

const SERVICE_LABEL: Record<string, string> = {
  gateway: 'MARVI GATEWAY',
  livekit: 'LIVEKIT SERVER',
  agent: 'VOICE AGENT'
}

const SERVICE_PURPOSE: Record<string, string> = {
  gateway: 'Tool router, memory, mind, and every provider call.',
  livekit: 'Local WebRTC media server. Not needed if LIVEKIT_URL points at the cloud.',
  agent: 'The LiveKit worker that speaks and listens.'
}

/**
 * Service health, with the reason when something is down.
 *
 * This exists because the shell used to show "gateway offline" and nothing
 * else, while the actual Python traceback went to a pipe nobody read.
 */
function ServiceHealth({ compact = false }: { compact?: boolean }): React.JSX.Element {
  const [services, setServices] = useState<ServiceReport[]>([])
  const [expanded, setExpanded] = useState<string | null>(null)

  useEffect(() => {
    let disposed = false
    void window.marvi?.getServices().then((reports) => {
      if (!disposed) setServices(reports ?? [])
    })
    const stop = window.marvi?.onServices((reports) => setServices(reports))
    return () => {
      disposed = true
      stop?.()
    }
  }, [])

  if (services.length === 0) {
    return (
      <span className="construction">
        {t(compact ? 'NO SUPERVISED SERVICES' : 'SERVICES ARE MANAGED OUTSIDE MARVI')}
      </span>
    )
  }

  return (
    <div className="service-list">
      {services.map((service) => {
        const bad = service.state === 'failed' || service.state === 'gave up'
        return (
          <div className="service-row" key={service.name}>
            <span className="service-name">
              {SERVICE_LABEL[service.name] ?? service.name.toUpperCase()}
            </span>
            <span
              className={`service-state state-${
                service.state === 'running' ? 'ready' : bad ? 'error' : 'pending'
              }`}
            >
              {service.state.toUpperCase()}
            </span>
            <small>{SERVICE_PURPOSE[service.name] ?? ''}</small>
            <small className={bad ? 'provider-cooldown' : undefined}>
              {service.detail}
              {service.restarts > 0 ? ` / ${service.restarts} restart attempts` : ''}
            </small>

            {service.output.length > 0 ? (
              <>
                <button
                  className="phase"
                  type="button"
                  onClick={() => setExpanded(expanded === service.name ? null : service.name)}
                >
                  {expanded === service.name ? 'HIDE OUTPUT' : 'SHOW OUTPUT'}
                </button>
                {expanded === service.name ? (
                  <pre className="service-output">{service.output.join('\n')}</pre>
                ) : null}
              </>
            ) : null}

            {bad ? (
              <button
                className="phase"
                type="button"
                onClick={() => void window.marvi?.retryService(service.name)}
              >
                <Tr text={'RETRY NOW'} />
              </button>
            ) : null}
          </div>
        )
      })}
    </div>
  )
}

function VoicePanel({ runtime }: { runtime: RuntimeStatus }): React.JSX.Element {
  if (runtime.resources.low_resource) {
    return (
      <section className="voice-page voice-page-disabled" aria-label={t('Voice unavailable')}>
        <div className="voice-disabled-card" role="status">
          <AbstractIcon name="voice" size={26} />
          <strong>{t('Voice not working in low-resource mode')}</strong>
          <span>{t('Turn off low-resource mode to restore LiveKit, speech and microphone controls.')}</span>
        </div>
      </section>
    )
  }
  const mac = runtime.components.mac_voice
  if (mac) return <MacVoice unavailable={mac.state === 'ready' ? '' : mac.detail} />
  return <ActiveVoicePanel runtime={runtime} />
}

function ActiveVoicePanel({ runtime }: { runtime: RuntimeStatus }): React.JSX.Element {
  const voice = useStore($voiceState)
  const sessionMetrics = useStore($sessionMetrics)
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([])
  const [deviceError, setDeviceError] = useState('')

  useEffect(() => {
    let disposed = false
    void navigator.mediaDevices
      ?.enumerateDevices()
      .then((all) => {
        if (disposed) return
        setDevices(all.filter((device) => device.kind === 'audioinput'))
      })
      .catch(() => setDeviceError('Could not read audio devices'))
    return () => {
      disposed = true
    }
  }, [])

  // The phase, the blocker and the warming flag moved to the header with
  // `VoiceStatus`, which reads them from the same runtime this does. What is
  // left here is what the field itself needs.
  const warming = runtime.components.voice?.state === 'starting'
  const speaking = voice.phase === 'speaking'
  const listening = voice.phase === 'listening' || voice.phase === 'wake'

  return (
    <section className="voice-page">
      <div className="voice-orb-surface">
        <VoiceOrb active={speaking || listening} level={voice.level} phase={voice.phase} />
        {/* One stack, positioned once.
         *
         * The orb's canvas fills the surface, so anything after it in normal
         * flow lands below the bottom edge — outside the field entirely, which
         * is where the question and the secret field were appearing. The
         * subtitles escaped that by positioning themselves, and copying that
         * trick per card is how three things end up overlapping each other.
         * They share a container instead. */}
        <div className="voice-stack">
          <Subtitles />
          <AskedQuestion />
          <SecretField />
        </div>
      </div>

      {/* The status moved into the page header -- see `VoiceStatus`. It was a
          panel the size of a paragraph floating over the field, competing with
          two cards and the orb for one glance, while the header spent its slot
          on a hardcoded `READY / Say Marvi`.

          The wake indicator stays on the field: it is about the room rather
          than about the session, and it is the one thing here worth a chip of
          its own. */}
      <div className="voice-hud voice-hud-wake">
        <WakeIndicator />
      </div>

      {/* The pickers, handed to the activity card rather than floated beside
          it. Two panels in one corner read as two unrelated widgets; together
          they read as one instrument — which models are working, and what the
          work is. */}
      <VoiceActivityCard
        rig={
          <dl className="voice-hud-rig">
            <div>
              <dt>
                <Tr text={'LLM'} />
              </dt>
              <dd>
                <VoiceModelPicker current={runtime.model?.llm ?? ''} />
              </dd>
            </div>
            <div>
              <dt>
                <Tr text={'SPEECH IN'} />
              </dt>
              <dd>
                <RecogniserPicker compact />
              </dd>
            </div>
            <div>
              {/* The voice, chosen here rather than three clicks away in Settings.
              It is the one thing about speech output anybody changes, and the
              page where you hear it is the page to change it on. */}
              <dt>
                <Tr text={'SPEECH OUT'} />
              </dt>
              <dd>
                <VoicePicker compact />
              </dd>
            </div>
            <div>
              <dt>
                <Tr text={'MIC'} />
              </dt>
              <dd>{deviceError ? 'unavailable' : microphoneLabel(devices)}</dd>
            </div>
          </dl>
        }
      />

      {/* Opposite it, the month. Marvi reaches the same calendar through
          calendar_events / calendar_add / calendar_move / calendar_remove, so
          the card and the assistant are looking at one thing rather than two
          views that can disagree. */}
      <CalendarCard />

      <MessageTiming
        aria-label={t('Voice session metrics')}
        className="voice-session-timing"
        stats={sessionTimingStats(sessionMetrics)}
        streaming={speaking || listening}
      />

      <ConversationBar level={voice.level} warming={warming} />
    </section>
  )
}

/**
 * Whether Marvi is listening for her name, and when she last heard it.
 *
 * The gate had no surface at all before this: no way to see that the model had
 * loaded, and nothing when it fired. A gate silently not running looked
 * exactly like one running and never triggering — both are Marvi ignoring you.
 */
function useWake(pollMs: number): WakeStatus | null {
  // Three components want this at 1.5 s, 3 s and 4 s. They used to be three
  // requests; they are now three subscribers to one, running at 1.5 s.
  return usePolled<WakeStatus>(
    'voice/wake',
    () => window.marvi?.getWake() ?? Promise.resolve(null),
    pollMs
  )
}

/**
 * What the wake word is doing, in three words, in the status bar.
 *
 * Three states rather than a light that is on or off, because the one worth
 * seeing is the middle one. ON means it will start at your next login. LIVE
 * means it is holding the microphone right now. A listener registered but not
 * running is the failure that used to be invisible — she simply never answered
 * and nothing anywhere said why.
 */
function WakeStatusItem({ onOpen }: { onOpen: () => void }): React.JSX.Element | null {
  const wake = useWake(3000)
  if (!wake) return null

  const { autostart, running } = wake.listener
  const heard = wake.recentlyHeard
  // Registered and silent for a while is stopped, not starting. It said
  // STARTING for thirty hours straight, which is a status bar lying rather
  // than reporting.
  const stopped = autostart && !running && (wake.listener.silentFor ?? 0) > 60
  const label = heard
    ? 'HEARD'
    : running
      ? 'LIVE'
      : stopped
        ? 'STOPPED'
        : autostart
          ? 'STARTING'
          : 'OFF'
  const tooltip = heard
    ? `Heard her name at ${Math.round(wake.confidence * 100)}% confidence`
    : running
      ? 'Listening for “Marvi” — say it to join hands-free'
      : autostart
        ? stopped
          ? `Registered, but it has not been heard from for ${sinceWhen(wake.listener.silentFor)}`
          : 'Registered to start at login, and coming up'
        : 'Not listening. Turn it on in Voice settings.'
  const state = heard || running ? 'ready' : autostart && !stopped ? 'starting' : 'offline'

  return (
    <UiTooltip label={tooltip} side="top">
      <button
        aria-label={`Wake ${label.toLowerCase()}`}
        className="status-item status-health"
        onClick={onOpen}
        type="button"
      >
        <Sparkles aria-hidden="true" />
        <span aria-hidden="true" className={`status-health-dot tone-${stateTone(state)}`} />
      </button>
    </UiTooltip>
  )
}

function WakeIndicator(): React.JSX.Element | null {
  // Polled quickly, because the whole point is to acknowledge a detection
  // while the person who spoke is still waiting to see whether it landed.
  const wake = useWake(1500)
  if (!wake) return null

  if (!wake.modelPresent) {
    return (
      <p className="voice-hud-blocker">
        <Tr text={'Wake word model missing — press Join instead'} />
      </p>
    )
  }
  if (!wake.listener.autostart) return null

  return (
    <span className={`wake-chip${wake.recentlyHeard ? ' is-heard' : ''}`}>
      {wake.recentlyHeard
        ? `Heard you — ${Math.round(wake.confidence * 100)}%`
        : wake.listener.running
          ? 'Listening for “Marvi”'
          : 'Wake word not running'}
    </span>
  )
}

/**
 * The wake word switch, which now controls the thing it says it does.
 *
 * It used to set `MARVI_WAKE_WORD`, an environment variable read by a gate
 * inside the voice session — so it only ever decided which of the turns you
 * had already joined for counted, and did nothing at all when Marvi was
 * closed. The switch now registers the standalone listener to start at login,
 * which is the only arrangement in which a wake word means anything.
 */
/** "two minutes", "30 hours" — enough to tell a hiccup from a death. */
function sinceWhen(seconds: number | null): string {
  if (seconds === null) return 'never'
  if (seconds < 90) return `${Math.round(seconds)} seconds`
  if (seconds < 5400) return `${Math.round(seconds / 60)} minutes`
  if (seconds < 172800) return `${Math.round(seconds / 3600)} hours`
  return `${Math.round(seconds / 86400)} days`
}

function WakeSettings(): React.JSX.Element {
  const wake = useWake(4000)
  // Held locally so the switch moves on the click rather than on the next
  // poll. Turning it on shells out to the registry and can take a moment.
  const [busy, setBusy] = useState(false)
  const [pending, setPending] = useState<boolean | null>(null)
  const [restartPending, setRestartPending] = useState<boolean | null>(null)

  if (!wake)
    return (
      <span className="construction">
        <Tr text={'UNAVAILABLE'} />
      </span>
    )

  const set = (values: Record<string, string>): void => {
    void window.marvi?.setProviderSettings(values)
  }

  const on = pending ?? wake.listener.autostart
  const autoRestart = restartPending ?? wake.autoRestart
  const toggle = async (want?: boolean): Promise<void> => {
    const target = want ?? !on
    setBusy(true)
    setPending(target)
    try {
      // Enabling stops whatever is already running before starting, so asking
      // for `true` while it is already registered is a restart.
      const next = await window.marvi?.setWakeAutostart(target, wake.device)
      setPending(next?.autostart ?? target)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="voice-choice">
      <button
        aria-checked={on}
        className={on ? 'mode-switch active' : 'mode-switch'}
        disabled={busy}
        onClick={() => void toggle()}
        role="switch"
        type="button"
      >
        {on ? 'LISTENING FOR “MARVI”' : 'OFF — PRESS JOIN'}
      </button>

      {on ? (
        <>
          <WakeConfidence
            heardTotal={wake.heardTotal}
            onChange={(next) => set({ [wake.thresholdSetting]: next })}
            recent={wake.recent}
            threshold={wake.threshold}
          />
          <ControlRow
            action={
              <button
                aria-checked={autoRestart}
                className={autoRestart ? 'mode-switch active' : 'mode-switch'}
                onClick={() => {
                  const target = !autoRestart
                  setRestartPending(target)
                  void window.marvi
                    ?.setProviderSettings({
                      [wake.autoRestartSetting]: target ? 'on' : 'off'
                    })
                    .then(() => refresh('voice/wake'))
                }}
                role="switch"
                type="button"
              >
                {autoRestart ? 'AUTO RESTART ON' : 'AUTO RESTART OFF'}
              </button>
            }
            description={
              autoRestart
                ? 'If the microphone or detector stops, the wake-word host keeps retrying with a bounded delay.'
                : 'A stopped listener stays stopped. Use Start it or turn Wake Word off and on when you want it back.'
            }
            icon={RefreshCw}
            title={t('Restart after a crash')}
          />
          {!wake.listener.running && wake.listener.everRan ? (
            <ControlRow
              action={
                <button
                  className="ghost-button"
                  disabled={busy}
                  onClick={() => void toggle(true)}
                  type="button"
                >
                  <Tr text={'START IT'} />
                </button>
              }
              description={`It last reported ${sinceWhen(
                wake.listener.silentFor
              )} ago and has not since. Starting it re-registers the listener and launches it now, rather than waiting for the next login.`}
              icon={ShieldAlert}
              title={t('The listener has stopped')}
            />
          ) : null}
          <p className="notice">
            {wake.device
              ? `Listening on ${wake.device}. `
              : 'Listening on the system default microphone. '}
            <Tr text="Right-click Marvi’s tray icon to change it — the listener opens the microphone and knows which devices it can use." />
          </p>
          <p className="notice">
            {!wake.modelPresent
              ? 'No wake word model found, so there is nothing to listen with.'
              : wake.listener.running
                ? 'Running now, and at every login. Saying “Marvi” joins the same way pressing Join does — and opens Marvi first if she is closed.'
                : wake.listener.error ||
                  (wake.listener.everRan
                    ? ''
                    : 'Registered to start at login. It has not started yet; give it a moment.')}
          </p>
        </>
      ) : null}
    </div>
  )
}

/**
 * The recogniser used by both the Voice rig and Speech recognition settings.
 *
 * `compact` drops the refresh button for the rig readout, which is a
 * dt/dd strip tuned to fit one picker trigger per row (see the `.voice-hud-rig`
 * rules) -- a second control there does not have room to land. Settings is
 * where the space and the need both are: the engine list only ever changes by
 * installing something in Setup or the Agent restarting with a new one, and
 * before this there was nothing on this page that asked the Gateway again
 * short of restarting Marvi.
 */
function RecogniserPicker({ compact = false }: { compact?: boolean } = {}): React.JSX.Element {
  const page = useStore($recognisers)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    void refreshRecognisers()
  }, [])

  if (page && page.engines.length === 0) {
    return (
      <span className="construction">
        <Tr text={'RECOGNISERS UNAVAILABLE — THE GATEWAY DID NOT ANSWER.'} />
      </span>
    )
  }

  return (
    <div className="voice-choice">
      <Picker
        options={(page?.engines ?? []).map((engine) => ({
          value: engine.id,
          label: engine.name,
          detail: engine.available
            ? engine.description
            : `${engine.description} Install it in Setup first.`,
          hint: engine.runtime === 'in-process' ? 'LOCAL ENGINE' : 'OPTIONAL DOWNLOAD',
          disabled: !engine.available
        }))}
        value={page?.selected ?? ''}
        onChange={(next) => void chooseRecogniser(next)}
        placeholder={t('Parakeet TDT 0.6B')}
        searchPlaceholder="Search STT engines…"
        empty="No STT engines available."
      />
      {compact ? null : (
        <UiTooltip label={t('Ask the Gateway which STT engines are installed, again')}>
          <ControlButton
            className="voice-choice-refresh"
            disabled={refreshing}
            onClick={() => {
              setRefreshing(true)
              void refreshRecognisers().finally(() => setRefreshing(false))
            }}
          >
            <RefreshCw aria-hidden="true" className={refreshing ? 'is-spinning' : ''} />
            {refreshing ? 'Refreshing' : 'Refresh'}
          </ControlButton>
        </UiTooltip>
      )}
      {page?.missing ? (
        <span className="construction">
          <Tr
            text={
              'THE SELECTED RECOGNISER IS NOT INSTALLED. MARVI FALLS BACK TO THE DEFAULT — INSTALL IT IN SETUP OR PICK AN AVAILABLE ENGINE.'
            }
          />
        </span>
      ) : null}
    </div>
  )
}

/**
 * Which voice Marvi speaks in.
 *
 * Twenty-five ship with the TTS model and nothing listed any of them: the
 * voice was an environment variable holding a filename, so choosing one meant
 * knowing the naming convention and typing it exactly.
 *
 * No preview, and that is a limitation rather than an omission. These are
 * speaker embeddings, not samples — there is no audio to play without running
 * the TTS engine, which lives in the Agent's process and its own environment.
 *
 * `compact` drops the refresh button for the rig readout beside the orb,
 * which has room for one picker trigger per row and not a second control (see
 * `.voice-hud-rig`). Settings is where it belongs: swapping the Agent's TTS
 * engine used to mean this list was wrong until Marvi was restarted, because
 * nothing here ever asked the Gateway a second time.
 */
function VoicePicker({ compact = false }: { compact?: boolean } = {}): React.JSX.Element {
  // Shared, not local.
  //
  // This component is rendered twice -- the Voice page's rig and Settings --
  // and each copy used to hold its own `useState` and do its own fetch, so
  // changing the voice in one left the other showing the old one. The two
  // pickers disagreed about what Marvi was actually speaking with, which is a
  // bad thing for the control that decides it to do. The recogniser picker has
  // been on a shared store for the same reason; `$voices` is the other half.
  const page = useStore($voices)
  const setPage = (next: VoicePage | null): void => $voices.set(next)
  const [refreshing, setRefreshing] = useState(false)

  const reload = async (): Promise<void> => {
    await refreshVoices()
  }

  useEffect(() => {
    // Only when nothing has read it yet: a second picker mounting should show
    // what the first already fetched rather than ask again.
    if ($voices.get() === null) void refreshVoices()
  }, [])

  // An empty list used to mean "the multi-gigabyte voice download has not
  // finished". It cannot mean that any more -- the voices are part of an 82M
  // checkpoint -- so an empty list now means the Gateway did not answer.
  if (page && page.voices.length === 0) {
    return (
      <span className="construction">
        <Tr text={'VOICES UNAVAILABLE — THE GATEWAY DID NOT ANSWER.'} />
      </span>
    )
  }

  return (
    <div className="voice-choice">
      <Picker
        options={(page?.engines ?? []).map((engine) => ({
          value: engine.id,
          label: engine.name,
          detail: engine.available
            ? engine.description
            : `${engine.description} Install in Setup first.`,
          hint: engine.runtime === 'in-process' ? 'DEFAULT' : 'ISOLATED LOCAL ENGINE',
          disabled: !engine.available
        }))}
        value={page?.selectedEngine ?? ''}
        onChange={(next) => {
          if (!page?.engineSetting) return
          const engine = page.engines.find((item) => item.id === next)
          setPage({
            ...page,
            selectedEngine: next,
            selected: engine?.defaultVoice ?? '',
            voices: [],
            missing: false,
            engineMissing: false
          })
          void window.marvi
            ?.setProviderSettings({
              [page.engineSetting]: next,
              [page.setting]: engine?.defaultVoice ?? ''
            })
            .then(() => reload())
        }}
        placeholder={t('Kokoro 82M')}
        searchPlaceholder="Search TTS engines…"
        empty="No TTS engines available."
      />
      {page?.engineMissing ? (
        <span className="construction">
          <Tr
            text={
              'THE SELECTED TTS ENGINE IS NOT INSTALLED. MARVI FALLS BACK TO KOKORO — INSTALL IT IN SETUP OR PICK AN AVAILABLE ENGINE.'
            }
          />
        </span>
      ) : null}
      <Picker
        options={(page?.voices ?? []).map((voice) => ({
          value: voice.id,
          label: voice.name,
          // A recorded voice has no language or gender to state — nobody
          // asked for either — so the detail says where it came from instead
          // of showing an empty separator.
          detail: voice.cloned
            ? 'Recorded here'
            : [voice.language, voice.gender].filter(Boolean).join(' · '),
          hint: voice.cloned ? 'CLONED' : voice.id
        }))}
        value={page?.selected ?? ''}
        onChange={(next) => {
          if (!page?.setting) return
          setPage({ ...page, selected: next, missing: false })
          void window.marvi?.setProviderSettings({ [page.setting]: next })
        }}
        placeholder={t('Model default')}
        searchPlaceholder="Search voices…"
        empty="No voices available."
      />
      {compact ? null : (
        <UiTooltip label={t('Ask the Gateway which TTS engines and voices are installed, again')}>
          <ControlButton
            className="voice-choice-refresh"
            disabled={refreshing}
            onClick={() => {
              setRefreshing(true)
              void reload().finally(() => setRefreshing(false))
            }}
          >
            <RefreshCw aria-hidden="true" className={refreshing ? 'is-spinning' : ''} />
            {refreshing ? 'Refreshing' : 'Refresh'}
          </ControlButton>
        </UiTooltip>
      )}
      {page?.missing ? (
        // Almost always a speaker name left over from the previous engine.
        // Saying "not installed" would send someone to the installer for a
        // file that no longer exists in any version.
        <span className="construction">
          {`"${page.selected}" IS NOT ONE OF THESE VOICES. MARVI IS SPEAKING AS THE DEFAULT — PICK ONE TO REPLACE IT.`}
        </span>
      ) : null}
    </div>
  )
}

/**
 * The model answering spoken turns.
 *
 * Sits in the rig readout rather than in settings because it is the number you
 * are most likely to want to change while listening to Marvi be slow. Unlike
 * the composer's, this one is persistent: voice has no session to scope a
 * choice to, so picking here writes the Voice auxiliary role rather than the
 * global model used by the Models page.
 */
function VoiceModelPicker({ current }: { current: string }): React.JSX.Element {
  const [page, setPage] = useState<ModelPage | null>(null)
  const [providers, setProviders] = useState<ProviderPage | null>(null)
  const [auxiliary, setAuxiliary] = useState<AuxiliaryPage | null>(null)
  const [chosen, setChosen] = useState('')

  useEffect(() => {
    let gone = false
    void (async () => {
      const [models, settings, voiceSettings] = await Promise.all([
        window.marvi?.getModels({}),
        window.marvi?.getProviders(),
        window.marvi?.getAuxiliary()
      ])
      if (gone) return
      setPage(models ?? null)
      setProviders(settings ?? null)
      setAuxiliary(voiceSettings ?? null)
    })()
    return () => {
      gone = true
    }
  }, [])

  const rows = page?.providers ?? []
  if (rows.length === 0) return <>{current || 'not selected'}</>

  const voiceRole = auxiliary?.roles.find((role) => role.key === 'voice')
  const configured = providers?.selected
    ? rows.find((row) => row.provider === providers.selected)
    : undefined
  const roleSelection =
    voiceRole && !voiceRole.auto ? `${voiceRole.provider}::${voiceRole.model}` : ''
  const mainSelection = configured?.selected ? `${configured.provider}::${configured.selected}` : ''
  const active = chosen && chosen.includes('::') ? chosen : roleSelection || mainSelection

  const [activeProvider, ...activeModel] = active.split('::')

  return (
    <ModelPicker
      className="voice-model-picker"
      providers={rows}
      showEffort={false}
      value={active ? { provider: activeProvider, model: activeModel.join('::') } : null}
      onChange={(next) => {
        if (!next) return
        setChosen(`${next.provider}::${next.model}`)
        if (!voiceRole?.setting) return
        void (async () => {
          const saved = await window.marvi?.setProviderSettings({
            [voiceRole.setting]: `${next.provider}/${next.model}`
          })
          if (!saved) return
          setProviders(saved)
          const updated = await window.marvi?.getAuxiliary()
          if (updated) setAuxiliary(updated)
        })()
      }}
      placeholder={current || 'not selected'}
      searchPlaceholder="Search models…"
    />
  )
}

/**
 * Words appearing as they arrive.
 *
 * The newest few are highlighted briefly, so a transcript that is still being
 * recognised reads as in-progress rather than as a finished sentence. Driven
 * by the text actually growing -- not a timer replaying a complete string,
 * which looks like streaming and tells you nothing.
 */
/**
 * What is being said, under the orb, like subtitles.
 *
 * Fed from the room's own transcription stream rather than the runtime poll:
 * words arrive several times a second and the poll is two seconds wide, so the
 * polled version showed a sentence landing whole, late, having missed the thing
 * that makes live text worth watching.
 *
 * Two lines at most, and the newest one leads. Anything longer stops being a
 * glance and becomes a transcript, which is what Chat is for.
 */
function Subtitles(): React.JSX.Element | null {
  const heard = useStore($heard)
  const spoken = useStore($spoken)

  if (!heard && !spoken) return null

  return (
    <div aria-live="polite" className="voice-subtitles">
      {heard ? (
        <p className={`voice-line is-you${heard.final ? '' : ' is-live'}`} key={heard.id}>
          <span className="voice-who">
            <Tr text={'YOU'} />
          </span>
          <span className="voice-words">
            <StreamingWords text={subtitleTail(heard.text)} live={!heard.final} />
          </span>
        </p>
      ) : null}
      {spoken ? (
        <p className={`voice-line is-marvi${spoken.final ? '' : ' is-live'}`} key={spoken.id}>
          <span className="voice-who">
            <Tr text={'MARVI'} />
          </span>
          <span className="voice-words">
            <StreamingWords text={subtitleTail(spoken.text)} live={!spoken.final} />
          </span>
        </p>
      ) : null}
    </div>
  )
}

/**
 * A question Marvi asked, answered here rather than out loud.
 *
 * This is the point of the card, not a convenience on top of it. A spoken
 * answer goes through the recogniser, and the recogniser is where the meaning
 * is lost — "the second one" arrives as "the seconde one", a filename comes
 * back misspelled, a number comes back as a word. Asking a clarifying question
 * and then mis-hearing the answer is worse than not asking, because both sides
 * now believe the ambiguity is settled.
 *
 * Pressing or typing sends exactly those characters into the conversation as
 * the user's own turn. Nothing is waiting on it, so there is no decline button
 * and no token: a question can be answered by saying something else entirely,
 * and that is a complete answer.
 */
function AskedQuestion(): React.JSX.Element | null {
  const runtime = useStore($runtimeState)
  const question = runtime.assistant.question

  // Keyed by the question, so a new one arrives with an empty box rather than
  // with whatever was half-typed in answer to the last. React's own answer to
  // "reset state when the input changes", and it needs no effect.
  return question ? <QuestionCard key={question.id} question={question} /> : null
}

function QuestionCard({ question }: { question: PendingQuestion }): React.JSX.Element {
  const link = useStore($voiceLink)
  const [sending, setSending] = useState(false)
  const [typed, setTyped] = useState('')

  const answer = (text: string): void => {
    const words = text.trim()
    if (!words || sending) return
    setSending(true)
    void (async () => {
      // Into the room first: that is the answer. Clearing the card is
      // bookkeeping, and doing it first would take the question off screen
      // even when there is no call to send it into.
      const said = await sayAsUser(words)
      if (said) await window.marvi?.answerQuestion(question.id, words)
      setSending(false)
    })()
  }

  const live = link === 'live'

  return (
    <div className="voice-question" role="group" aria-label={t('Marvi asked')}>
      <p className="voice-question-text">{question.text}</p>
      {question.choices.length ? (
        <div className="voice-question-choices">
          {question.choices.map((choice) => (
            <button
              className="ghost-button"
              disabled={!live || sending}
              key={choice}
              onClick={() => answer(choice)}
              type="button"
            >
              {choice}
            </button>
          ))}
        </div>
      ) : null}
      {/* Always offered, never listed as a choice. "Other" as a fifth button
          costs a click to reach a box that could just be here. */}
      <form
        className="voice-question-other"
        onSubmit={(event) => {
          event.preventDefault()
          answer(typed)
        }}
      >
        <input
          aria-label={t('Type your answer')}
          disabled={!live || sending}
          onChange={(event) => setTyped(event.target.value)}
          placeholder={question.choices.length ? 'Or type an answer…' : 'Type your answer…'}
          value={typed}
        />
        <button className="ghost-button" disabled={!live || sending || !typed.trim()} type="submit">
          <Tr text={'Send'} />
        </button>
      </form>
      <p className="voice-question-note">
        {live
          ? 'Answers typed here reach Marvi exactly as written.'
          : 'Join to answer — typing avoids the recogniser mishearing it.'}
      </p>
    </div>
  )
}

/**
 * A credential Marvi asked for, typed here and nowhere else.
 *
 * The value goes renderer → main → Gateway → settings store, and stops. It is
 * never sent into the room the way a `clarify` answer is, never returned to
 * the model, and never logged. Marvi learns the name and that it was saved.
 *
 * That is not caution for its own sake: a key spoken aloud goes through a
 * speech recogniser, into a transcript, and into a model provider's logs. This
 * is the difference between a key on your machine and a key in somebody else's.
 */
function SecretField(): React.JSX.Element | null {
  const runtime = useStore($runtimeState)
  const request = runtime.assistant.secret

  // Keyed, so a second request never inherits the first one's typed value or
  // its revealed state. Remounting is the cheap correct reset here, and for a
  // field holding a credential it is the one that leaves nothing behind.
  return request ? <SecretCard key={request.id} request={request} /> : null
}

function SecretCard({ request }: { request: PendingSecret }): React.JSX.Element {
  const [value, setValue] = useState('')
  const [shown, setShown] = useState(false)
  const [saving, setSaving] = useState(false)

  const settle = (secret: string): void => {
    if (saving) return
    setSaving(true)
    void (async () => {
      await window.marvi?.saveSecret({ id: request.id, name: request.name, value: secret })
      // Cleared here as well as on the next render: the state that held it is
      // this component's, and leaving it set keeps the value in the window.
      setValue('')
      setSaving(false)
    })()
  }

  return (
    <div className="voice-secret" role="group" aria-label={`Marvi asked for ${request.name}`}>
      <p className="voice-secret-why">
        {request.why || `Marvi needs ${request.name} to continue.`}
      </p>
      <form
        className="voice-secret-row"
        onSubmit={(event) => {
          event.preventDefault()
          settle(value)
        }}
      >
        <label htmlFor="marvi-secret">{request.name}</label>
        <input
          autoComplete="off"
          disabled={saving}
          id="marvi-secret"
          onChange={(event) => setValue(event.target.value)}
          spellCheck={false}
          // Masked by default. Shown only while the button is held on, because
          // the reason to reveal it is to check a paste, not to read it out.
          type={shown ? 'text' : 'password'}
          value={value}
        />
        <button
          aria-label={shown ? 'Hide' : 'Show'}
          aria-pressed={shown}
          className="ghost-button"
          onClick={() => setShown((was) => !was)}
          type="button"
        >
          {shown ? 'Hide' : 'Show'}
        </button>
        <button className="ghost-button" disabled={saving || !value} type="submit">
          <Tr text={'Save'} />
        </button>
        <button className="ghost-button" disabled={saving} onClick={() => settle('')} type="button">
          <Tr text={'Not now'} />
        </button>
      </form>
      <p className="voice-question-note">
        <Tr text={'Saved as a setting on this machine. Marvi is told the name, never the value.'} />
      </p>
    </div>
  )
}

function StreamingWords({ text, live }: { text: string; live: boolean }): React.JSX.Element {
  const words = text.split(/\s+/).filter(Boolean)

  return (
    <>
      {words.map((word, index) => (
        <span
          // Keyed by position and word together, so a word that is revised
          // animates in again and one that is merely re-rendered does not.
          className={live && index >= words.length - 2 ? 'voice-word is-fresh' : 'voice-word'}
          key={`${index}-${word}`}
        >
          {word}{' '}
        </span>
      ))}
      {live ? <span aria-hidden="true" className="voice-caret" /> : null}
    </>
  )
}

/** The input Marvi will actually use, named rather than counted. "4 found"
 * tells you nothing about which one is live. */
function microphoneLabel(devices: MediaDeviceInfo[]): string {
  if (devices.length === 0) return 'none found'
  const preferred = devices.find((device) => device.deviceId === 'default') ?? devices[0]
  const name = (preferred.label || 'unnamed input').replace(/^Default\s*-\s*/i, '')
  return name.length > 28 ? `${name.slice(0, 27)}…` : name
}

function PluginsPanel(): React.JSX.Element {
  const [page, setPage] = useState<PluginPage | null>(null)
  const [busy, setBusy] = useState('')
  const [confirming, setConfirming] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(async (): Promise<void> => {
    const next = await window.marvi?.getPlugins()
    if (next) setPage(next)
  }, [])

  useEffect(() => {
    // Guarded rather than a bare `void load()`: navigating away mid-fetch would
    // otherwise set state on a panel that no longer exists.
    let disposed = false
    void (async () => {
      const next = await window.marvi?.getPlugins()
      if (!disposed && next) setPage(next)
    })()
    return () => {
      disposed = true
    }
  }, [])

  const act = async (name: string, action: 'install' | 'update' | 'remove'): Promise<void> => {
    setBusy(name)
    setError('')
    setConfirming('')
    try {
      const next = await window.marvi?.pluginAction(name, action)
      if (next) setPage(next)
      else setError(`${action} failed — see the Doctor page`)
    } finally {
      setBusy('')
    }
  }

  return (
    <ControlPage
      description={t('Long-running local services that extend Marvi.')}
      title={t('Plugins')}
    >
      {error ? <p className="notice notice-warn">{error}</p> : null}

      {!page ? (
        <ProcessingCard
          compact
          detail="Reading declared plugins and their local state."
          title={t('Loading plugins')}
        />
      ) : null}

      <ControlSection icon={Box} title={t('Installed and available')}>
        <div className="service-list">
          {(page?.plugins ?? []).map((plugin) => (
            <div className="service-row" key={plugin.name}>
              <span className="service-name">{plugin.title}</span>
              <span
                className={`service-state state-${
                  !plugin.supported || (plugin.installed && !plugin.running)
                    ? 'error'
                    : plugin.installed
                      ? 'ready'
                      : busy === plugin.name
                        ? 'starting'
                        : 'pending'
                }`}
              >
                {busy === plugin.name
                  ? 'Working'
                  : plugin.installed
                    ? plugin.running
                      ? `Installed ${plugin.version ? `v${plugin.version}` : ''}`.trim()
                      : 'Not running'
                    : plugin.detail}
              </span>
              {plugin.why ? <small>{plugin.why}</small> : null}
              <small className="plugin-repo">
                {plugin.repo}
                {plugin.ref ? ` (${plugin.ref})` : ' (default branch)'}
                {plugin.commit ? <> @<TechnicalText>{plugin.commit}</TechnicalText></> : ''}
              </small>
              {plugin.installed && (!plugin.supported || !plugin.running) ? (
                <small className="provider-cooldown">{plugin.detail}</small>
              ) : null}
              {plugin.tools.length > 0 ? (
                <small>
                  {plugin.tools.length} <Tr text={'tools:'} before after />
                  {plugin.tools.join(', ')}
                </small>
              ) : null}

              {confirming === plugin.name ? (
                <div className="chat-confirm">
                  <p>
                    <bdi dir="auto">{plugin.title}</bdi>{' '}
                    <Tr text="runs its own code inside Marvi and installs its dependencies into Marvi's environment. Only install plugins you trust." />
                  </p>
                  <div className="provider-actions">
                    <button
                      className="phase active"
                      type="button"
                      onClick={() => void act(plugin.name, 'install')}
                    >
                      <Tr text={'Install'} />
                    </button>
                    <button className="phase" type="button" onClick={() => setConfirming('')}>
                      <Tr text={'Cancel'} />
                    </button>
                  </div>
                </div>
              ) : (
                <div className="provider-actions">
                  {plugin.installed ? (
                    <>
                      <button
                        className="phase"
                        type="button"
                        disabled={!!busy}
                        onClick={() => void act(plugin.name, 'update')}
                      >
                        <Tr text={'Update'} />
                      </button>
                      <button
                        className="phase danger"
                        type="button"
                        disabled={!!busy}
                        onClick={() => void act(plugin.name, 'remove')}
                      >
                        <Tr text={'Remove'} />
                      </button>
                    </>
                  ) : (
                    <button
                      className="phase"
                      type="button"
                      disabled={!!busy}
                      onClick={() => setConfirming(plugin.name)}
                    >
                      <Tr text={'Install'} />
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>

        {(page?.plugins ?? []).length === 0 ? (
          <ControlEmpty
            description={t('Add a declaration to config/plugin-sources.json.')}
            title={t('No plugins declared')}
          />
        ) : null}
      </ControlSection>
      <ControlSection icon={Wrench} title={t('Plugin storage')}>
        <button className="phase" type="button" onClick={() => void load()}>
          <Tr text={'Check again'} />
        </button>
        {page ? (
          <>
            <small>
              <Tr text={'Checkouts ·'} after />
              {page.install_root}
            </small>
            {/* Named because removing a plugin keeps its data, and someone
              looking for their room history should not have to guess. */}
            <small>
              <Tr text={'Plugin data ·'} after />
              {page.data_root}
            </small>
          </>
        ) : null}
      </ControlSection>
    </ControlPage>
  )
}

const SKILL_STORE_BATCH = 12

function SkillsPanel(): React.JSX.Element {
  const [store, setStore] = useState<StoreSkill[]>([])
  const [sources, setSources] = useState<string[]>([])
  const [filter, setFilter] = useState('')
  const [skillStoreTab, setSkillStoreTab] = useState('installed')
  const [skillStoreLimit, setSkillStoreLimit] = useState(SKILL_STORE_BATCH)
  const [review, setReview] = useState<SkillReview | null>(null)
  const [proposal, setProposal] = useState<SkillProposal | null>(null)
  const [installed, setInstalled] = useState<SkillsPage | null>(null)
  const [busy, setBusy] = useState('')
  const [loaded, setLoaded] = useState(false)
  const [storeFailed, setStoreFailed] = useState(false)

  const load = useCallback(async (): Promise<void> => {
    const page = await window.marvi?.getSkillStore()
    // `loaded` regardless. A store fetch that failed and one that has not
    // arrived yet look identical to the code that draws the spinner, and the
    // page spun forever: nine repositories and 488 frontmatter requests took
    // 114 seconds against an IPC call that gives up at sixty, so it could
    // never succeed and never stopped saying "Loading".
    setStore(page?.skills ?? [])
    setSources(page?.sources ?? [])
    setStoreFailed(!page)
    setLoaded(true)
    setInstalled((await window.marvi?.getInstalledSkills()) ?? null)
  }, [])

  useEffect(() => {
    let disposed = false
    // Two loads, not one. What is installed is on this disk and answers
    // immediately; the store reaches nine GitHub repositories. Waiting for the
    // second before showing the first meant the page showed nothing at all for
    // as long as the network took.
    void (async () => {
      const mine = await window.marvi?.getInstalledSkills()
      if (!disposed) setInstalled(mine ?? null)
    })()
    void (async () => {
      const page = await window.marvi?.getSkillStore()
      if (disposed) return
      setStore(page?.skills ?? [])
      setSources(page?.sources ?? [])
      setStoreFailed(!page)
      setLoaded(true)
    })()
    return () => {
      disposed = true
    }
  }, [])

  // A proposal arrives from a conversation happening somewhere else, so this
  // page has to keep asking rather than read once when it opened.
  useEffect(() => {
    let disposed = false
    const look = async (): Promise<void> => {
      const found = await window.marvi?.getSkillProposal()
      if (!disposed) setProposal(found ?? null)
    }
    void look()
    const timer = setInterval(() => void look(), 10_000)
    return () => {
      disposed = true
      clearInterval(timer)
    }
  }, [])

  const settle = async (accept: boolean): Promise<void> => {
    setBusy('proposal')
    try {
      await window.marvi?.settleSkillProposal(accept)
      setProposal(null)
      if (accept) await load()
    } finally {
      setBusy('')
    }
  }

  const open = async (skill: StoreSkill): Promise<void> => {
    setBusy(skill.name)
    try {
      const reviewed = await window.marvi?.reviewSkill(skill.repo, skill.path)
      setReview(reviewed?.ok ? reviewed : null)
    } finally {
      setBusy('')
    }
  }

  const confirm = async (): Promise<void> => {
    if (!review?.staged) return
    setBusy('installing')
    try {
      await window.marvi?.installSkill(review.staged)
      setReview(null)
      await load()
    } finally {
      setBusy('')
    }
  }

  const remove = async (name: string): Promise<void> => {
    setBusy(name)
    try {
      await window.marvi?.removeSkill(name)
      await load()
    } finally {
      setBusy('')
    }
  }

  const storeSources = skillStoreSources(store, sources)
  const shown = filterStoreSkills(
    skillStoreTab === 'installed' ? [] : store.filter((skill) => skill.repo === skillStoreTab),
    filter
  )
  const shownInstalled = filterInstalledSkills(installed?.skills ?? [], filter)
  const visibleStoreSkills = shown.slice(0, skillStoreLimit)
  const activeSkills = installed?.skills.filter((skill) => skill.applies).length ?? 0
  const pinnedSkills = installed?.skills.filter((skill) => skill.usage.pinned).length ?? 0

  return (
    <ControlPage
      className="capabilities-page"
      description={t('Instructions that teach Marvi how to complete specific work.')}
      title={t('Skills')}
    >
      <div className="capability-overview" aria-label={t('Skills summary')}>
        <div>
          <span>
            <Tr text={'Installed'} />
          </span>
          <strong>{installed?.skills.length ?? 0}</strong>
        </div>
        <div>
          <span>
            <Tr text={'Available here'} />
          </span>
          <strong>{activeSkills}</strong>
        </div>
        <div>
          <span>
            <Tr text={'Kept active'} />
          </span>
          <strong>{pinnedSkills}</strong>
        </div>
        <div>
          <span>
            <Tr text={'Catalog'} />
          </span>
          <strong>{store.length}</strong>
        </div>
      </div>
      <div className="capability-store-tabs" role="tablist" aria-label={t('Skill stores')}>
        <button
          aria-selected={skillStoreTab === 'installed'}
          className="capability-store-tab"
          onClick={() => {
            setSkillStoreTab('installed')
            setSkillStoreLimit(SKILL_STORE_BATCH)
            setReview(null)
          }}
          role="tab"
          type="button"
        >
          <BookOpen aria-hidden="true" size={14} />
          <span>
            <strong>
              <Tr text={'Installed'} />
            </strong>
            <small>
              {installed?.skills.length ?? 0} <Tr text={'local'} before />
            </small>
          </span>
        </button>
        {storeSources.map((source, index) => (
          <button
            aria-selected={skillStoreTab === source}
            className="capability-store-tab"
            key={source}
            onClick={() => {
              setSkillStoreTab(source)
              setSkillStoreLimit(SKILL_STORE_BATCH)
              setReview(null)
            }}
            role="tab"
            type="button"
          >
            <PackageCheck aria-hidden="true" size={14} />
            <span>
              <strong>{source.split('/').at(-1) || source}</strong>
              <small>
                {source.split('/').slice(0, -1).join('/') ||
                  `Store ${String(index + 1).padStart(2, '0')}`}
              </small>
            </span>
          </button>
        ))}
      </div>
      <div className="capability-toolbar capability-toolbar-wide">
        <input
          aria-label={t('Search skills')}
          className="capability-search"
          type="search"
          placeholder={
            skillStoreTab === 'installed'
              ? 'Search installed skills…'
              : `Search ${skillStoreTab.split('/').at(-1) || 'store'}…`
          }
          value={filter}
          onChange={(event) => {
            setFilter(event.target.value)
            setSkillStoreLimit(SKILL_STORE_BATCH)
          }}
        />
        <span className="capability-source-count">
          {skillStoreTab === 'installed' ? 'LOCAL LIBRARY' : skillStoreTab}
        </span>
      </div>
      {proposal ? (
        <ControlSection icon={Wrench} title={t('Learned from a conversation')}>
          <div className="skill-review">
            <div className="panel-label">{proposal.name}</div>
            <p>{proposal.description || proposal.why}</p>
            <small className="provider-cooldown">
              {proposal.act === 'patch'
                ? 'This replaces the skill of that name, in full.'
                : 'A new skill. Nothing is written until you accept it.'}
            </small>
            {proposal.why ? (
              <small>
                <Tr text={'Because ·'} after />
                {proposal.why}
              </small>
            ) : null}
            <pre className="service-output skill-body">{proposal.body}</pre>
            <div className="provider-actions">
              <button
                className="phase active"
                type="button"
                disabled={busy === 'proposal'}
                onClick={() => void settle(true)}
              >
                {proposal.act === 'patch' ? 'Replace' : 'Add skill'}
              </button>
              <button
                className="phase"
                type="button"
                disabled={busy === 'proposal'}
                onClick={() => void settle(false)}
              >
                <Tr text={'Discard'} />
              </button>
            </div>
          </div>
        </ControlSection>
      ) : null}
      {skillStoreTab === 'installed' && installed && installed.skills.length > 0 ? (
        <ControlSection
          action={
            <ControlPill tone="ready">
              {shownInstalled.length} <Tr text={'shown'} before />
            </ControlPill>
          }
          description={t('Installed instructions and whether they can run in this environment.')}
          icon={BookOpen}
          title={t('Installed skills')}
        >
          <div className="capability-card-grid">
            {shownInstalled.map((skill) => (
              <article
                className={`capability-card skill-card${!skill.applies ? ' is-unavailable' : ''}`}
                key={skill.name}
              >
                <header className="capability-card-head">
                  <span className="capability-card-mark" aria-hidden="true">
                    <BookOpen size={15} />
                  </span>
                  <div>
                    <strong>{skill.name}</strong>
                    <span>{skill.source}</span>
                  </div>
                  <ControlPill
                    tone={!skill.applies ? 'warning' : skill.usage.pinned ? 'accent' : 'ready'}
                  >
                    {!skill.applies
                      ? 'Unavailable'
                      : skill.usage.pinned
                        ? 'Pinned'
                        : skill.usage.state}
                  </ControlPill>
                </header>
                <p>{skill.description}</p>
                <div className="capability-card-meta">
                  <span>
                    {skill.usage.uses === 0
                      ? 'Never used'
                      : `${skill.usage.uses} use${skill.usage.uses === 1 ? '' : 's'}`}
                  </span>
                  {skill.usage.lastUsed ? <span>{skill.usage.lastUsed.slice(0, 10)}</span> : null}
                  {skill.usage.mine ? (
                    <span>
                      <Tr text={'Local'} />
                    </span>
                  ) : null}
                  {!skill.applies && skill.platforms.length > 0 ? (
                    <span>{skill.platforms.join(', ')}</span>
                  ) : null}
                  {!skill.applies && skill.requires.length > 0 ? (
                    <span>
                      <Tr text={'Needs'} after />
                      {skill.requires.join(', ')}
                    </span>
                  ) : null}
                </div>
                {skill.usage.mine ? (
                  <footer className="capability-card-actions">
                    <button
                      className="phase"
                      type="button"
                      disabled={!!busy}
                      onClick={() => {
                        setBusy(skill.name)
                        void window.marvi
                          ?.pinSkill(skill.name, !skill.usage.pinned)
                          .then(() => load())
                          .finally(() => setBusy(''))
                      }}
                    >
                      {skill.usage.pinned ? 'Unpin' : 'Keep active'}
                    </button>
                    <button
                      className="phase"
                      type="button"
                      disabled={!!busy}
                      onClick={() => {
                        setBusy(skill.name)
                        void window.marvi
                          ?.archiveSkill(skill.name)
                          .then(() => load())
                          .finally(() => setBusy(''))
                      }}
                    >
                      <Tr text={'Archive'} />
                    </button>
                  </footer>
                ) : null}
              </article>
            ))}
          </div>
          {installed.archived.length > 0 ? (
            <div className="capability-archive-row">
              <ArchiveRestore aria-hidden="true" size={15} />
              <div>
                <strong>
                  <Tr text={'Archived'} />
                </strong>
                <span>
                  <Tr text={'Stored safely and excluded from active context.'} />
                </span>
              </div>
              <div className="provider-actions">
                {installed.archived.slice(0, 4).map((name) => (
                  <button
                    className="phase"
                    key={name}
                    type="button"
                    disabled={!!busy}
                    onClick={() => {
                      setBusy(name)
                      void window.marvi
                        ?.restoreSkill(name)
                        .then(() => load())
                        .finally(() => setBusy(''))
                    }}
                  >
                    {name}
                  </button>
                ))}
              </div>
            </div>
          ) : null}
        </ControlSection>
      ) : null}
      {skillStoreTab !== 'installed' ? (
        <ControlSection
          action={
            <ControlPill>
              {shown.length} <Tr text={'available'} before />
            </ControlPill>
          }
          className="capability-store-section"
          description={`Configured source · ${skillStoreTab}`}
          icon={PackageCheck}
          title={skillStoreTab.split('/').at(-1) || 'Skill store'}
        >
          <div className="capability-store-banner">
            <div>
              <span>
                <Tr text={'SKILL STORE'} />
              </span>
              <strong>{skillStoreTab}</strong>
              <p>
                <Tr
                  text={'Review complete instructions and requested tools before adding a skill.'}
                />
              </p>
            </div>
            <span className="capability-store-number">
              {String(storeSources.indexOf(skillStoreTab) + 1).padStart(2, '0')}
            </span>
          </div>
          {/* The review sheet: instructions in full, warnings, then the button. */}
          {review ? (
            <div className="skill-review">
              <div className="panel-label">{review.skill.name}</div>
              <p>{review.skill.description}</p>
              {review.warnings.map((warning) => (
                <small className="provider-cooldown" key={warning}>
                  {warning}
                </small>
              ))}
              {review.tools?.still_sensitive?.length ? (
                <small className="provider-cooldown">
                  <Tr text={'It names sensitive tools ('} />
                  {review.tools.still_sensitive.join(', ')}
                  <Tr text={'). Those still ask you every time.'} after />
                </small>
              ) : null}
              {/* Read before Marvi reads it. The body used to be shown with an
                Install button under it, and "you were shown it" is not a
                control — nobody reads five hundred lines before clicking. */}
              {review.scan && review.scan.findings.length > 0 ? (
                <div className="skill-scan">
                  <div className="panel-label">
                    {review.scan.blocked ? 'Not recommended' : 'Worth knowing'} —{' '}
                    {review.scan.reason}
                  </div>
                  {review.scan.findings.map((finding) => (
                    <small
                      className={finding.severity === 'danger' ? 'provider-cooldown' : ''}
                      key={finding.rule}
                    >
                      <strong>{finding.rule.replace(/-/g, ' ')}</strong> · {finding.why}
                      <br />
                      <code>{finding.quote}</code>
                    </small>
                  ))}
                </div>
              ) : null}
              <pre className="service-output skill-body">{review.instructions}</pre>
              <div className="provider-actions">
                <button
                  className={review.scan?.blocked ? 'phase danger' : 'phase active'}
                  type="button"
                  disabled={busy === 'installing'}
                  onClick={() => void confirm()}
                >
                  {busy === 'installing'
                    ? 'Installing'
                    : review.scan?.blocked
                      ? 'Install anyway'
                      : 'Install'}
                </button>
                <button className="phase" type="button" onClick={() => setReview(null)}>
                  <Tr text={'Cancel'} />
                </button>
              </div>
            </div>
          ) : null}

          {!loaded ? (
            <ProcessingCard
              compact
              detail="Reading the configured sources. The first time takes a few seconds; after that it is cached."
              title={t('Loading skill store')}
            />
          ) : storeFailed ? (
            <ControlRow
              action={
                <ControlButton
                  onClick={() => {
                    setLoaded(false)
                    void load()
                  }}
                >
                  <Tr text={'Try again'} />
                </ControlButton>
              }
              description={t(
                'The configured sources could not be reached. Everything already installed is above and still works.'
              )}
              icon={ShieldAlert}
              title={t('Could not reach the skill store')}
            />
          ) : store.length === 0 ? (
            <ControlEmpty
              description={t('Add a skill source to populate this catalog.')}
              title={t('No skills available')}
            />
          ) : shown.length === 0 ? (
            <ControlEmpty
              description={t('Try another search, or choose a different store tab.')}
              title={t('No matching skills')}
            />
          ) : (
            <>
              <div className="capability-card-grid capability-store-grid">
                {visibleStoreSkills.map((skill, index) => (
                  <article
                    className={`capability-card catalog-card capability-store-card${index === 0 ? ' is-featured' : ''}`}
                    key={`${skill.repo}/${skill.name}`}
                  >
                    <header className="capability-card-head">
                      <span className="capability-card-mark" aria-hidden="true">
                        <span>{String(index + 1).padStart(2, '0')}</span>
                      </span>
                      <div>
                        <strong>{skill.name}</strong>
                        <span>{skill.source}</span>
                      </div>
                      {skill.installed ? (
                        <ControlPill tone="ready">
                          <Tr text={'Installed'} />
                        </ControlPill>
                      ) : null}
                    </header>
                    <p>{skill.description}</p>
                    <div className="capability-card-meta">
                      <TechnicalText className="skill-path" title={skill.path}>{skill.path}</TechnicalText>
                      <span>{skill.source}</span>
                    </div>
                    <footer className="capability-card-actions">
                      {skill.installed ? (
                        <button
                          className="phase danger"
                          type="button"
                          disabled={!!busy}
                          onClick={() => void remove(skill.name)}
                        >
                          <Tr text={'Remove'} />
                        </button>
                      ) : (
                        <button
                          className="phase"
                          type="button"
                          disabled={!!busy}
                          onClick={() => void open(skill)}
                        >
                          {busy === skill.name ? 'Fetching' : 'Review and install'}
                        </button>
                      )}
                    </footer>
                  </article>
                ))}
              </div>
              <div className="capability-load-row">
                <span>
                  <Tr text={'Showing'} after />
                  {visibleStoreSkills.length} <Tr text={'of'} before after />
                  {shown.length}
                </span>
                {visibleStoreSkills.length < shown.length ? (
                  <button
                    className="phase"
                    onClick={() => setSkillStoreLimit((value) => value + SKILL_STORE_BATCH)}
                    type="button"
                  >
                    <Tr text={'Load'} after />
                    {Math.min(SKILL_STORE_BATCH, shown.length - visibleStoreSkills.length)}{' '}
                    <Tr text={'more'} after />
                  </button>
                ) : (
                  <span>
                    <Tr text={'End of store'} />
                  </span>
                )}
              </div>
            </>
          )}
        </ControlSection>
      ) : null}
    </ControlPage>
  )
}

function PagePanel({ page }: { page: Page }): React.JSX.Element {
  // The fallback for a sidebar page with no purpose-built surface yet.
  const descriptions: Record<Page, string> = {
    Overview: '',
    Voice: '',
    Chat: '',
    Room: '',
    Activity: 'Local event and tool history.',
    Meetings: '',
    Cronjobs: '',
    Workflows: '',
    Resources: '',
    DMN: "Marvi's identity and your standing preferences.",
    Graph: 'What Marvi knows, and how it connects.',
    Mind: 'Autonomous decisions and initiative controls.',
    Vision: 'Local presence and gesture processing from the room camera.',
    // Unreachable: Skills/Connectors/MCP/Plugins each render their own
    // purpose-built panel above. Kept so this Record stays exhaustive over
    // every sidebar Page without an `as` cast standing in for a real check.
    Skills: '',
    Connectors: '',
    Channels: '',
    MCP: '',
    Plugins: ''
  }

  return (
    <ControlPage description={descriptions[page]} title={page}>
      <ControlEmpty
        description={t('This module has no controls to show yet.')}
        icon={Sparkles}
        title={t('Nothing here yet')}
      />
    </ControlPage>
  )
}

function BrandIcon({ className = '' }: { className?: string }): React.JSX.Element {
  return <img alt={t('Marvi OS')} className={`brand-icon ${className}`} src={appIcon} />
}

/**
 * Everything you configure, in one overlay.
 *
 * Deliberately plain: no background video, no bordered panels stacked inside
 * bordered panels. Settings is a place you go to read a value and change it,
 * and the reported problem with the old pages was text sitting directly on a
 * moving image.
 */
function SettingsShell({
  page,
  runtime,
  version,
  onNavigate,
  onHotkeys,
  onClose
}: {
  page: SettingsPage
  runtime: RuntimeStatus
  version: string
  onNavigate: (next: SettingsPage) => void
  onHotkeys: () => void
  onClose: () => void
}): React.JSX.Element {
  const interfaceLocale = useStore($interfaceLocale)
  const voiceOpen = (SETTINGS_VOICE_PAGES as readonly string[]).includes(page)
  const appearanceOpen = (SETTINGS_APPEARANCE_PAGES as readonly string[]).includes(page)

  useEffect(() => {
    const escape = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', escape)
    return () => window.removeEventListener('keydown', escape)
  }, [onClose])

  return (
    <div
      className="settings-shell"
      data-shell-context="settings"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
      role="presentation"
    >
      <div
        aria-label={t('Settings', interfaceLocale)}
        aria-modal="true"
        className="settings-frame"
        role="dialog"
      >
        <UiTooltip label={t('Close settings', interfaceLocale)} side="left">
          <button
            aria-label={t('Close settings', interfaceLocale)}
            className="settings-close"
            onClick={onClose}
            type="button"
          >
            <AbstractIcon name="close" size={14} />
          </button>
        </UiTooltip>
        <nav className="settings-rail" aria-label={t('Settings sections', interfaceLocale)}>
          {SETTINGS_GROUPS.map((group, index) => (
            <div
              className={group.gapBefore ? 'settings-group has-gap' : 'settings-group'}
              key={index}
            >
              {group.items.map((item) =>
                item === 'Voice' ? (
                  <div className="settings-nav-family" key={item}>
                    <button
                      aria-expanded={voiceOpen}
                      className={voiceOpen ? 'settings-link active' : 'settings-link'}
                      onClick={() => onNavigate(voiceOpen ? page : 'Speech recognition')}
                      type="button"
                    >
                      <AbstractIcon name={SETTINGS_ICONS[item]} size={16} />
                      <span>{t('Voice', interfaceLocale)}</span>
                      <span aria-hidden="true" className="settings-nav-chevron">
                        {voiceOpen ? '−' : '+'}
                      </span>
                    </button>
                    {voiceOpen ? (
                      <div className="settings-subnav">
                        {SETTINGS_VOICE_PAGES.map((voicePage) => (
                          <button
                            aria-current={page === voicePage ? 'page' : undefined}
                            className={
                              page === voicePage
                                ? 'settings-link settings-sublink active'
                                : 'settings-link settings-sublink'
                            }
                            key={voicePage}
                            onClick={() => onNavigate(voicePage)}
                            type="button"
                          >
                            <AbstractIcon name={SETTINGS_ICONS[voicePage]} size={16} />
                            <span>{t(voicePage, interfaceLocale)}</span>
                          </button>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : item === 'Appearance' ? (
                  <div className="settings-nav-family" key={item}>
                    <button
                      aria-expanded={appearanceOpen}
                      className={appearanceOpen ? 'settings-link active' : 'settings-link'}
                      onClick={() => onNavigate(appearanceOpen ? page : 'Themes')}
                      type="button"
                    >
                      <AbstractIcon name={SETTINGS_ICONS[item]} size={16} />
                      <span>{t('Appearance', interfaceLocale)}</span>
                      <span aria-hidden="true" className="settings-nav-chevron">
                        {appearanceOpen ? '−' : '+'}
                      </span>
                    </button>
                    {appearanceOpen ? (
                      <div className="settings-subnav">
                        {SETTINGS_APPEARANCE_PAGES.map((appearancePage) => (
                          <button
                            aria-current={page === appearancePage ? 'page' : undefined}
                            className={
                              page === appearancePage
                                ? 'settings-link settings-sublink active'
                                : 'settings-link settings-sublink'
                            }
                            key={appearancePage}
                            onClick={() => onNavigate(appearancePage)}
                            type="button"
                          >
                            <AbstractIcon name={SETTINGS_ICONS[appearancePage]} size={16} />
                            <span>{t(appearancePage, interfaceLocale)}</span>
                          </button>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <button
                    aria-current={page === item ? 'page' : undefined}
                    className={page === item ? 'settings-link active' : 'settings-link'}
                    key={item}
                    onClick={() => onNavigate(item)}
                    type="button"
                  >
                    <AbstractIcon name={SETTINGS_ICONS[item]} size={16} />
                    <span>{t(item, interfaceLocale)}</span>
                  </button>
                )
              )}
            </div>
          ))}
        </nav>

        <div className="settings-content">
          <div className="settings-scroll">
            {page === 'Providers' ? (
              <ProvidersPanel />
            ) : page === 'Models' ? (
              <ModelsPanel />
            ) : page === 'Usage' ? (
              <UsagePanel />
            ) : page === 'Plugins' ? (
              <PluginsPanel />
            ) : page === 'Speech recognition' ? (
              <SpeechRecognitionPanel />
            ) : page === 'Voice synthesis' ? (
              <VoiceSynthesisPanel />
            ) : page === 'Wake word' ? (
              <WakeWordPanel />
            ) : page === 'Context and Mind' ? (
              <ContextSettings />
            ) : page === 'Memory' ? (
              <MemorySettingsPanel />
            ) : page === 'Tools' ? (
              <ToolsPanel runtime={runtime} />
            ) : page === 'Themes' ? (
              <AppearancePanel section="themes" />
            ) : page === 'Fonts' ? (
              <AppearancePanel section="fonts" />
            ) : page === 'Window' ? (
              <AppearancePanel section="window" />
            ) : page === 'Dynamic Island' ? (
              <AppearancePanel section="island" />
            ) : page === 'Desktop companion' ? (
              <AppearancePanel section="companion" />
            ) : page === 'Preferences' ? (
              <PreferencesPanel onHotkeys={onHotkeys} runtime={runtime} />
            ) : (
              <AboutPanel fallbackVersion={version} runtime={runtime} />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function SpeechRecognitionPanel(): React.JSX.Element {
  return (
    <ControlPage
      className="settings-page"
      description={t('Configure speech-to-text accuracy and where local recognition runs.')}
      title={t('Speech recognition')}
    >
      <ControlSection icon={Languages} title={t('Language')}>
        <UnderstandRow />
      </ControlSection>
      <ControlSection icon={Mic} title={t('Speech to text · STT')}>
        <div>
          <p>
            <Tr
              text={
                'How far ahead the recogniser listens before committing a word. Longer is more accurate and lags further behind you; it does not delay the answer, because the last of what you said is flushed the moment you stop.'
              }
            />
          </p>
        </div>
        <RecognitionSettings />
      </ControlSection>
    </ControlPage>
  )
}

function VoiceSynthesisPanel(): React.JSX.Element {
  return (
    <ControlPage
      className="settings-page"
      description={t('Choose the voice Marvi uses when turning responses into speech.')}
      title={t('Voice synthesis')}
    >
      <ControlSection icon={Languages} title={t('Language')}>
        <SpeakRow />
      </ControlSection>
      <ControlSection icon={Waves} title={t('Text to speech · TTS')}>
        <div>
          <p>
            <Tr
              text={
                'The voice Marvi speaks in. This choice is also available beside the Voice orb.'
              }
            />
          </p>
        </div>
        <VoicePicker />
      </ControlSection>
      <ControlSection icon={Radio} title={t('Announcer')}>
        <div>
          <p>
            <Tr
              text={
                'The voice Marvi speaks in when she starts the conversation — a reminder, something she noticed, or Read Aloud in chat. It runs cold on the processor rather than holding the graphics card, so it is a separate voice from the one in a call. Clone your own recording here and the two can match.'
              }
            />
          </p>
        </div>
        <AnnouncerVoice />
      </ControlSection>
      <ControlSection icon={Mic} title={t('Voice cloning')}>
        <div>
          <p>
            <Tr
              text={
                'Two of the three engines have no fixed voice bank — they speak in whatever voice you record for them. CuteTTS has exactly one reference recording and nothing else, so a recording here is the only way it gets another voice.'
              }
            />
          </p>
        </div>
        <VoiceCloning />
      </ControlSection>
    </ControlPage>
  )
}

/**
 * Teaching an engine a voice from a recording.
 *
 * Its own section rather than a button inside the voice picker, because it is
 * a different kind of act: picking a voice is instant and reversible, and this
 * writes a file and adds an entry that then shows up in the picker for good.
 *
 * The engine is chosen here and not inherited from the picker above. Kokoro
 * cannot clone at all, and a clone belongs to the engine that made it — the
 * same recording through CuteTTS and through VoXtream is two different voices,
 * so "clone for the engine you happen to be using" would be a quiet way to
 * make a voice that vanishes when you switch.
 */
/**
 * Which voice Marvi announces in, and cloning one for her.
 *
 * Separate from the conversational voice picker because the announcer is a
 * separate engine: PocketTTS, on the processor, loaded per announcement and
 * deliberately never kept warm. That split is a real cost — proactive Marvi
 * and conversational Marvi sound like different people — and cloning is what
 * closes it without keeping a second model resident.
 */
function AnnouncerVoice(): React.JSX.Element {
  const [page, setPage] = useState<AnnouncerVoices | null>(null)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')

  const reload = async (): Promise<void> => {
    setPage((await window.marvi?.getAnnouncerVoices()) ?? null)
  }

  useEffect(() => {
    let gone = false
    void (async () => {
      const next = await window.marvi?.getAnnouncerVoices()
      if (!gone) setPage(next ?? null)
    })()
    return () => {
      gone = true
    }
  }, [])

  const record = async (): Promise<void> => {
    if (!page || !name.trim() || busy) return
    setBusy(true)
    setProblem('')
    const result = await window.marvi?.addVoiceClone(page.engine, name.trim())
    setBusy(false)
    // An empty detail is the file dialog being cancelled, which is not a
    // failure and should not be reported as one.
    if (!result?.ok) {
      if (result?.detail) setProblem(result.detail)
      return
    }
    setName('')
    await reload()
  }

  return (
    <>
      <ControlRow
        action={
          <Picker
            options={(page?.voices ?? []).map((voice) => ({
              value: voice.id,
              label: voice.name,
              detail: voice.cloned ? 'Recorded here' : 'Built in',
              hint: voice.cloned ? 'CLONED' : undefined
            }))}
            value={page?.selected ?? ''}
            onChange={(next) => {
              if (!page) return
              setPage({ ...page, selected: next })
              void window.marvi?.setProviderSettings({ [page.setting]: next })
            }}
            placeholder={t('Alba')}
            searchPlaceholder="Search announcer voices…"
          />
        }
        description={t('Used for reminders, things Marvi noticed, and Read Aloud.')}
        title={t('Announcer voice')}
      />
      {page && !page.canClone ? (
        <span className="construction">{page.detail.toUpperCase()}</span>
      ) : (
        <ControlRow
          action={
            <div className="voice-choice">
              <input
                className="control-input"
                onChange={(event) => setName(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') void record()
                }}
                placeholder={t('Name this voice')}
                value={name}
              />
              <button
                className="control-button"
                disabled={!name.trim() || busy}
                onClick={() => void record()}
                type="button"
              >
                {busy ? 'ADDING…' : 'CHOOSE A RECORDING'}
              </button>
            </div>
          }
          description={
            page
              ? `A WAV of one person speaking, ${page.shortestSeconds ?? 1}–${page.longestSeconds ?? 60} seconds.`
              : 'A WAV of one person speaking.'
          }
          title={t('Clone a voice for her')}
        />
      )}
      {problem ? <span className="construction">{problem.toUpperCase()}</span> : null}
      {(page?.voices ?? [])
        .filter((voice) => voice.cloned)
        .map((voice) => (
          <ControlRow
            action={
              <button
                className="control-button"
                onClick={() => {
                  void window.marvi
                    ?.removeVoiceClone(page?.engine ?? 'pocket', voice.id)
                    .then(() => reload())
                }}
                type="button"
              >
                <Tr text={'DELETE'} />
              </button>
            }
            description={`${voice.seconds?.toFixed(1) ?? '?'}s · ${voice.id}`}
            key={voice.id}
            title={voice.name}
          />
        ))}
    </>
  )
}

function VoiceCloning(): React.JSX.Element {
  const [page, setPage] = useState<VoiceClonePage | null>(null)
  const [engine, setEngine] = useState('')
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')

  const reload = async (): Promise<void> => {
    const next = await window.marvi?.getVoiceClones()
    setPage(next ?? null)
    if (next && !engine) setEngine(next.engines[0] ?? '')
  }

  useEffect(() => {
    // Loaded once; every later refresh follows an action taken here. The
    // `gone` guard is the pattern the other panels use -- a settings page can
    // be navigated away from while the Gateway is still answering.
    let gone = false
    void (async () => {
      const next = await window.marvi?.getVoiceClones()
      if (gone) return
      setPage(next ?? null)
      setEngine((current) => current || (next?.engines[0] ?? ''))
    })()
    return () => {
      gone = true
    }
  }, [])

  if (page && page.engines.length === 0) {
    return (
      <span className="construction">
        <Tr text={'NO INSTALLED ENGINE CAN SPEAK IN A RECORDED VOICE.'} />
      </span>
    )
  }

  const record = async (): Promise<void> => {
    if (!engine || !name.trim() || busy) return
    setBusy(true)
    setProblem('')
    const result = await window.marvi?.addVoiceClone(engine, name.trim())
    setBusy(false)
    // An empty detail is the file dialog being cancelled, which is not a
    // failure and should not be reported as one.
    if (!result?.ok) {
      if (result?.detail) setProblem(result.detail)
      return
    }
    setName('')
    await reload()
  }

  return (
    <>
      <ControlRow
        action={
          <Picker
            options={(page?.engines ?? []).map((id) => ({
              value: id,
              label: id === 'cutetts-distill' ? 'CuteTTS Distill 0.23B' : 'VoXtream2 0.5B',
              detail:
                id === 'cutetts-distill'
                  ? 'No voice bank of its own — a recording is the only way to add one'
                  : 'Twelve built-in voices, and speaks in a recorded one too'
            }))}
            value={engine}
            onChange={setEngine}
            placeholder={t('Choose an engine')}
          />
        }
        description={t(
          "A cloned voice belongs to the engine that made it and appears in that engine's voice list."
        )}
        title={t('Engine')}
      />
      <ControlRow
        action={
          <div className="voice-choice">
            <input
              className="control-input"
              onChange={(event) => setName(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter') void record()
              }}
              placeholder={t('Name this voice')}
              value={name}
            />
            <button
              className="control-button"
              disabled={!engine || !name.trim() || busy}
              onClick={() => void record()}
              type="button"
            >
              {busy ? 'ADDING…' : 'CHOOSE A RECORDING'}
            </button>
          </div>
        }
        description={
          page
            ? `A WAV of one person speaking, ${page.shortestSeconds}–${page.longestSeconds} seconds. Five to ten seconds of ordinary speech works best.`
            : 'A WAV of one person speaking.'
        }
        title={t('Add a voice')}
      />
      {problem ? <span className="construction">{problem.toUpperCase()}</span> : null}
      {(page?.clones ?? []).map((clone) => (
        <ControlRow
          action={
            <button
              className="control-button"
              onClick={() => {
                void window.marvi?.removeVoiceClone(clone.engine, clone.id).then(() => reload())
              }}
              type="button"
            >
              <Tr text={'DELETE'} />
            </button>
          }
          description={`${clone.engine} · ${clone.seconds.toFixed(1)}s · ${clone.id}`}
          key={`${clone.engine}/${clone.id}`}
          title={clone.name}
        />
      ))}
    </>
  )
}

function WakeWordPanel(): React.JSX.Element {
  // Local rather than read off the wake status itself: the listener answering
  // is not the same thing as the request having gone out, and a state that
  // never advances if the Gateway hangs is a spinner that never stops.
  const [refreshing, setRefreshing] = useState(false)

  return (
    <ControlPage
      className="settings-page"
      description={t('Set the local phrase that starts a hands-free voice session.')}
      title={t('Wake word')}
    >
      <ControlSection
        action={
          <UiTooltip label={t('Ask the Gateway for the wake word status again')}>
            <ControlButton
              disabled={refreshing}
              onClick={() => {
                setRefreshing(true)
                // Every WakeStatusItem and WakeIndicator mounted right now
                // shares this feed and is told the same answer -- one request
                // for the button that happened to be clicked, not one per
                // subscriber.
                void refresh('voice/wake').finally(() => setRefreshing(false))
              }}
            >
              <RefreshCw aria-hidden="true" className={refreshing ? 'is-spinning' : ''} />
              {refreshing ? 'Refreshing' : 'Refresh'}
            </ControlButton>
          </UiTooltip>
        }
        icon={Radio}
        title={t('Wake word')}
      >
        <div>
          <p>
            <Tr text="A small process starts at login and waits for her name. Saying “Marvi” joins hands-free, like pressing Join, and opens Marvi if she is closed." />
          </p>
        </div>
        <WakeSettings />
      </ControlSection>
    </ControlPage>
  )
}

/**
 * How Marvi listens: which recogniser, how far ahead, and on what.
 *
 * The engine row is new. Two recognisers have been selectable by environment
 * variable since the Nemotron adapter landed and neither was offered anywhere,
 * so the accuracy-versus-responsiveness trade could only be taken by somebody
 * who knew the variable's name. The measured numbers ride along in the detail
 * line for the same reason: "more accurate" and "faster" are not a choice
 * anybody can make, and four points of word error against 1.8 seconds is.
 */
/**
 * How soon a word appears on screen, as three measured points rather than one
 * dial.
 *
 * This used to set the lookahead alone, and the lookahead cannot get below
 * two seconds no matter what it is set to: a partial cannot exist before its
 * *chunk* is full, and the chunk was a constant nobody could reach. Measured
 * over 200 voice-agent clips, median first useful partial and the share of
 * turns with no meaning-changing error:
 *
 *     chunk 2.0s  look 2.0s   4,115 ms   71% clean   <- what shipped
 *     chunk 2.0s  look 0.8s   2,913 ms   66% clean
 *     chunk 1.0s  look 0.8s   1,868 ms   58% clean
 *     chunk 0.5s  look 0.8s   1,968 ms   57% clean   <- not offered
 *
 * Half a second is not offered because it is slower *and* worse: below about a
 * second the recogniser spends more time re-reading its context than the
 * smaller chunk saves, so the first word arrives later than at 1.0s for three
 * more points of error. A dial with a setting that is worse in every direction
 * is a trap.
 */
const PACE = [
  {
    value: 'responsive',
    label: 'Responsive',
    detail: 'First words in about 1.9s. More mistakes on screen',
    chunk: '1.0',
    lookahead: '0.8'
  },
  {
    value: 'balanced',
    label: 'Balanced',
    detail: 'About 2.9s',
    chunk: '2.0',
    lookahead: '0.8'
  },
  {
    value: 'accurate',
    label: 'Accurate',
    detail: 'The default. About 4.1s, and the fewest mistakes',
    chunk: '2.0',
    lookahead: '2.0'
  }
]

function RecognitionSettings(): React.JSX.Element {
  const [pace, setPace] = useState('')
  const [device, setDevice] = useState('')
  const recognisers = useStore($recognisers)

  useEffect(() => {
    let gone = false
    void (async () => {
      const page = await window.marvi?.getProviders()
      if (gone) return
      if (!page) return
      const values = (page as unknown as { settings?: Record<string, string> }).settings ?? {}
      // Matched back from the two values, because they are what is stored and
      // a preset that cannot recognise its own settings shows blank.
      const look = values['MARVI_STT_LOOKAHEAD'] ?? '2.0'
      const chunk = values['MARVI_STT_CHUNK'] ?? '2.0'
      setPace(
        PACE.find((option) => option.lookahead === look && option.chunk === chunk)?.value ?? ''
      )
      setDevice(values['MARVI_STT_DEVICE'] ?? 'cpu')
    })()
    return () => {
      gone = true
    }
  }, [])

  const save = (values: Record<string, string>): void => {
    void window.marvi?.setProviderSettings(values)
  }

  return (
    <>
      <ControlRow
        action={<RecogniserPicker />}
        description={
          recognisers?.missing
            ? 'The chosen recogniser is no longer installed; Marvi is listening with the default.'
            : 'Marvi restarts the voice worker after this changes, and unloads the recogniser she was using.'
        }
        title={t('Recogniser')}
      />
      {/* Parakeet only. The chunk and the lookahead are how a non-streaming
          model is made to look streaming; Nemotron feeds 320 ms blocks and
          Kyutai consumes 80 ms Mimi frames, and neither has ever read either
          setting. Offering the dial for them promised a control that did
          nothing. */}
      {(recognisers?.selected ?? 'parakeet-tdt') === 'parakeet-tdt' ? (
        <ControlRow
          action={
            <Picker
              options={PACE}
              value={pace}
              onChange={(next) => {
                const chosen = PACE.find((option) => option.value === next)
                if (!chosen) return
                setPace(next)
                save({ MARVI_STT_LOOKAHEAD: chosen.lookahead, MARVI_STT_CHUNK: chosen.chunk })
              }}
              placeholder={t('Accurate')}
            />
          }
          description={t(
            'How long Marvi waits before putting a word on screen. It does not change how fast she answers — the end of a sentence is flushed the moment you stop.'
          )}
          title={t('Subtitle speed')}
        />
      ) : null}
      <ControlRow
        action={
          <Picker
            options={[
              { value: 'cpu', label: 'Processor', detail: 'Leaves the graphics card to the voice' },
              { value: 'cuda', label: 'Graphics card', detail: 'Faster, shares the card' }
            ]}
            value={device}
            onChange={(next) => {
              setDevice(next)
              save({ MARVI_STT_DEVICE: next })
            }}
            placeholder={t('Processor')}
          />
        }
        description={t('Marvi restarts the voice worker after this changes.')}
        title={t('Inference device')}
      />
    </>
  )
}

/**
 * Where Marvi may read, where she may write, and what is off limits to both.
 *
 * Three settings rather than one, because the honest answer is usually
 * asymmetric: read the whole disk, write only where I said. The blacklist
 * holds over both — including the general setting, which is the only reason
 * the general setting is on offer.
 *
 * The built-in rules are shown and cannot be removed. A deny list with
 * invisible entries in it is one nobody can reason about, and the first time
 * an invisible entry bites it reads as a bug rather than as a rule.
 */
function WorkspacePanel({ embedded = false }: { embedded?: boolean } = {}): React.JSX.Element {
  const [policy, setPolicy] = useState<WorkspacePolicy | null>(null)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState('')

  useEffect(() => {
    let gone = false
    void (async () => {
      const page = await window.marvi?.getWorkspace()
      if (!gone) setPolicy(page ?? null)
    })()
    return () => {
      gone = true
    }
  }, [])

  const apply = async (update: WorkspaceUpdate): Promise<void> => {
    const next = (await window.marvi?.setWorkspace(update)) as
      (WorkspacePolicy & { error?: string }) | null
    if (!next) return setError('Marvi is not answering.')
    // A refusal says why. Showing nothing would read as the switch not working.
    if (typeof next.error === 'string') return setError(next.error)
    setError('')
    setPolicy(next)
  }

  const scopeOptions = (what: 'Reading' | 'Writing'): PickerOption[] => [
    {
      value: 'strict',
      label: 'Workspace only',
      detail: `${what} anywhere else is refused`
    },
    {
      value: 'general',
      label: 'Anywhere on this PC',
      detail: 'Still refused everything on the blacklist'
    }
  ]

  const content = (
    <>
      <ControlSection
        description={t('Where a path without a drive letter means. Marvi works here by default.')}
        icon={FolderOpen}
        title={t('Workspace folder')}
      >
        <ControlRow
          action={
            <button
              className="ghost-button"
              onClick={() => {
                void (async () => {
                  const chosen = await window.marvi?.chooseFolder()
                  if (chosen) void apply({ root: chosen })
                })()
              }}
              type="button"
            >
              <Tr text={'Choose folder'} />
            </button>
          }
          description={
            policy?.root
              ? policy.rootExists
                ? 'Relative paths resolve here, in both modes.'
                : 'This folder is missing. Every file tool refuses until it is set again.'
              : 'Nothing is set, so Marvi has nowhere to work and says so when asked.'
          }
          title={policy?.root || 'No workspace chosen'}
        />
      </ControlSection>

      <ControlSection
        description={t(
          'Asked separately, because the useful answer is usually different for each.'
        )}
        icon={Eye}
        title={t('How far the tools may reach')}
      >
        <ControlRow
          action={
            <Picker
              options={scopeOptions('Reading')}
              value={policy?.readScope ?? 'strict'}
              onChange={(next) => void apply({ read_scope: next })}
              placeholder={t('Workspace only')}
            />
          }
          description={`Used by ${(policy?.tools.read ?? []).join(', ') || 'the reading tools'}.`}
          title={t('Reading')}
        />
        <ControlRow
          action={
            <Picker
              options={scopeOptions('Writing')}
              value={policy?.writeScope ?? 'strict'}
              onChange={(next) => void apply({ write_scope: next })}
              placeholder={t('Workspace only')}
            />
          }
          description={`Used by ${(policy?.tools.write ?? []).join(', ') || 'the writing tools'}.`}
          title={t('Writing')}
        />
      </ControlSection>

      <ControlSection
        description={t(
          'Refused in both modes. A folder covers everything inside it; an entry with a * matches by name anywhere.'
        )}
        icon={ShieldOff}
        title={t('Never touch')}
      >
        <div className="workspace-blacklist">
          {(policy?.blacklist ?? []).map((entry) => (
            <div className="workspace-entry" key={entry}>
              <code>{entry}</code>
              <button
                aria-label={`Remove ${entry}`}
                className="ghost-button"
                onClick={() =>
                  void apply({
                    blacklist: (policy?.blacklist ?? []).filter((item) => item !== entry)
                  })
                }
                type="button"
              >
                <Tr text={'Remove'} />
              </button>
            </div>
          ))}
          {policy && policy.blacklist.length === 0 ? (
            <p className="control-note">
              <Tr text={'Nothing added. The built-in rules below still apply.'} />
            </p>
          ) : null}
          <form
            className="workspace-add"
            onSubmit={(event) => {
              event.preventDefault()
              const entry = adding.trim()
              if (!entry) return
              setAdding('')
              void apply({ blacklist: [...(policy?.blacklist ?? []), entry] })
            }}
          >
            <input
              aria-label={t('Path or pattern to refuse')}
              onChange={(event) => setAdding(event.target.value)}
              placeholder={t('C:\\Users\\me\\Private   or   *.key')}
              value={adding}
            />
            <button className="ghost-button" type="submit">
              <Tr text={'Add'} />
            </button>
          </form>
        </div>
      </ControlSection>

      <ControlSection
        description={t(
          "Environment files, key stores, and Marvi's own settings. Writing to them is always refused — ask her for a key instead and the value never passes through the model."
        )}
        icon={KeyRound}
        title={t('Files with secrets in them')}
      >
        <ControlRow
          action={
            <Picker
              options={[
                {
                  value: 'off',
                  label: 'Refuse',
                  detail: 'She cannot open them at all'
                },
                {
                  value: 'masked',
                  label: 'Names only',
                  detail: 'Which settings exist, never their values'
                },
                {
                  value: 'full',
                  label: 'Values too',
                  detail: 'Keys reach the model that answers you'
                }
              ]}
              value={policy?.secretAccess ?? 'off'}
              onChange={(next) => void apply({ secret_access: next })}
              placeholder={t('Refuse')}
            />
          }
          description={
            '“Is my key set?” and “what is my key?” look like the same question. ' +
            'Names only answers the first without answering the second.'
          }
          title={t('Reading them')}
        />
      </ControlSection>

      <ControlSection
        description={t(
          'These hold whatever the settings say. Reading a credential is governed by the setting above; the rest cannot be lifted at all.'
        )}
        icon={ShieldAlert}
        title={t('Always refused')}
      >
        <div className="workspace-builtin">
          {(policy?.builtin ?? []).map((rule) => (
            <div className="workspace-entry" key={rule.pattern}>
              <code>{rule.pattern}</code>
              <span>
                {rule.why}
                {rule.secret ? ' — reading is a setting' : rule.reading ? '' : ' — writing only'}
              </span>
            </div>
          ))}
        </div>
      </ControlSection>

      {error ? <p className="control-note is-danger">{error}</p> : null}
    </>
  )
  return embedded ? (
    content
  ) : (
    <ControlPage
      className="settings-page"
      description={t('Which folders the file tools may touch, and what is refused to all of them.')}
      title={t('Workspace')}
    >
      {content}
    </ControlPage>
  )
}

/**
 * Which language Marvi listens in, and which she answers in.
 *
 * Shared by the two voice pages because they are two halves of one setting and
 * a copy each is how they drift. The honest part is `enforceable`: only English
 * has a recogniser that cannot produce another language, so every other choice
 * is a preference the multilingual model is free to ignore — and the page says
 * so rather than implying a lock it cannot deliver.
 */
function useLanguage(): {
  policy: LanguagePolicy | null
  apply: (update: LanguageUpdate) => void
} {
  const [policy, setPolicy] = useState<LanguagePolicy | null>(null)

  useEffect(() => {
    let gone = false
    void (async () => {
      const page = await window.marvi?.getLanguage()
      if (!gone) setPolicy(page ?? null)
    })()
    return () => {
      gone = true
    }
  }, [])

  const apply = (update: LanguageUpdate): void => {
    void (async () => {
      const next = await window.marvi?.setLanguage(update)
      if (next) setPolicy(next)
    })()
  }
  return { policy, apply }
}

/** The half of the language setting that belongs to the recogniser. */
function UnderstandRow(): React.JSX.Element {
  const { policy, apply } = useLanguage()
  const understand = policy?.understand ?? 'auto'
  const missing = understand === 'en' && policy !== null && !policy.englishModelInstalled

  return (
    <ControlRow
      action={
        <Picker
          options={(policy?.understandOptions ?? []).map((option) => ({
            value: option.code,
            label: option.name,
            detail: option.locked
              ? option.code === 'auto'
                ? 'Transcribes whatever it hears'
                : 'A different model, which knows no other language'
              : 'A preference — this model decides for itself'
          }))}
          value={understand}
          onChange={(next) => apply({ understand: next })}
          placeholder={t('Any language')}
        />
      }
      description={
        missing
          ? 'The English-only recogniser is not installed, so this is doing nothing yet. Use the Setup terminal button in the sidebar.'
          : understand === 'en'
            ? 'A different model with no other language in its vocabulary. It cannot mishear you into one.'
            : understand === 'auto'
              ? 'She transcribes whatever language she hears, and answers in it unless told otherwise.'
              : 'Parakeet takes no language argument, so this is a preference rather than a lock. Only English has a model that can enforce it.'
      }
      title={t('Language she listens for')}
    />
  )
}

/** The half that belongs to the voice, and to what she writes. */
function SpeakRow(): React.JSX.Element {
  const { policy, apply } = useLanguage()
  const options = policy?.speakOptions ?? []

  return (
    <ControlRow
      action={
        <Picker
          options={options.map((option) => ({ value: option.code, label: option.name }))}
          value={policy?.speak ?? 'en'}
          onChange={(next) => apply({ speak: next })}
          placeholder={t('English')}
        />
      }
      description={
        options.length > 1
          ? 'What she writes and what the voice pronounces. Both, so they cannot disagree.'
          : 'Only languages with an installed voice are offered: one without is read with English phonemes, which is noise rather than an accent.'
      }
      title={t('Language she answers in')}
    />
  )
}

function AppearancePanel({
  section
}: {
  section: 'themes' | 'fonts' | 'window' | 'island' | 'companion'
}): React.JSX.Element {
  const translucency = useStore($translucency)
  const backgroundMode = useStore($backgroundMode)
  const backgroundOpacity = useStore($backgroundOpacity)
  const appearanceStyle = useStore($appearanceStyle)
  const fontFamily = useStore($fontFamily)
  const [displays, setDisplays] = useState<Array<{ id: number; label: string; primary: boolean }>>(
    []
  )
  const [placement, setPlacement] = useState<IslandPlacement>({
    displayId: null,
    alignment: 'center'
  })
  const [petPreferences, setPetPreferences] = useState<PetPreferences>({
    ...DEFAULT_PET_PREFERENCES
  })

  useEffect(() => {
    void window.marvi?.getDisplays().then(setDisplays)
    void window.marvi?.getIslandPlacement().then(setPlacement)
    void window.marvi?.getPetPreferences().then(setPetPreferences)
  }, [])

  const updatePlacement = (next: IslandPlacement): void => {
    setPlacement(next)
    void window.marvi?.setIslandPlacement(next).then(setPlacement)
  }

  const updatePet = (next: PetPreferences): void => {
    setPetPreferences(next)
    void window.marvi?.setPetPreferences(next).then(setPetPreferences)
  }

  const pageCopy = {
    themes: {
      title: 'Themes',
      description: 'Choose the dark surface, contrast, geometry, and accent language.'
    },
    fonts: {
      title: 'Fonts',
      description: 'Choose the typeface used across navigation, settings, chat, and controls.'
    },
    window: {
      title: 'Window',
      description: 'Control desktop translucency and the local animated backdrop.'
    },
    island: {
      title: 'Dynamic Island',
      description: 'Place the compact voice surface on the display where it belongs.'
    },
    companion: {
      title: 'Desktop companion',
      description: 'Choose where the optional companion appears and how large it feels.'
    }
  }[section]

  return (
    <ControlPage
      className="settings-page"
      description={pageCopy.description}
      title={pageCopy.title}
    >
      {section === 'themes' ? (
        <ControlSection icon={Palette} title={t('Dark themes')}>
          <ControlRow
            action={
              <AppearanceChoices
                choices={[
                  {
                    value: 'marvi',
                    title: 'Marvi',
                    detail: 'Monochrome · signal blue',
                    swatches: ['#050505', '#17181a', '#147ec1']
                  },
                  {
                    value: 'anthropic-dark',
                    title: 'Anthropic',
                    detail: 'Warm editorial dark',
                    swatches: ['#171512', '#29251f', '#d97757']
                  },
                  {
                    value: 'claude-code-dark',
                    title: 'Claude Code',
                    detail: 'Compact terminal dark',
                    swatches: ['#151515', '#252522', '#e08a68']
                  },
                  {
                    value: 'midnight',
                    title: 'Midnight',
                    detail: 'Deep navy · cobalt signal',
                    swatches: ['#080d16', '#141d2b', '#4c8dff']
                  },
                  {
                    value: 'forest',
                    title: 'Forest',
                    detail: 'Pine black · sage signal',
                    swatches: ['#0b100d', '#18211b', '#77a784']
                  },
                  {
                    value: 'graphite',
                    title: 'Graphite',
                    detail: 'Neutral carbon · silver blue',
                    swatches: ['#101112', '#222427', '#8ca6b8']
                  }
                ]}
                label={t('Interface style')}
                onChange={(value) => setAppearanceStyle(value as AppearanceStyle)}
                value={appearanceStyle}
              />
            }
            description={t(
              'Changes surfaces, contrast, spacing, and accent treatment. All options stay dark.'
            )}
            title={t('Style')}
          />
        </ControlSection>
      ) : null}

      {section === 'fonts' ? (
        <ControlSection icon={Languages} title={t('Interface type')}>
          <ControlRow
            action={
              <AppearanceChoices
                choices={[
                  {
                    value: 'marvi-mono',
                    title: 'Marvi Mono',
                    detail: 'JetBrains Mono',
                    sample: 'Ag 01'
                  },
                  {
                    value: 'anthropic-sans',
                    title: 'Anthropic Sans',
                    detail: 'Clean and compact',
                    sample: 'Ag 01'
                  },
                  {
                    value: 'anthropic-serif',
                    title: 'Anthropic Serif',
                    detail: 'Editorial and readable',
                    sample: 'Ag 01'
                  },
                  {
                    value: 'instrument-sans',
                    title: 'Instrument Sans',
                    detail: 'Humanist and precise',
                    sample: 'Ag 01'
                  },
                  {
                    value: 'newsreader',
                    title: 'Newsreader',
                    detail: 'Calm long-form serif',
                    sample: 'Ag 01'
                  },
                  {
                    value: 'geist-mono',
                    title: 'Geist Mono',
                    detail: 'Modern technical mono',
                    sample: 'Ag 01'
                  }
                ]}
                label={t('Interface font')}
                onChange={(value) => setFontFamily(value as FontFamily)}
                value={fontFamily}
              />
            }
            description={t(
              'Applies to navigation, settings, chat, and controls while code remains monospaced.'
            )}
            title={t('Font')}
          />
        </ControlSection>
      ) : null}

      {section === 'window' ? (
        <ControlSection icon={Sparkles} title={t('Window and backdrop')}>
          <ControlRow
            action={
              <label className="setting-range">
                <span>{translucency}%</span>
                <input
                  aria-label={t('Window translucency')}
                  max={100}
                  min={0}
                  onChange={(event) => setTranslucency(Number(event.target.value))}
                  type="range"
                  value={translucency}
                />
              </label>
            }
            description={t('Show the desktop through the control center.')}
            title={t('Window translucency')}
          />
          <ControlRow
            action={
              <select
                aria-label={t('Backdrop mode')}
                onChange={(event) => setBackgroundMode(event.target.value as typeof backgroundMode)}
                value={backgroundMode}
              >
                <option value="electricGaze">
                  <Tr text={'Electric gaze'} />
                </option>
                <option value="none">
                  <Tr text={'Off'} />
                </option>
              </select>
            }
            description={t('The animated ASCII backdrop is packaged locally.')}
            title={t('Backdrop')}
          />
          <ControlRow
            action={
              <label className="setting-range">
                <span>{backgroundOpacity}%</span>
                <input
                  aria-label={t('Backdrop opacity')}
                  disabled={backgroundMode !== 'electricGaze'}
                  max={100}
                  min={0}
                  onChange={(event) => setBackgroundOpacity(Number(event.target.value))}
                  type="range"
                  value={backgroundOpacity}
                />
              </label>
            }
            description={t('Adjust how strongly the backdrop appears behind page content.')}
            title={t('Backdrop opacity')}
          />
        </ControlSection>
      ) : null}

      {section === 'island' ? (
        <ControlSection icon={Info} title={t('Dynamic Island placement')}>
          <ControlRow
            action={
              <select
                aria-label={t('Island display')}
                onChange={(event) =>
                  updatePlacement({
                    ...placement,
                    displayId: event.target.value === 'auto' ? null : Number(event.target.value)
                  })
                }
                value={placement.displayId ?? 'auto'}
              >
                <option value="auto">
                  <Tr text={'Auto · current'} />
                </option>
                {displays.map((display) => (
                  <option key={display.id} value={display.id}>
                    {display.label}
                    {display.primary ? ' · primary' : ''}
                  </option>
                ))}
              </select>
            }
            description={t('Auto follows the current Windows display.')}
            title={t('Display')}
          />
          <ControlRow
            action={
              <div className="alignment-buttons" aria-label={t('Island alignment')}>
                {(['left', 'center', 'right'] as IslandAlignment[]).map((alignment) => (
                  <button
                    aria-pressed={placement.alignment === alignment}
                    className={placement.alignment === alignment ? 'active' : ''}
                    key={alignment}
                    onClick={() => updatePlacement({ ...placement, alignment })}
                    type="button"
                  >
                    {alignment}
                  </button>
                ))}
              </div>
            }
            description={t("Place the recessed Island line along the selected display's top edge.")}
            title={t('Alignment')}
          />
        </ControlSection>
      ) : null}

      {section === 'companion' ? (
        <ControlSection icon={Sparkles} title={t('Desktop companion')}>
          <ControlRow
            action={
              <button
                aria-checked={petPreferences.enabled}
                className={petPreferences.enabled ? 'mode-switch active' : 'mode-switch'}
                onClick={() => updatePet({ ...petPreferences, enabled: !petPreferences.enabled })}
                role="switch"
                type="button"
              >
                {petPreferences.enabled ? 'Visible' : 'Hidden'}
              </button>
            }
            description={t("Show a click-through companion that mirrors Marvi's live state.")}
            title={t('Companion')}
          />
          <ControlRow
            action={
              <select
                aria-label={t('Pet display')}
                onChange={(event) =>
                  updatePet({
                    ...petPreferences,
                    displayId: event.target.value === 'auto' ? null : Number(event.target.value)
                  })
                }
                value={petPreferences.displayId ?? 'auto'}
              >
                <option value="auto">
                  <Tr text={'Auto · current'} />
                </option>
                {displays.map((display) => (
                  <option key={display.id} value={display.id}>
                    {display.label}
                    {display.primary ? ' · primary' : ''}
                  </option>
                ))}
              </select>
            }
            description={t('Auto follows the current Windows display.')}
            title={t('Display')}
          />
          <ControlRow
            action={
              <div className="alignment-buttons" aria-label={t('Pet side')}>
                {(['left', 'right'] as PetSide[]).map((side) => (
                  <button
                    aria-pressed={petPreferences.side === side}
                    className={petPreferences.side === side ? 'active' : ''}
                    key={side}
                    onClick={() => updatePet({ ...petPreferences, side })}
                    type="button"
                  >
                    {side}
                  </button>
                ))}
              </div>
            }
            description={t('Choose which lower corner holds the companion.')}
            title={t('Corner')}
          />
          <ControlRow
            action={
              <select
                aria-label={t('Pet size')}
                onChange={(event) =>
                  updatePet({ ...petPreferences, scale: Number(event.target.value) as PetScale })
                }
                value={petPreferences.scale}
              >
                <option value={0.4}>
                  <Tr text={'Tiny · 40%'} />
                </option>
                <option value={0.5}>
                  <Tr text={'Compact · 50%'} />
                </option>
                <option value={0.7}>
                  <Tr text={'Medium · 70%'} />
                </option>
                <option value={1}>
                  <Tr text={'Full · 100%'} />
                </option>
              </select>
            }
            description={t('Scale the sprite and its compact control strip together.')}
            title={t('Size')}
          />
        </ControlSection>
      ) : null}
    </ControlPage>
  )
}

function AppearanceChoices({
  choices,
  label,
  onChange,
  value
}: {
  choices: Array<{
    value: string
    title: string
    detail: string
    sample?: string
    swatches?: string[]
  }>
  label: string
  onChange: (value: string) => void
  value: string
}): React.JSX.Element {
  return (
    <div aria-label={label} className="appearance-choice-grid" role="radiogroup">
      {choices.map((choice) => (
        <button
          aria-checked={choice.value === value}
          className={`appearance-choice appearance-choice-${choice.value}`}
          key={choice.value}
          onClick={() => onChange(choice.value)}
          role="radio"
          type="button"
        >
          <span className="appearance-choice-preview" aria-hidden="true">
            {choice.sample ? (
              <span>{choice.sample}</span>
            ) : (
              choice.swatches?.map((swatch) => (
                <i key={swatch} style={{ backgroundColor: swatch }} />
              ))
            )}
          </span>
          <strong>{choice.title}</strong>
          <small>{choice.detail}</small>
        </button>
      ))}
    </div>
  )
}

function ToolsPanel({ runtime }: { runtime: RuntimeStatus }): React.JSX.Element {
  const interfaceLocale = useStore($interfaceLocale)
  const [deferredTools, setDeferredTools] = useState(false)
  const [webFetcher, setWebFetcher] = useState('builtin')

  useEffect(() => {
    let gone = false
    void window.marvi?.getProviders().then((page) => {
      if (gone) return
      setDeferredTools(page?.settings?.MARVI_DEFER_TOOLS === 'lazy')
      const selected = page?.settings?.MARVI_WEB_FETCHER
      setWebFetcher(selected === 'trafilatura' || selected === 'jina' ? selected : 'builtin')
    })
    return () => {
      gone = true
    }
  }, [])

  const setYolo = (enabled: boolean): void => {
    void window.marvi?.setYolo(enabled).then(applyRuntimeState)
  }

  return (
    <ControlPage
      aria-label={t('Marvi OS tools', interfaceLocale)}
      className="settings-page"
      description={t('Choose how Marvi reads pages, exposes tools, and protects tool actions.', interfaceLocale)}
      title={t('Tools', interfaceLocale)}
    >
      <ControlSection icon={Globe} title={t('Web content', interfaceLocale)}>
        <ControlRow
          action={
            <Picker
              options={[
                { value: 'builtin', label: t('Built-in', interfaceLocale) },
                { value: 'trafilatura', label: t('Trafilatura · local', interfaceLocale) },
                { value: 'jina', label: t('Jina Reader · hosted', interfaceLocale) }
              ]}
              value={webFetcher}
              onChange={(next) => {
                const selected = next === 'trafilatura' || next === 'jina' ? next : 'builtin'
                setWebFetcher(selected)
                void window.marvi?.setProviderSettings({ MARVI_WEB_FETCHER: selected })
              }}
            />
          }
          description={t(
            'Trafilatura fetches and extracts locally. Jina Reader sends the URL to its hosted service. Built-in keeps the plain HTML reader.',
            interfaceLocale
          )}
          title={t('Page reader', interfaceLocale)}
        />
      </ControlSection>

      <ControlSection icon={ShieldAlert} title={t('Tool execution', interfaceLocale)}>
        <ControlRow
          action={
            <button
              aria-checked={runtime.assistant.yolo}
              className={runtime.assistant.yolo ? 'mode-switch active' : 'mode-switch'}
              onClick={() => setYolo(!runtime.assistant.yolo)}
              role="switch"
              type="button"
            >
              {t(runtime.assistant.yolo ? 'YOLO · auto accept' : 'Confirm · ask me', interfaceLocale)}
            </button>
          }
          description={t(
            'Confirm asks before actions when the model decides approval is needed. YOLO bypasses every prompt.',
            interfaceLocale
          )}
          title={t('Action approval', interfaceLocale)}
        />
        <ControlRow
          action={
            <button
              aria-checked={deferredTools}
              className={deferredTools ? 'mode-switch active' : 'mode-switch'}
              onClick={() => {
                const next = !deferredTools
                setDeferredTools(next)
                void window.marvi?.setProviderSettings({ MARVI_DEFER_TOOLS: next ? 'lazy' : '' })
              }}
              role="switch"
              type="button"
            >
              {t(deferredTools ? 'On · compact tools' : 'Off · full tools', interfaceLocale)}
            </button>
          }
          description={t(
            'Keeps every Marvi tool callable while publishing shorter schemas for less-used tools. Voice and chat use the same setting.',
            interfaceLocale
          )}
          title={t('Deferred Marvi tools', interfaceLocale)}
        />
      </ControlSection>

      <WorkspacePanel embedded />
    </ControlPage>
  )
}

function PreferencesPanel({
  runtime,
  onHotkeys
}: {
  runtime: RuntimeStatus
  onHotkeys: () => void
}): React.JSX.Element {
  const interfaceLocale = useStore($interfaceLocale)
  const interfaceDirection = useStore($interfaceDirection)
  const setPrivacy = (enabled: boolean): void => {
    void window.marvi?.setPrivacy(enabled).then(applyRuntimeState)
  }

  return (
    <ControlPage
      aria-label={t('Marvi OS settings', interfaceLocale)}
      className="settings-page"
      description={t(
        'Manage local services, action approval, and connected devices.',
        interfaceLocale
      )}
      title={t('Preferences', interfaceLocale)}
    >
      <ControlSection icon={Languages} title={t('Language', interfaceLocale)}>
        <ControlRow
          title={t('Interface language', interfaceLocale)}
          description={t(
            'Arabic changes the app and chat interface. Speech language is configured separately.',
            interfaceLocale
          )}
          action={
            <Picker
              options={INTERFACE_LOCALES.map((locale) => ({
                value: locale,
                label: INTERFACE_LOCALE_LABELS[locale]
              }))}
              value={interfaceLocale}
              onChange={(next) => {
                if ((INTERFACE_LOCALES as readonly string[]).includes(next)) {
                  setInterfaceLocale(next as (typeof INTERFACE_LOCALES)[number])
                }
              }}
            />
          }
        />
        <ControlRow
          title={t('Interface direction', interfaceLocale)}
          description={t(
            'Follow language mirrors Arabic. Choose LTR to keep the application shell left to right while Arabic text remains right to left.',
            interfaceLocale
          )}
          action={
            <Picker
              options={[
                { value: 'follow', label: t('Follow language', interfaceLocale) },
                { value: 'rtl', label: t('Right to left', interfaceLocale) },
                { value: 'ltr', label: t('Left to right', interfaceLocale) }
              ]}
              value={interfaceDirection}
              onChange={(next) =>
                setInterfaceDirection(next === 'rtl' || next === 'ltr' ? next : 'follow')
              }
            />
          }
        />
      </ControlSection>
      <ControlSection className="settings-services" icon={Server} title={t('Runtime')}>
        <div>
          <p>
            {t(
              'Marvi starts these itself. When one will not start, the reason is its own output — shown here rather than discarded.',
              interfaceLocale
            )}
          </p>
        </div>
        <ServiceHealth compact />
      </ControlSection>

      <ControlSection icon={Keyboard} title={t('Keyboard shortcuts')}>
        <ControlRow
          action={
            <button className="mode-switch" onClick={onHotkeys} type="button">
              {t('Open', interfaceLocale)}
            </button>
          }
          description={t(
            'Talk to Marvi, stop her, open Chat or show the window — from anywhere in Windows, whether or not Marvi has focus.',
            interfaceLocale
          )}
          title={t('Global shortcuts')}
        />
      </ControlSection>

      <ControlSection icon={ShieldCheck} title={t('Privacy mode')}>
        <ControlRow
          action={
            <button
              aria-checked={runtime.assistant.privacy}
              className={runtime.assistant.privacy ? 'mode-switch active' : 'mode-switch'}
              onClick={() => setPrivacy(!runtime.assistant.privacy)}
              role="switch"
              type="button"
            >
              {t(
                runtime.assistant.privacy ? 'On · nothing leaves' : 'Off · normal',
                interfaceLocale
              )}
            </button>
          }
          description={t(
            'Switches off web search, connected accounts, Telegram, hosted memory and update checks, and requires a local model for every call. Your own MCP servers are not affected.',
            interfaceLocale
          )}
          title={t('Keep everything on this machine')}
        />
      </ControlSection>

      <ControlSection icon={Gauge} title={t('Device status')}>
        <ControlRow
          action={<ControlPill>{t(DEVICE_COPY[deviceState(runtime, 'microphone')])}</ControlPill>}
          title={t('Microphone')}
        />
        <ControlRow
          action={<ControlPill>{t(DEVICE_COPY[deviceState(runtime, 'camera')])}</ControlPill>}
          title={t('Camera')}
        />
        <ControlRow
          action={<ControlPill tone={stateTone(runtime.state)}>{runtime.state}</ControlPill>}
          title={t('Gateway')}
        />
      </ControlSection>
    </ControlPage>
  )
}

function AboutPanel({
  fallbackVersion,
  runtime
}: {
  fallbackVersion: string
  runtime: RuntimeStatus
}): React.JSX.Element {
  const [build, setBuild] = useState<BuildInfo>({
    version: fallbackVersion,
    commit: 'development',
    buildTime: 'development',
    platform: 'win32',
    arch: 'x64',
    updateChannel: 'release'
  })

  useEffect(() => {
    void window.marvi?.getBuildInfo().then(setBuild)
  }, [])

  const facts = [
    ['VERSION', build.version],
    ['COMMIT', build.commit],
    ['BUILD', build.buildTime],
    ['TARGET', `${build.platform} / ${build.arch}`],
    ['CHANNEL', build.updateChannel],
    [
      'GATEWAY',
      `${runtime.components.gateway?.state ?? runtime.state} / ${runtime.components.gateway?.detail ?? 'offline'}`
    ],
    [
      'LIVEKIT',
      `${runtime.components.livekit?.state ?? 'offline'} / ${runtime.components.livekit?.detail ?? 'not started'}`
    ],
    ['STT / TTS', runtime.components.voice?.detail ?? 'native bakeoff pending']
  ]

  return (
    <ControlPage className="about-control-page" title={t('About')}>
      <div className="control-about-identity">
        <BrandIcon className="brand-icon-about" />
        <div>
          <h2>
            <Tr text={'Marvi OS'} />
          </h2>
          <p>
            <Tr text={'Local voice and vision assistant for Windows'} />
          </p>
        </div>
      </div>

      <ControlSection icon={Info} title={t('Build information')}>
        {facts.map(([label, value]) => (
          <ControlRow
            action={<span className="control-value">{value}</span>}
            key={label}
            title={label.toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase())}
          />
        ))}
      </ControlSection>

      <ControlSection icon={Activity} title={t('Updates')}>
        <AboutUpdates version={build.version} />
      </ControlSection>

      <ControlSection icon={Wrench} title={t('Support')}>
        <ControlRow
          action={
            <ControlButton onClick={() => void window.marvi?.copyDiagnostics()}>
              <Tr text={'Copy diagnostics'} />
            </ControlButton>
          }
          description={t('Copies a redacted local report for troubleshooting.')}
          title={t('Diagnostics')}
        />
      </ControlSection>
    </ControlPage>
  )
}

/**
 * What says how well someone is known, beside the bare sample count: how many
 * were captured automatically, when the camera last named them, and how alike
 * their samples are -- a low number is the first sign a wrong face got filed.
 */
function facesFacts(person: FaceLibrary['people'][number]): string {
  const facts: string[] = []
  if (person.learned) facts.push(interpolate('{count} learned', { count: person.learned }))
  if (person.last_seen) {
    const seen = new Date(person.last_seen)
    if (!Number.isNaN(seen.getTime())) {
      const today = seen.toDateString() === new Date().toDateString()
      facts.push(interpolate('seen {time}', { time: formatDate(seen, today ? { hour: '2-digit', minute: '2-digit' } : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }))
    }
  } else {
    facts.push(t('not seen yet'))
  }
  if (typeof person.consistency === 'number') {
    facts.push(interpolate('consistency {value}%', { value: Math.round(person.consistency * 100) }))
  }
  return facts.join(' · ')
}

/**
 * Watches for a visitor burst and shows the pictures.
 *
 * The sidecar photographs an unrecognised person three times and journals the
 * paths, and until now that was where it stopped -- the whole chain worked and
 * nobody ever saw the photographs. Polled rather than pushed because the room
 * events already arrive on a poll, and one more channel for a rare event is
 * not worth the second connection.
 */
/** How long "See later" waits before asking again. */
const VISITOR_LATER_MS = 60 * 60 * 1000
const VISITOR_LATER_KEY = 'marvi.visitors.later'

interface LaterSighting {
  due: number
  sighting: VisitorSighting
}

/** Sightings put off with "See later". In localStorage so a restart keeps them. */
function laterSightings(): LaterSighting[] {
  try {
    const saved = JSON.parse(localStorage.getItem(VISITOR_LATER_KEY) ?? '[]')
    return Array.isArray(saved) ? (saved as LaterSighting[]) : []
  } catch {
    return []
  }
}

function saveLaterSightings(rows: LaterSighting[]): void {
  try {
    localStorage.setItem(VISITOR_LATER_KEY, JSON.stringify(rows))
  } catch {
    // Storage refused: the sighting is lost to "later", its photos are not.
  }
}

function VisitorWatch(): React.JSX.Element | null {
  const [sighting, setSighting] = useState<VisitorSighting | null>(null)
  // Ids already shown, so closing it does not reopen on the next poll.
  const seen = useRef<Set<number>>(new Set())
  // Set inside the effect: reading the clock during render is impure, and
  // this only needs to be the moment the watch actually starts.
  const started = useRef<number>(0)
  // Mirrors `sighting` for the poll, which is a closure made once.
  const showing = useRef(false)

  useEffect(() => {
    showing.current = sighting !== null
  }, [sighting])

  useEffect(() => {
    let gone = false
    started.current = Date.now()
    const look = async (): Promise<void> => {
      // One put off earlier, when its hour is up.
      if (!showing.current) {
        const later = laterSightings()
        const due = later.find((row) => row.due <= Date.now())
        if (due) {
          saveLaterSightings(later.filter((row) => row !== due))
          seen.current.add(due.sighting.id)
          window.marvi?.showMain()
          setSighting(due.sighting)
          return
        }
      }
      const events = await window.marvi?.getRoomEvents()
      if (gone || !events || showing.current) return
      for (const event of events) {
        const row = event as unknown as Record<string, unknown>
        if (row.type !== 'visitor_photos') continue
        const id = Number(row.id ?? 0)
        if (seen.current.has(id)) continue
        // Only what happened since this window opened. Reopening the app
        // should not replay last week's visitors as though they just arrived.
        if (new Date(String(row.at)).getTime() < started.current) {
          seen.current.add(id)
          continue
        }
        seen.current.add(id)
        // A popup, not a page: the main window is usually closed to the tray,
        // and a sighting that waits for somebody to open it is not news.
        window.marvi?.showMain()
        setSighting({
          id,
          at: String(row.entry_at ?? row.at),
          classification: row.classification as string | undefined,
          identity_reason: row.identity_reason as string | undefined,
          lit: row.lit as boolean | undefined,
          photos: (row.photos ?? []) as VisitorSighting['photos']
        })
        return
      }
    }
    void look()
    // Not paused while hidden. Hidden is the normal state of this window, and
    // skipping the poll then meant a visitor could only ever be shown to
    // somebody already looking at Marvi. One local request every five seconds.
    const timer = setInterval(() => void look(), 5_000)
    return () => {
      gone = true
      clearInterval(timer)
    }
  }, [])

  if (!sighting) return null
  return (
    <VisitorPhotos
      onLater={() => {
        saveLaterSightings([
          ...laterSightings().filter((row) => row.sighting.id !== sighting.id),
          { due: Date.now() + VISITOR_LATER_MS, sighting }
        ])
        setSighting(null)
      }}
      onSeen={() => {
        void window.marvi?.visitorPhotosSeen(sighting.photos.map((photo) => photo.path))
        setSighting(null)
      }}
      sighting={sighting}
    />
  )
}

function IslandSurface(): React.JSX.Element {
  const background = useBackgroundVoice()
  const micActive = background.phase !== 'off'
  const voice = useStore($voiceState)
  const browserSession = useBrowserHandoff()
  const computerStatus = useComputerActivity()
  const asking = useAsking()
  // Behind a confirmation, ahead of everything else. A confirmation is about
  // something Marvi is holding mid-action and the user is waiting on; a
  // question is not urgent, and can wait for the turn to settle.
  const askingVisible = Boolean(asking && voice.phase !== 'confirmation')
  const computerVisible = Boolean(
    computerStatus &&
    (computerStatus.active ||
      ['stopping', 'private', 'paused', 'unknown', 'unavailable'].includes(computerStatus.state)) &&
    voice.phase !== 'confirmation'
  )
  const browserVisible = Boolean(browserSession && voice.phase === 'ready')
  const reduceMotion = useReducedMotion()
  const measureRef = useRef<HTMLDivElement>(null)
  const [resolvingToken, setResolvingToken] = useState<string | null>(null)
  const [autoExpanded, setAutoExpanded] = useState(false)
  const [hoverExpanded, setHoverExpanded] = useState(false)
  // A retained announcement rides beside the live phase. It may reclaim the
  // idle Island, but never covers an active call or confirmation.
  const islandState = islandDisplayState(voice)
  const hasOrb = islandHasOrb(islandState)
  // The question card is a form, so the island has to take the mouse *and*
  // keyboard focus while it is up. It was left out of this list, and the main
  // process makes the island window focusable only in 'interactive' mode and
  // ignores the mouse entirely in 'passive' -- so the card rendered, and every
  // click fell through to the desktop behind it and nothing could be typed.
  const interactionMode =
    micActive || browserVisible || computerVisible || askingVisible
      ? 'interactive'
      : islandInteractionMode(islandState)
  const presentationKey = islandPresentationKey(islandState)
  const confirmationExpanded =
    islandState.phase === 'confirmation' && Boolean(islandState.confirmation)
  const announcing = islandState.phase === 'announcing' && Boolean(islandState.announcement)
  const announcementActive = announcing && Boolean(islandState.announcement?.active)
  const expanded =
    confirmationExpanded || announcementActive || (hasOrb && (autoExpanded || hoverExpanded))

  useEffect(() => {
    void window.marvi?.getRuntime().then(applyRuntimeState)
    const unsubscribe = window.marvi?.onRuntime(applyRuntimeState)
    return unsubscribe
  }, [])

  useEffect(() => {
    window.marvi?.setIslandInteraction(interactionMode)
  }, [interactionMode])

  useEffect(() => {
    const revealTimer = window.setTimeout(() => {
      setHoverExpanded(false)
      setAutoExpanded(hasOrb)
    }, 0)
    const collapseTimer =
      hasOrb && !announcementActive
        ? window.setTimeout(
            () => setAutoExpanded(false),
            announcing ? ANNOUNCEMENT_GLANCE_MS : ISLAND_AUTO_EXPAND_MS
          )
        : undefined

    return () => {
      window.clearTimeout(revealTimer)
      if (collapseTimer !== undefined) window.clearTimeout(collapseTimer)
    }
  }, [hasOrb, announcing, announcementActive, presentationKey])

  useEffect(() => {
    const element = measureRef.current
    if (!element) return

    const reportSize = (): void => {
      // Layout size stays stable while the child uses compositor-only entrance
      // motion. Reading transformed bounds here would make the native host
      // chase animation frames and create the transparent-stage flicker.
      window.marvi?.setIslandSize({ width: element.offsetWidth, height: element.offsetHeight })
    }
    const observer = new ResizeObserver(reportSize)
    observer.observe(element)
    reportSize()
    return () => observer.disconnect()
  }, [])

  return (
    <div
      className={`island-stage island-stage-${islandState.phase} ${hasOrb || micActive ? 'island-stage-hover' : ''}`}
      onPointerEnter={() => {
        if (hasOrb) setHoverExpanded(true)
      }}
      onPointerLeave={() => setHoverExpanded(false)}
    >
      <div className="island-measure" ref={measureRef}>
        <AnimatePresence initial={false} mode="popLayout">
          <motion.div
            animate={{ opacity: 1, clipPath: ISLAND_OPEN_CLIP }}
            className="island-transition-shell"
            exit={
              reduceMotion
                ? { opacity: 0, transition: { duration: ISLAND_REDUCED_MOTION_SECONDS } }
                : {
                    opacity: 0,
                    clipPath: ISLAND_LINE_CLIP,
                    transition: { duration: ISLAND_EXIT_SECONDS, ease: [0.4, 0, 1, 1] }
                  }
            }
            initial={reduceMotion ? { opacity: 0 } : { opacity: 1, clipPath: ISLAND_LINE_CLIP }}
            key={`${presentationKey}:${expanded ? 'expanded' : 'collapsed'}`}
            transition={
              reduceMotion
                ? { duration: ISLAND_REDUCED_MOTION_SECONDS }
                : { duration: ISLAND_ENTER_SECONDS, ease: [0.22, 1, 0.36, 1] }
            }
          >
            {micActive && !confirmationExpanded ? (
              <MicIsland phase={background.phase} />
            ) : computerVisible && computerStatus?.active ? (
              <ComputerIsland status={computerStatus} />
            ) : askingVisible && asking ? (
              <AskingCard key={asking.id} question={asking} />
            ) : computerVisible && computerStatus ? (
              <ComputerIsland status={computerStatus} />
            ) : browserVisible && browserSession ? (
              <BrowserIsland session={browserSession} />
            ) : (
              <DynamicIsland
                confirmationPending={resolvingToken === voice.confirmation?.token}
                expanded={expanded}
                onConfirmationDecision={async (decision) => {
                  if (!voice.confirmation || resolvingToken === voice.confirmation.token) return
                  const token = voice.confirmation.token
                  setResolvingToken(token)
                  try {
                    const next = await window.marvi?.resolveConfirmation(token, decision)
                    if (next) applyRuntimeState(next)
                  } finally {
                    setResolvingToken(null)
                  }
                }}
                state={islandState}
              />
            )}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  )
}

/**
 * Saying her name joins, exactly as pressing Join does.
 *
 * Two ways in, because the listener fires against whichever Marvi exists at
 * the time. If she was already open, the main process forwards the event and
 * this window hears it. If the listener started her, the event happened before
 * any window existed, so the launch flag carries it instead — consumed rather
 * than read, or every navigation would rejoin.
 */
function useWakeJoin(): void {
  useEffect(() => {
    void (async () => {
      if (await window.marvi?.consumeWakeLaunch()) void startVoice()
    })()
    return window.marvi?.onWakeJoin(() => void startVoice())
  }, [])
}

export default function App(): React.JSX.Element {
  useStore($interfaceLocale)
  const surface = new URLSearchParams(window.location.search).get('surface')
  if (surface === 'island') return <IslandSurface />
  if (window.marvi?.isMac) {
    return (
      <TooltipProvider>
        <MacShell
          brand={<BrandIcon className="brand-icon-sidebar" />}
          providers={<ProvidersPanel />}
        />
      </TooltipProvider>
    )
  }
  return (
    <TooltipProvider>
      <HapticsProvider>
        <WakeJoin />
        <MainSurface />
      </HapticsProvider>
    </TooltipProvider>
  )
}

/** Only on the main surface. The island loads the same bundle, and both
 *  windows racing to consume the launch flag would join in the wrong one. */
function WakeJoin(): null {
  useWakeJoin()
  return null
}
