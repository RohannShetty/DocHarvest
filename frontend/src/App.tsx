import { useState, useEffect } from "react"
import { AppSidebar, TabId } from "@/components/AppSidebar"
import { CommandMenu } from "@/components/CommandMenu"
import { DocReaderModal } from "@/components/DocReaderModal"
import { AboutModal } from "@/components/AboutModal"
import { CaptureStudio } from "@/views/CaptureStudio"
import { LibraryView } from "@/views/LibraryView"
import { SearchView } from "@/views/SearchView"
import { DiffView } from "@/views/DiffView"
import { ExportView } from "@/views/ExportView"
import { DiagnosticsView } from "@/views/DiagnosticsView"
import { InAppDocsView } from "@/views/InAppDocsView"
import { SettingsView } from "@/views/SettingsView"
import { OnboardingTour } from "@/components/OnboardingTour"
import { Toaster } from "@/components/ui/sonner"
import { pyApi } from "@/lib/bridge"
import { useLibrary } from "@/hooks/useLibrary"
import { useCaptureStream } from "@/views/CaptureStudio/hooks/useCaptureStream"
import { Button } from "@/components/ui/button"
import { Activity, Square } from "lucide-react"

const THEME_STORAGE_KEY = "docharvest_theme"

// Read the persisted theme; fall back to dark when absent, invalid, or when
// localStorage itself throws (restricted webviews).
function readStoredTheme(): "dark" | "light" {
  try {
    return localStorage.getItem(THEME_STORAGE_KEY) === "light" ? "light" : "dark"
  } catch {
    return "dark"
  }
}

// Persist the theme; non-fatal when storage is unavailable.
function persistTheme(theme: "dark" | "light"): void {
  try {
    localStorage.setItem(THEME_STORAGE_KEY, theme)
  } catch {
    // Theme preference simply won't survive a restart.
  }
}

export function App() {
  const [activeTab, setActiveTab] = useState<TabId>("capture")
  const [isCollapsed, setIsCollapsed] = useState<boolean>(false)
  const [theme, setTheme] = useState<"dark" | "light">(() => readStoredTheme())
  const [cmdMenuOpen, setCmdMenuOpen] = useState<boolean>(false)
  const [aboutOpen, setAboutOpen] = useState<boolean>(false)
  const [tourOpen, setTourOpen] = useState<boolean>(false)
  const [systemInfo, setSystemInfo] = useState<any>(null)
  
  // Global Cached Library State
  const { library, loadingLibrary, refresh: refreshLibrary } = useLibrary()
  const captureController = useCaptureStream(refreshLibrary)
  
  // Modal State
  const [readerTarget, setReaderTarget] = useState<{domain: string; sourceUrl?: string} | null>(null)
  const readerDomain = readerTarget?.domain || null
  const openReader = (domain: string, sourceUrl?: string) => setReaderTarget({ domain, sourceUrl })
  const [exportDomain, setExportDomain] = useState<string | undefined>(undefined)
  const [diffDomain, setDiffDomain] = useState<string | undefined>(undefined)

  // Fetch system info and check tour on mount
  useEffect(() => {
    pyApi.getSystemInfo().then(setSystemInfo).catch(console.error)
    
    // Check if first-time user tour should be shown
    try {
      const tourCompleted = localStorage.getItem("docharvest_tour_completed")
      if (!tourCompleted) {
        setTourOpen(true)
      }
    } catch {
      // Storage unavailable or restricted in webview
    }
  }, [])

  // Keep the documentElement class in sync with the theme state. This also
  // covers the initial mount, correcting index.html's "dark" default when a
  // light theme was persisted.
  useEffect(() => {
    const root = document.documentElement
    root.classList.toggle("dark", theme === "dark")
    root.classList.toggle("light", theme === "light")
    // Keep <meta name="color-scheme"> pinned to the same theme. It is what the
    // browser paints native UI (form controls, scrollbars) with, and it is
    // independent of the CSS cascade.
    document
      .querySelector('meta[name="color-scheme"]')
      ?.setAttribute("content", theme)
  }, [theme])

  // Follow a theme change made in another window. `storage` only fires in the
  // windows that did not perform the write, so this never fights the local
  // toggle; the effect above re-applies the class and <meta> from state.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== THEME_STORAGE_KEY) return
      setTheme(event.newValue === "light" ? "light" : "dark")
    }
    window.addEventListener("storage", onStorage)
    return () => window.removeEventListener("storage", onStorage)
  }, [])

  // Theme switcher
  const handleToggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark"
    setTheme(next)
    persistTheme(next)
  }

  // Global Keyboard Navigation Shortcuts
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.isComposing || e.repeat || e.altKey) return
      const target = e.target instanceof HTMLElement ? e.target : null
      if (aboutOpen || tourOpen || readerDomain || (target?.closest('[role="dialog"], [role="alertdialog"]') && !cmdMenuOpen)) return
      const isInput = Boolean(target?.isContentEditable || target?.closest("input, textarea, select, [role=textbox]"))
      const key = e.key.toLowerCase()

      // Universal Command Palette (Ctrl+K / Cmd+K)
      if (key === "k" && (e.metaKey || e.ctrlKey) && !e.shiftKey) {
        e.preventDefault()
        setCmdMenuOpen((open) => !open)
        return
      }

      if (cmdMenuOpen || isInput) return

      // Toggle Theme (Ctrl+T / Cmd+T)
      if (key === "t" && (e.metaKey || e.ctrlKey) && !e.shiftKey) {
        e.preventDefault()
        handleToggleTheme()
        return
      }

      // Refresh Library (Shift+Ctrl+R / Shift+Cmd+R)
      if (key === "r" && (e.metaKey || e.ctrlKey) && e.shiftKey) {
        e.preventDefault()
        void refreshLibrary()
        return
      }

      // Preserve bare-digit navigation only when focus is not on a control.
      const onControl = target?.closest("a, button, input, select, textarea, summary, [tabindex]:not(#desktop-main), [role=button], [role=link], [role=tab], [role=menuitem], [role=option], [role=combobox], [role=switch], [role=checkbox], [role=radio], [role=slider], [role=spinbutton]")
      if (!onControl && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
        if (e.key === "1") { e.preventDefault(); setActiveTab("capture"); return }
        if (e.key === "2") { e.preventDefault(); setActiveTab("library"); return }
        if (e.key === "3") { e.preventDefault(); setActiveTab("search"); return }
        if (e.key === "4") { e.preventDefault(); setActiveTab("diff"); return }
        if (e.key === "5") { e.preventDefault(); setActiveTab("export"); return }
        if (e.key === "6") { e.preventDefault(); setActiveTab("docs"); return }
        if (e.key === "7") { e.preventDefault(); setActiveTab("diagnostics"); return }
        if (e.key === "8") { e.preventDefault(); setActiveTab("settings"); return }
      }
    }
    document.addEventListener("keydown", down)
    return () => document.removeEventListener("keydown", down)
  }, [theme, refreshLibrary, aboutOpen, tourOpen, readerDomain, cmdMenuOpen])

  const handleSelectExport = (domain: string) => {
    setExportDomain(domain)
    setActiveTab("export")
  }

  const handleOpenDiffFromStudio = (domain: string) => {
    setDiffDomain(domain)
    setActiveTab("diff")
  }

  const handleOpenExportFromStudio = (domain: string) => {
    setExportDomain(domain)
    setActiveTab("export")
  }

  return (
    <div className="flex h-[100dvh] min-h-0 w-full flex-col overflow-hidden bg-background font-sans text-foreground md:flex-row">
      <a href="#desktop-main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:rounded-md focus:bg-background focus:p-3">Skip to workspace</a>
      {/* Collapsible Modern Sidebar */}
      <AppSidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        isCollapsed={isCollapsed}
        onToggleCollapse={() => setIsCollapsed(!isCollapsed)}
        theme={theme}
        onToggleTheme={handleToggleTheme}
        libraryCount={library.length}
        onOpenAbout={() => setAboutOpen(true)}
        onOpenTour={() => setTourOpen(true)}
      />

      {/* Main Workspace Area */}
      <main id="desktop-main" tabIndex={-1} className="relative flex min-h-0 min-w-0 flex-1 flex-col overflow-y-auto bg-background/50">
        {activeTab !== "capture" && captureController.busy && (
          <div role="status" className="sticky top-0 z-20 flex flex-wrap items-center gap-2 border-b bg-card px-4 py-2">
            <Activity className="h-4 w-4 text-primary" aria-hidden />
            <span className="min-w-0 flex-1 truncate text-sm">
              {captureController.job?.state === "cancelling" ? "Cancellation requested" : "Capture running"} {captureController.job?.current_url || ""}
            </span>
            <Button size="sm" variant="outline" onClick={() => setActiveTab("capture")}>View capture</Button>
            <Button size="sm" variant="outline" className="text-destructive" disabled={!captureController.connected || captureController.actionPending || captureController.job?.state === "cancelling"} onClick={() => void captureController.cancel()}><Square /> Cancel</Button>
          </div>
        )}
        {/* Keep the draft and capture workbench mounted during navigation. Job
            ownership is App-level and server-backed, so even a full reconnect
            restores the active capture and queue from the status endpoint. */}
        <div hidden={activeTab !== "capture"}>
          <CaptureStudio
            controller={captureController}
            onOpenDocReader={openReader}
            onOpenDiff={handleOpenDiffFromStudio}
            onOpenExport={handleOpenExportFromStudio}
          />
        </div>
        {activeTab === "library" && (
          <LibraryView
            library={library}
            loading={loadingLibrary}
            onRefresh={refreshLibrary}
            onOpenDocReader={openReader}
            onSelectExport={handleSelectExport}
          />
        )}
        {activeTab === "search" && (
          <SearchView
            library={library}
            onOpenDocReader={openReader}
          />
        )}
        {activeTab === "diff" && (
          <DiffView
            library={library}
            selectedDomain={diffDomain}
            theme={theme}
            onOpenDocReader={openReader}
          />
        )}
        {activeTab === "export" && (
          <ExportView library={library} selectedDomain={exportDomain} />
        )}
        {activeTab === "docs" && (
          <InAppDocsView />
        )}
        {activeTab === "diagnostics" && (
          <DiagnosticsView />
        )}
        {activeTab === "settings" && (
          <SettingsView />
        )}
      </main>

      {/* Global Command Palette (Ctrl+K) */}
      <CommandMenu
        open={cmdMenuOpen}
        onOpenChange={setCmdMenuOpen}
        onSelectTab={setActiveTab}
        libraryItems={library}
        onOpenDocReader={openReader}
        onOpenAbout={() => setAboutOpen(true)}
      />

      {/* Split-View Markdown Reader Modal */}
      <DocReaderModal
        domain={readerDomain}
        theme={theme}
        sourceUrl={readerTarget?.sourceUrl}
        onOpenHistory={(domain) => { setReaderTarget(null); handleOpenDiffFromStudio(domain) }}
        onOpenExport={(domain) => { setReaderTarget(null); handleOpenExportFromStudio(domain) }}
        onClose={() => setReaderTarget(null)}
      />

      {/* About DocHarvest & Author Modal */}
      <AboutModal
        open={aboutOpen}
        onOpenChange={setAboutOpen}
        systemInfo={systemInfo}
      />

      {/* First-Time User Onboarding Tour */}
      <OnboardingTour
        open={tourOpen}
        onClose={() => setTourOpen(false)}
      />

      {/* Toast Notification Container */}
      <Toaster theme={theme} />
    </div>
  )
}
export default App
