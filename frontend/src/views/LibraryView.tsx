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
  Check,
  Pencil,
  Edit3,
  X,
  CheckSquare,
  Square,
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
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

  const handleOpenFolder = (folderPath?: string) => {
    if (folderPath) {
      pyApi.openFolder(folderPath)
      toast.info("Opened documentation folder")
    }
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
    <div className="flex-1 overflow-y-auto p-8 max-w-7xl mx-auto w-full space-y-6 animate-in fade-in-50 duration-300">
      {/* Rename Dialog Modal */}
      {renamingDomain && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 animate-in fade-in duration-150">
          <div className="relative w-full max-w-md border border-border bg-card p-6 animate-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Edit3 className="h-5 w-5 text-primary" strokeWidth={1.5} />
                <h3 className="text-base font-semibold text-foreground">Rename Documentation Project</h3>
              </div>
              <button
                onClick={() => setRenamingDomain(null)}
                aria-label="Close rename dialog"
                className="p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
              >
                <X className="h-4 w-4" strokeWidth={1.5} />
              </button>
            </div>

            <p className="text-xs text-muted-foreground mb-4">
              Enter a new folder/domain identifier for <span className="font-mono text-foreground font-semibold">{renamingDomain}</span>. This updates your local storage and search index.
            </p>

            <div className="space-y-4">
              <div>
                <label className="text-xs font-medium text-foreground mb-1.5 block">
                  New Project Identifier
                </label>
                <Input
                  value={renameInput}
                  onChange={(e) => setRenameInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Escape") {
                      setRenamingDomain(null)
                      return
                    }
                    onEnterSubmit(e, handleSaveRename)
                  }}
                  autoFocus
                  placeholder="e.g. docs.myproject.com or my-framework-docs"
                  className="font-mono text-xs h-9"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setRenamingDomain(null)}
                  disabled={isRenaming}
                  className="h-8 text-xs"
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  onClick={handleSaveRename}
                  disabled={isRenaming || !renameInput.trim()}
                  className="h-8 text-xs font-semibold bg-primary text-primary-foreground hover:bg-primary/90"
                >
                  {isRenaming ? "Renaming..." : "Save Name"}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-foreground flex items-center gap-2">
              <Library className="h-6 w-6 text-primary" strokeWidth={1.5} />
              <span>Document Library</span>
            </h1>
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
              placeholder="Filter library..."
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="pl-9 pr-7 h-9 text-xs bg-background/80 font-mono"
            />
            {filter && (
              <button
                onClick={() => setFilter("")}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                <X className="h-3 w-3" strokeWidth={1.5} />
              </button>
            )}
          </div>

          <div className="flex items-center gap-1.5 bg-background/80 border border-border p-1">
            <ArrowUpDown className="h-3.5 w-3.5 text-muted-foreground ml-1" strokeWidth={1.5} />
            <select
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
        <Card className="border-primary/40 bg-primary/10 p-3.5 flex items-center justify-between gap-3 animate-in slide-in-from-top-2">
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              onClick={handleSelectAll}
              className="h-8 text-xs bg-background/80"
            >
              {selectedDomains.length === filteredAndSorted.length ? "Deselect All" : `Select All (${filteredAndSorted.length})`}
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
          description={filter ? `No library items match "${filter}". Clear your search query to see all sets.` : "Capture documentation from the Capture Studio to build your offline library."}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredAndSorted.map((item) => {
            const pageCount = item.pages ?? item.pages_count ?? 0
            const folderPath = item.path || item.folder || ""
            const isSelected = selectedDomains.includes(item.domain)
            return (
              <Card
                key={item.domain}
                className={`sheet-card flex flex-col justify-between group transition-colors ${
                  isSelected ? "border-primary bg-primary/10" : "hover:border-primary/50"
                }`}
              >
                <CardHeader className="p-5 pb-3">
                  <div className="flex items-start justify-between gap-2.5">
                    <div className="flex items-center gap-3 overflow-hidden">
                      {isBatchMode ? (
                        <button
                          onClick={() => toggleSelectDomain(item.domain)}
                          className="flex h-8 w-8 shrink-0 items-center justify-center border border-border bg-background"
                        >
                          {isSelected ? <Check className="h-4 w-4 text-primary" strokeWidth={1.5} /> : null}
                        </button>
                      ) : (
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center bg-primary/10 text-primary border border-primary/20">
                          <BookOpen className="h-4 w-4" strokeWidth={1.5} />
                        </div>
                      )}
                      <div className="overflow-hidden">
                        <h4 className="font-semibold text-sm text-foreground truncate font-mono" title={item.domain}>
                          {item.title && item.title !== item.domain ? item.title : item.domain}
                        </h4>
                        <div className="flex items-center gap-1.5 mt-1">
                          <span className="text-xs text-muted-foreground font-mono truncate max-w-[130px]">{item.domain}</span>
                          <Badge variant="outline" className={`text-xs uppercase font-mono tracking-wider h-4 px-1.5 py-0 ${getProviderBadgeStyle(item.provider)}`}>
                            {item.provider || "generic"}
                          </Badge>
                        </div>
                      </div>
                    </div>

                    <Badge variant="secondary" className="text-xs font-mono tabular-nums shrink-0 bg-muted/60">
                      {pageCount} pages
                    </Badge>
                  </div>
                </CardHeader>

                <CardContent className="p-5 pt-0 space-y-4">
                  {/* Meta details */}
                  <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground pt-3 border-t border-border/40">
                    <div className="flex items-center gap-1.5 truncate">
                      <HardDrive className="h-3.5 w-3.5 text-muted-foreground/70" strokeWidth={1.5} />
                      <span className="font-mono tabular-nums">{formatBytes(item.size_bytes || 0)}</span>
                    </div>
                    <div className="flex items-center gap-1.5 truncate">
                      <Layers className="h-3.5 w-3.5 text-muted-foreground/70" strokeWidth={1.5} />
                      <span className="font-mono tabular-nums">{item.snapshot_count ?? item.snapshots?.length ?? 0} Snapshots</span>
                    </div>
                    <div className="col-span-2 flex items-center gap-1.5 truncate text-xs text-muted-foreground/80">
                      <Calendar className="h-3.5 w-3.5 text-muted-foreground/70" strokeWidth={1.5} />
                      <span className="font-mono tabular-nums">{item.last_crawled || "Recently captured"}</span>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-2 pt-3 border-t border-border/40">
                    <Button
                      variant="default"
                      size="sm"
                      onClick={() => onOpenDocReader(item.domain)}
                      className="flex-1 h-8 text-xs font-medium gap-1.5 bg-primary text-primary-foreground hover:bg-primary/90 interactive-scale"
                    >
                      <BookOpen className="h-3.5 w-3.5" strokeWidth={1.5} />
                      <span>Read in Studio</span>
                    </Button>

                    <Button
                      variant="outline"
                      size="icon"
                      onClick={() => handleStartRename(item.domain)}
                      className="h-8 w-8 text-muted-foreground hover:text-foreground border-border interactive-scale"
                      title="Rename project"
                    >
                      <Pencil className="h-3.5 w-3.5" strokeWidth={1.5} />
                    </Button>

                    <Button
                      variant="outline"
                      size="icon"
                      onClick={() => onSelectExport(item.domain)}
                      className="h-8 w-8 text-muted-foreground hover:text-foreground border-border interactive-scale"
                      title="Export to RAG / PDF / JSONL"
                    >
                      <FileUp className="h-3.5 w-3.5" strokeWidth={1.5} />
                    </Button>

                    {folderPath && (
                      <Button
                        variant="outline"
                        size="icon"
                        onClick={() => handleOpenFolder(folderPath)}
                        className="h-8 w-8 text-muted-foreground hover:text-foreground border-border interactive-scale"
                        title="Open documentation folder"
                      >
                        <FolderOpen className="h-3.5 w-3.5" strokeWidth={1.5} />
                      </Button>
                    )}

                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleDelete(item.domain)}
                      className="h-8 w-8 text-muted-foreground hover:text-destructive hover:bg-destructive/10 interactive-scale"
                      title="Delete domain"
                    >
                      <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )
          })}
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
