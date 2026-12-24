import React, { useState, useMemo } from "react"
import { 
  Library, 
  Search, 
  BookOpen, 
  FolderOpen, 
  Trash2, 
  FileUp, 
  Layers, 
  Calendar, 
  HardDrive, 
  RefreshCw, 
  ArrowUpDown, 
  Pencil,
  X,
  CheckSquare,
  Square,
  MoreHorizontal,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from "@/components/ui/dropdown-menu"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { EmptyState } from "@/components/ui/EmptyState"
import { formatBytes } from "@/lib/utils"
import { computeSelectAll } from "@/lib/flow"
import { pyApi } from "@/lib/bridge"
import { onEnterSubmit } from "@/lib/keyboard"
import { toast } from "sonner"

interface LibraryViewProps {
  library: any[]
  loading: boolean
  onRefresh: () => void
  onOpenDocReader: (domain: string) => void
  onSelectExport: (domain: string) => void
}

type SortField = "date" | "pages" | "name" | "size"
type PendingDelete =
  | { kind: "single"; domain: string }
  | { kind: "batch"; domains: string[] }
  | null

export const LibraryView: React.FC<LibraryViewProps> = ({
  library,
  loading,
  onRefresh,
  onOpenDocReader,
  onSelectExport
}) => {
  const [filter, setFilter] = useState<string>("" )
  const [sortBy, setSortBy] = useState<SortField>("date")
  const [renamingDomain, setRenamingDomain] = useState<string | null>(null)
  const [renameInput, setRenameInput] = useState<string>("")
  const [isRenaming, setIsRenaming] = useState<boolean>(false)

  // Batch multi-select state
  const [selectedDomains, setSelectedDomains] = useState<string[]>([])
  const [isBatchMode, setIsBatchMode] = useState<boolean>(false)
  const [pendingDelete, setPendingDelete] = useState<PendingDelete>(null)
  const [isDeleting, setIsDeleting] = useState<boolean>(false)

  const filteredAndSorted = useMemo(() => {
    const q = filter.toLowerCase().trim()
    const list = library.filter((item) =>
      (item.domain || "").toLowerCase().includes(q) ||
      (item.provider || "").toLowerCase().includes(q) ||
      (item.title || "").toLowerCase().includes(q)
    )

    return list.sort((a, b) => {
      if (sortBy === "date") {
        return (b.last_crawled || "").localeCompare(a.last_crawled || "")
      }
      if (sortBy === "pages") {
        return (b.pages || 0) - (a.pages || 0)
      }
      if (sortBy === "size") {
        return (b.size_bytes || 0) - (a.size_bytes || 0)
      }
      if (sortBy === "name") {
        return (a.domain || "").localeCompare(b.domain || "")
      }
      return 0
    })
  }, [library, filter, sortBy])

  const handleStartRename = (domain: string) => {
    setRenamingDomain(domain)
    setRenameInput(domain)
  }

  const handleSaveRename = async () => {
    if (!renamingDomain) return
    const target = renameInput.trim()
    if (!target) {
      toast.error("Project name cannot be empty")
      return
    }
    if (target === renamingDomain) {
      setRenamingDomain(null)
      return
    }

    setIsRenaming(true)
    try {
      const res = await pyApi.renameDomain(renamingDomain, target)
      if (res.success) {
        toast.success(`Renamed '${renamingDomain}' to '${target}'`)
        setRenamingDomain(null)
        onRefresh()
      } else {
        toast.error(`Rename failed: ${res.error || "Unknown error"}`)
      }
    } catch (err: any) {
      toast.error(`Rename failed: ${err.message}`)
    } finally {
      setIsRenaming(false)
    }
  }

  const handleDelete = (domain: string) => {
    setPendingDelete({ kind: "single", domain })
  }

  const handleBatchDelete = () => {
    if (selectedDomains.length === 0) return
    setPendingDelete({ kind: "batch", domains: [...selectedDomains] })
  }

  const executePendingDelete = async () => {
    if (!pendingDelete) return
    setIsDeleting(true)
    try {
      if (pendingDelete.kind === "single") {
        const res = await pyApi.deleteDomain(pendingDelete.domain)
        if (res.success === false) {
          toast.error(`Delete failed: ${res.error || "Unknown error"}`)
          return
        }
        toast.success(`Removed ${pendingDelete.domain} from library`)
        onRefresh()
        return
      }

      let succeeded = 0
      let failed = 0
      const failedDomains: string[] = []
      for (const domain of pendingDelete.domains) {
        try {
          const res = await pyApi.deleteDomain(domain)
          if (res.success === false) {
            failed += 1
            failedDomains.push(domain)
          } else {
            succeeded += 1
          }
        } catch {
          failed += 1
          failedDomains.push(domain)
        }
      }

      if (succeeded > 0 && failed === 0) {
        toast.success(`Deleted ${succeeded} documentation set${succeeded === 1 ? "" : "s"}`)
        setSelectedDomains([])
        setIsBatchMode(false)
      } else if (succeeded > 0 && failed > 0) {
        toast.warning(`Deleted ${succeeded} documentation set${succeeded === 1 ? "" : "s"}; ${failed} failed`)
        setSelectedDomains(failedDomains)
      } else {
        toast.error(`Failed to delete ${failed} documentation set${failed === 1 ? "" : "s"}`)
      }
      if (succeeded > 0) {
        onRefresh()
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err)
      toast.error(`Delete failed: ${msg}`)
    } finally {
      setIsDeleting(false)
      setPendingDelete(null)
    }
  }

  const toggleSelectDomain = (domain: string) => {
    if (selectedDomains.includes(domain)) {
      setSelectedDomains(selectedDomains.filter(d => d !== domain))
    } else {
      setSelectedDomains([...selectedDomains, domain])
    }
  }

  const handleSelectAll = () => {
    setSelectedDomains(computeSelectAll(selectedDomains, filteredAndSorted.map((i) => i.domain)))
  }

  const handleOpenFolder = async (folderPath?: string) => {
    if (!folderPath) return
    try {
      const response = await pyApi.openFolder(folderPath)
      if (!response.success) throw new Error(response.error || "Could not open folder")
      toast.success("Opened documentation folder")
    } catch (err: unknown) { toast.error(err instanceof Error ? err.message : "Folder unavailable") }
  }

  const getProviderBadgeStyle = (provider: string) => {
    const p = (provider || "").toLowerCase()
    if (p.includes("gitbook")) return "border-primary/30 text-muted-foreground bg-primary/10"
    if (p.includes("mintlify")) return "border-border text-muted-foreground bg-muted"
    if (p.includes("docusaurus")) return "border-border text-muted-foreground bg-muted"
    if (p.includes("readthedocs")) return "border-primary/30 text-muted-foreground bg-primary/10"
    return "border-primary/30 text-primary bg-primary/10"
  }

  return (
    <div className="mx-auto w-full max-w-[1500px] space-y-5 p-4 sm:p-7">
      <Dialog open={!!renamingDomain} onOpenChange={open => { if (!open && !isRenaming) setRenamingDomain(null) }}>
        <DialogContent className="max-w-md rounded-lg">
          <DialogTitle>Rename documentation set</DialogTitle>
          <DialogDescription>Update the local identifier for {renamingDomain}. The search index and storage follow the new name.</DialogDescription>
          <label className="space-y-1 text-sm">New identifier<Input value={renameInput} onChange={e => setRenameInput(e.target.value)} onKeyDown={e => onEnterSubmit(e, handleSaveRename)} disabled={isRenaming}/></label>
          <div className="flex justify-end gap-2"><Button variant="outline" onClick={()=>setRenamingDomain(null)} disabled={isRenaming}>Cancel</Button><Button disabled={isRenaming || !renameInput.trim()} onClick={()=>void handleSaveRename()}>{isRenaming ? "Renaming…" : "Save name"}</Button></div>
        </DialogContent>
      </Dialog>

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <p className="sheet-label text-primary">YOUR WORKSPACE / LIBRARY</p>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="text-3xl font-semibold tracking-tight text-foreground">Document Library</h1>
            <Badge variant="secondary" className="font-mono tabular-nums text-xs border border-border bg-muted/60">
              {library.length} doc sets
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Browse offline Markdown documentation, snapshots, and RAG datasets saved on this machine.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap sm:flex-nowrap">
          <div className="relative w-full sm:w-60">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" strokeWidth={1.5} />
            <Input
              aria-label="Filter documentation library"
              placeholder="Filter library..."
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="pl-9 pr-7 h-9 text-xs bg-background/80 font-mono"
            />
            {filter && (
              <button
                onClick={() => setFilter("")}
                aria-label="Clear library filter"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                <X className="h-3 w-3" strokeWidth={1.5} />
              </button>
            )}
          </div>

          <div className="flex items-center gap-1.5 bg-background/80 border border-border p-1">
            <ArrowUpDown className="h-3.5 w-3.5 text-muted-foreground ml-1" strokeWidth={1.5} />
            <select
              aria-label="Sort library"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortField)}
              className="bg-transparent text-foreground text-xs outline-none cursor-pointer pr-1 font-mono"
            >
              <option value="date">Sort: Recent</option>
              <option value="pages">Sort: Page Count</option>
              <option value="size">Sort: Size</option>
              <option value="name">Sort: Domain</option>
            </select>
          </div>

          <Button
            variant={isBatchMode ? "secondary" : "outline"}
            size="sm"
            onClick={() => {
              setIsBatchMode(!isBatchMode)
              setSelectedDomains([])
            }}
            className="h-9 px-3 text-xs border-border interactive-scale"
          >
            {isBatchMode ? <CheckSquare className="h-3.5 w-3.5 mr-1 text-primary" strokeWidth={1.5} /> : <Square className="h-3.5 w-3.5 mr-1" strokeWidth={1.5} />}
            Batch
          </Button>

          <Button 
            variant="outline" 
            size="sm" 
            onClick={onRefresh} 
            className="h-9 px-3 text-xs border-border interactive-scale"
          >
            <RefreshCw className={`h-3.5 w-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} strokeWidth={1.5} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Batch Action Bar */}
      {isBatchMode && (
        <Card className="border-primary/40 bg-primary/10 p-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              onClick={handleSelectAll}
              className="h-8 text-xs bg-background/80"
            >
              {filteredAndSorted.length > 0 && filteredAndSorted.every(item => selectedDomains.includes(item.domain)) ? "Deselect visible" : `Select All (${filteredAndSorted.length})`}
            </Button>
            <span className="text-xs font-mono tabular-nums text-foreground font-semibold">
              {selectedDomains.length} item{selectedDomains.length === 1 ? "" : "s"} selected
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="destructive"
              size="sm"
              onClick={handleBatchDelete}
              disabled={selectedDomains.length === 0}
              className="h-8 text-xs"
            >
              <Trash2 className="h-3.5 w-3.5 mr-1" strokeWidth={1.5} />
              Delete Selected
            </Button>
          </div>
        </Card>
      )}

      {/* Library Grid */}
      {loading ? (
        <div className="flex h-64 items-center justify-center text-sm text-muted-foreground font-mono">
          Loading library entries...
        </div>
      ) : filteredAndSorted.length === 0 ? (
        <EmptyState
          icon={Library}
          title="No documentation sources found"
          description={filter ? `No library items match "${filter}". Clear your search query to see all sets.` : "Capture documentation from the Capture Workbench to build your offline library."}
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border bg-card">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Captured documentation sets</caption>
          <thead className="border-b bg-muted/25 text-xs text-muted-foreground"><tr>
            {isBatchMode && <th scope="col" className="w-9 p-3"><span className="sr-only">Select</span></th>}
            <th scope="col" className="p-3">Document</th>
            <th scope="col" className="p-3">Pages</th>
            <th scope="col" className="hidden p-3 lg:table-cell">Size</th>
            <th scope="col" className="hidden p-3 xl:table-cell">Snapshots</th>
            <th scope="col" className="hidden p-3 lg:table-cell">Captured</th>
            <th scope="col" className="p-3 text-right">Actions</th>
          </tr></thead><tbody className="divide-y">
          {filteredAndSorted.map((item) => {
            const pageCount = item.pages ?? item.pages_count ?? 0
            const folderPath = item.path || item.folder || ""
            const isSelected = selectedDomains.includes(item.domain)
            return (
              <tr key={item.domain} className={isSelected ? "bg-primary/5" : "hover:bg-muted/20"}>
                {isBatchMode && <td className="p-3"><input type="checkbox" aria-label={`Select ${item.domain}`} checked={isSelected} onChange={()=>toggleSelectDomain(item.domain)} className="h-4 w-4 accent-primary"/></td>}
                <td className="min-w-[150px] p-3"><button className="break-words text-left font-semibold hover:text-primary hover:underline" onClick={()=>onOpenDocReader(item.domain)}>{item.title || item.domain}</button><p className="mt-1 break-all font-mono text-xs text-muted-foreground">{item.domain}</p><Badge variant="outline" className={`mt-1 text-[11px] ${getProviderBadgeStyle(item.provider)}`}>{item.provider || "generic"}</Badge></td>
                <td className="p-3 font-mono tabular-nums">{pageCount}</td>
                <td className="hidden p-3 font-mono text-xs tabular-nums lg:table-cell">{formatBytes(item.size_bytes || 0)}</td>
                <td className="hidden p-3 font-mono text-xs xl:table-cell">{item.snapshot_count ?? item.snapshots?.length ?? 0}</td>
                <td className="hidden p-3 font-mono text-xs text-muted-foreground lg:table-cell">{item.last_crawled?.split("T")[0] || "—"}</td>
                <td className="p-3"><div className="flex justify-end gap-1">
                  <Button size="sm" variant="outline" aria-label={`Read ${item.domain}`} onClick={()=>onOpenDocReader(item.domain)}><BookOpen className="h-4 w-4"/><span className="hidden sm:inline">Read</span></Button>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild><Button variant="ghost" size="icon" aria-label={`Actions for ${item.domain}`}><MoreHorizontal/></Button></DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onSelect={()=>handleStartRename(item.domain)}><Pencil className="mr-2 h-4 w-4"/>Rename</DropdownMenuItem>
                      <DropdownMenuItem onSelect={()=>onSelectExport(item.domain)}><FileUp className="mr-2 h-4 w-4"/>Export formats</DropdownMenuItem>
                      {folderPath && <DropdownMenuItem onSelect={()=>void handleOpenFolder(folderPath)}><FolderOpen className="mr-2 h-4 w-4"/>Open folder</DropdownMenuItem>}
                      <DropdownMenuSeparator/>
                      <DropdownMenuItem className="text-destructive" onSelect={()=>handleDelete(item.domain)}><Trash2 className="mr-2 h-4 w-4"/>Delete</DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div></td>
              </tr>
            )
          })}
          </tbody></table>
        </div>
      )}

      <AlertDialog
        open={pendingDelete !== null}
        onOpenChange={(open) => {
          if (!open && !isDeleting) {
            setPendingDelete(null)
          }
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {pendingDelete?.kind === "batch"
                ? "Delete Selected Documentation Sets"
                : "Delete Documentation Set"}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {pendingDelete?.kind === "batch"
                ? `Are you sure you want to delete ${pendingDelete.domains.length} documentation set${pendingDelete.domains.length === 1 ? "" : "s"} from your library?`
                : pendingDelete?.kind === "single"
                ? `Are you sure you want to delete ${pendingDelete.domain} from your local library?`
                : ""}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isDeleting}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={isDeleting}
              onClick={(e) => {
                e.preventDefault()
                void executePendingDelete()
              }}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {isDeleting ? "Deleting..." : "Delete"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
