import { useState } from "react"
import { APP_VERSION } from "@/lib/version"
import {
  ArrowDownToLine, Library, Search, GitCompare, Activity, ChevronLeft, ChevronRight,
  Sun, Moon, Command, BookOpen, HelpCircle, Settings, Menu, Info, FileText,
} from "lucide-react"
import brandMark from "@/assets/brand-mark.svg"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet"

export type TabId = "capture" | "library" | "search" | "diff" | "export" | "docs" | "diagnostics" | "settings"
interface AppSidebarProps {
  activeTab: TabId
  onSelectTab: (tab: TabId) => void
  isCollapsed: boolean
  onToggleCollapse: () => void
  theme: "dark" | "light"
  onToggleTheme: () => void
  libraryCount?: number
  onOpenAbout?: () => void
  onOpenTour?: () => void
}
const groups = [
  { label: "WORKSPACE", items: [
    { id: "capture" as TabId, label: "Capture", icon: ArrowDownToLine },
    { id: "library" as TabId, label: "Library", icon: Library },
    { id: "search" as TabId, label: "Search", icon: Search },
  ] },
  { label: "DOCUMENT TOOLS", items: [
    { id: "diff" as TabId, label: "History & graph", icon: GitCompare },
    { id: "export" as TabId, label: "Export", icon: FileText },
  ] },
  { label: "SYSTEM", items: [
    { id: "docs" as TabId, label: "Documentation", icon: BookOpen },
    { id: "diagnostics" as TabId, label: "Diagnostics", icon: Activity },
    { id: "settings" as TabId, label: "Preferences", icon: Settings },
  ] },
]
const allItems = groups.flatMap(group => group.items)

function Wordmark({ collapsed = false }: { collapsed?: boolean }) {
  return <div className="flex min-w-0 items-center gap-2.5"><img src={brandMark} alt="" className="h-9 w-9 shrink-0 rounded-md"/>{!collapsed && <div className="min-w-0"><p className="truncate text-base font-semibold leading-tight">DocHarvest</p><p className="font-mono text-[11px] text-muted-foreground">v{APP_VERSION}</p></div>}</div>
}
function NavGroups({ activeTab, onSelectTab, collapsed, libraryCount }: Pick<AppSidebarProps, "activeTab" | "onSelectTab" | "libraryCount"> & { collapsed?: boolean }) {
  return <nav aria-label="Main navigation" className="min-h-0 flex-1 space-y-4 overflow-y-auto px-2 py-4">{groups.map(group => <div key={group.label} className="space-y-1">
    {!collapsed && <p className="sheet-label px-2 pb-1 text-muted-foreground">{group.label}</p>}
    {group.items.map(({ id, label, icon: Icon }) => {
      const active = id === activeTab
      return <button key={id} type="button" onClick={() => onSelectTab(id)} aria-current={active ? "page" : undefined} aria-label={collapsed ? label : undefined} title={collapsed ? label : undefined}
        className={`flex min-h-[44px] w-full items-center gap-2.5 rounded-md px-3 text-left text-sm transition-colors ${active ? "bg-primary/10 font-semibold text-primary" : "text-muted-foreground hover:bg-muted hover:text-foreground"} ${collapsed ? "justify-center" : ""}`}>
        <Icon aria-hidden className="h-[18px] w-[18px] shrink-0" strokeWidth={1.75} />
        {!collapsed && <><span className="min-w-0 flex-1 truncate">{label}</span>{id === "library" && typeof libraryCount === "number" ? <span className="font-mono text-[11px]">{libraryCount}</span> : null}</>}
      </button>
    })}
  </div>)}</nav>
}
export function AppSidebar(props: AppSidebarProps) {
  const { isCollapsed, onToggleCollapse, theme, onToggleTheme, onOpenAbout, onOpenTour } = props
  const [mobileOpen, setMobileOpen] = useState(false)
  const current = allItems.find(item => item.id === props.activeTab)?.label || "Capture"
  const footer = (collapsed: boolean) => (
    <div className="space-y-1 border-t p-2">
      <Button variant="ghost" size="sm" className={`w-full justify-start gap-2 ${collapsed ? "justify-center px-1" : ""}`} aria-label="Switch theme" onClick={onToggleTheme}>{theme === "dark" ? <Sun /> : <Moon />}{!collapsed && "Switch theme"}</Button>
      <Button variant="ghost" size="sm" className={`w-full justify-start gap-2 ${collapsed ? "justify-center px-1" : ""}`} aria-label="About DocHarvest" onClick={onOpenAbout}><Info />{!collapsed && "About"}</Button>
      <Button variant="ghost" size="sm" className={`w-full justify-start gap-2 ${collapsed ? "justify-center px-1" : ""}`} aria-label="Help and tour" onClick={onOpenTour}><HelpCircle />{!collapsed && "Help & tour"}</Button>
      {!collapsed && <p className="px-2 py-1 text-[11px] text-muted-foreground"><Command className="mr-1 inline h-3 w-3" /> Ctrl / Cmd K for commands</p>}
    </div>
  )
  return <>
    <aside className={`hidden min-h-0 shrink-0 flex-col border-r bg-card md:flex ${isCollapsed ? "w-[68px]" : "w-[220px]"}`}>
      <div className={`flex min-h-[76px] items-center justify-between gap-1 border-b px-3 ${isCollapsed ? "flex-col justify-center py-2" : ""}`}><Wordmark collapsed={isCollapsed} /><Button variant="ghost" size="icon" className="h-9 w-9 shrink-0" onClick={onToggleCollapse} aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"} aria-expanded={!isCollapsed}>{isCollapsed ? <ChevronRight/> : <ChevronLeft/>}</Button></div>
      <NavGroups {...props} collapsed={isCollapsed} />
      {footer(isCollapsed)}
    </aside>
    <header className="flex shrink-0 items-center justify-between gap-2 border-b bg-card p-2 md:hidden">
      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <SheetTrigger asChild><Button variant="ghost" size="icon" aria-label="Open workspace navigation"><Menu/></Button></SheetTrigger>
        <SheetContent side="left" className="flex max-w-[300px] flex-col gap-2 p-2">
          <SheetTitle className="px-2"><Wordmark /></SheetTitle>
          <SheetDescription className="sr-only">Navigate between capture, library, tools and settings.</SheetDescription>
          <NavGroups {...props} onSelectTab={(tab)=> { props.onSelectTab(tab); setMobileOpen(false) }} />
          {footer(false)}
        </SheetContent>
      </Sheet>
      <p className="min-w-0 flex-1 truncate text-sm font-semibold">DocHarvest / {current}</p>
      <Button variant="ghost" size="icon" aria-label="Switch theme" onClick={onToggleTheme}>{theme === "dark" ? <Sun/> : <Moon/>}</Button>
    </header>
  </>
}
