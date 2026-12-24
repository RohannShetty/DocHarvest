import React from "react"
import { 
  CommandDialog, 
  CommandInput, 
  CommandList, 
  CommandEmpty, 
  CommandGroup, 
  CommandItem, 
  CommandShortcut 
} from "@/components/ui/command"
import { 
  Download, 
  Library, 
  Search, 
  GitCompare, 
  FileUp, 
  BookOpen,
  Activity, 
  FolderOpen,
  Sparkles,
  Settings
} from "lucide-react"
import { TabId } from "./AppSidebar"
import { pyApi } from "@/lib/bridge"
// Real keybindings — keep in sync with App-level keyboard handlers.
const KEYBINDINGS = {
  "Open command palette": "Ctrl+K",
  "Toggle theme": "Ctrl+T",
  "Refresh library": "Shift+Ctrl+R",
  "Switch to Capture Workbench (tab 1)": "1",
  "Switch to Document Library (tab 2)": "2",
  "Switch to Search Studio (tab 3)": "3",
  "Switch to Snapshot Diff (tab 4)": "4",
  "Switch to Export Studio (tab 5)": "5",
  "Switch to Documentation (tab 6)": "6",
} as const;


interface CommandMenuProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSelectTab: (tab: TabId) => void
  libraryItems: any[]
  onOpenDocReader: (domain: string) => void
  onOpenAbout?: () => void
}

export const CommandMenu: React.FC<CommandMenuProps> = ({
  open,
  onOpenChange,
  onSelectTab,
  libraryItems,
  onOpenDocReader,
  onOpenAbout
}) => {

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput placeholder="Type a command or search documentation..." />
      <CommandList>
        <CommandEmpty>No results found.</CommandEmpty>

        <CommandGroup heading="Global Shortcuts">
          <CommandItem disabled>
            <span className="text-muted-foreground text-xs">Open command palette</span>
            <CommandShortcut className="text-muted-foreground">{KEYBINDINGS["Open command palette"]}</CommandShortcut>
          </CommandItem>
          <CommandItem disabled>
            <span className="text-muted-foreground text-xs">Toggle theme</span>
            <CommandShortcut className="text-muted-foreground">{KEYBINDINGS["Toggle theme"]}</CommandShortcut>
          </CommandItem>
          <CommandItem disabled>
            <span className="text-muted-foreground text-xs">Refresh library</span>
            <CommandShortcut className="text-muted-foreground">{KEYBINDINGS["Refresh library"]}</CommandShortcut>
          </CommandItem>
        </CommandGroup>
        <CommandGroup heading="Navigation">
          <CommandItem
            onSelect={() => {
              onSelectTab("capture")
              onOpenChange(false)
            }}
          >
            <Download className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Capture Workbench</span>
            <CommandShortcut>1</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("library")
              onOpenChange(false)
            }}
          >
            <Library className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Document Library</span>
            <CommandShortcut>2</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("search")
              onOpenChange(false)
            }}
          >
            <Search className="mr-2 h-4 w-4 text-primary" />
            <span>Search Studio</span>
            <CommandShortcut>3</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("diff")
              onOpenChange(false)
            }}
          >
            <GitCompare className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Snapshot Diff</span>
            <CommandShortcut>4</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("export")
              onOpenChange(false)
            }}
          >
            <FileUp className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Export Studio (RAG / PDF / JSONL)</span>
            <CommandShortcut>5</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("docs")
              onOpenChange(false)
            }}
          >
            <BookOpen className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Documentation</span>
            <CommandShortcut>6</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("diagnostics")
              onOpenChange(false)
            }}
          >
            <Activity className="mr-2 h-4 w-4 text-destructive" />
            <span>Diagnostics &amp; System</span>
            <CommandShortcut>7</CommandShortcut>
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onSelectTab("settings")
              onOpenChange(false)
            }}
          >
            <Settings className="mr-2 h-4 w-4 text-muted-foreground" />
            <span>Preferences (config defaults)</span>
            <CommandShortcut>8</CommandShortcut>
          </CommandItem>
        </CommandGroup>

        {libraryItems.length > 0 && (
          <CommandGroup heading="Downloaded Document Sets">
            {libraryItems.map((item) => (
              <CommandItem
                key={item.domain}
                onSelect={() => {
                  onOpenDocReader(item.domain)
                  onOpenChange(false)
                }}
              >
                <Sparkles className="mr-2 h-4 w-4 text-muted-foreground" />
                <span className="font-mono text-xs">{item.domain}</span>
                <span className="ml-2 text-xs text-muted-foreground">({item.pages ?? item.pages_count ?? 0} pages)</span>
                <CommandShortcut>Open Reader</CommandShortcut>
              </CommandItem>
            ))}
          </CommandGroup>
        )}

        <CommandGroup heading="Quick Actions">
          <CommandItem
            onSelect={async () => {
              const info = await pyApi.getSystemInfo()
              if (info.library_dir) {
                pyApi.openFolder(info.library_dir)
              }
              onOpenChange(false)
            }}
          >
            <FolderOpen className="mr-2 h-4 w-4 text-primary" />
            <span>Open Library Storage Folder</span>
          </CommandItem>

          {onOpenAbout && (
            <CommandItem
              onSelect={() => {
                onOpenAbout()
                onOpenChange(false)
              }}
            >
              <Sparkles className="mr-2 h-4 w-4 text-destructive" />
              <span>About DocHarvest &amp; Author (Rohan Shetty)</span>
            </CommandItem>
          )}
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  )
}
