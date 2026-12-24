import { useState, useEffect, useRef } from "react"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { BookOpen, Copy, Check, FileText, FolderOpen, GitCompare, ArrowDownToLine, Search } from "lucide-react"
import { pyApi, type LibraryDocResponse, type LibraryPageEntry } from "@/lib/bridge"
import { toast } from "sonner"
import { MarkdownViewer } from "@/components/MarkdownViewer"

interface DocReaderModalProps {
  domain: string | null
  sourceUrl?: string
  theme?: "dark" | "light"
  onClose: () => void
  onOpenHistory?: (domain: string) => void
  onOpenExport?: (domain: string) => void
}
function comparableUrl(raw: string): string {
  try { const url = new URL(raw); url.hash = ""; url.pathname = url.pathname.replace(/\/+$/, "") || "/"; return url.toString() }
  catch { return raw }
}
function findPage(pages: LibraryPageEntry[], source: string) {
  const exact = pages.filter(page => page.source_url === source)
  if (exact.length === 1) return exact[0]
  if (exact.length > 1) return undefined
  const matches = pages.filter(page => page.source_url && comparableUrl(page.source_url) === comparableUrl(source))
  return matches.length === 1 ? matches[0] : undefined
}

export function DocReaderModal({ domain, sourceUrl, theme, onClose, onOpenHistory, onOpenExport }: DocReaderModalProps) {
  const [docData, setDocData] = useState<LibraryDocResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<LibraryPageEntry | null>(null)
  const [fileContent, setFileContent] = useState("")
  const [filter, setFilter] = useState("")
  const [copied, setCopied] = useState(false)
  const sequence = useRef(0)
  const copyTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => {
    const id = ++sequence.current
    let cancelled = false
    async function load() {
      setDocData(null)
      setSelected(null)
      setFileContent("")
      setFilter("")
      setCopied(false)
      setError(null)
      if (!domain) return
      setLoading(true)
      try {
        const response = await pyApi.getLibraryDoc(domain)
        if (cancelled || id !== sequence.current) return
        if (!response.success) throw new Error(response.error || "Could not load document")
        setDocData(response)
        if (sourceUrl) {
          const page = findPage(response.pages || [], sourceUrl)
          if (!page) {
            setError("The exact source page is unavailable in this capture. Choose a saved page or open the full document.")
            return
          }
          setSelected(page)
          const result = await pyApi.readFile(page.path)
          if (cancelled || id !== sequence.current) return
          if (!result.success) throw new Error(result.error || "Could not read source page")
          setFileContent(result.content || "")
        } else setFileContent(response.content || "")
      } catch (err) {
        if (!cancelled && id === sequence.current) setError(err instanceof Error ? err.message : "Reader unavailable")
      } finally {
        if (!cancelled && id === sequence.current) setLoading(false)
      }
    }
    void load()
    return () => { cancelled = true; ++sequence.current; clearTimeout(copyTimer.current) }
  }, [domain, sourceUrl])

  const selectPage = async (page: LibraryPageEntry | null) => {
    const id = ++sequence.current
    setSelected(page)
    setError(null)
    setFileContent("")
    setCopied(false)
    clearTimeout(copyTimer.current)
    if (!page) { setFileContent(docData?.content || ""); setLoading(false); return }
    setLoading(true)
    try {
      const result = await pyApi.readFile(page.path)
      if (id !== sequence.current) return
      if (!result.success) throw new Error(result.error || "Could not read page")
      setFileContent(result.content || "")
    } catch (err) {
      if (id === sequence.current) setError(err instanceof Error ? err.message : "Page unavailable")
    } finally {
      if (id === sequence.current) setLoading(false)
    }
  }
  const copy = async () => {
    const id = sequence.current
    try {
      await navigator.clipboard.writeText(fileContent)
      if (id !== sequence.current) return
      setCopied(true)
      clearTimeout(copyTimer.current)
      copyTimer.current = setTimeout(() => setCopied(false), 1800)
      toast.success("Markdown copied")
    } catch { toast.error("Clipboard access failed") }
  }
  const openFolder = async () => {
    if (!docData?.folder) return
    try {
      const result = await pyApi.openFolder(docData.folder)
      if (!result.success) throw new Error(result.error || "Could not open folder")
      toast.success("Opened document folder")
    } catch (err) { toast.error(err instanceof Error ? err.message : "Folder unavailable") }
  }
  const pages = docData?.pages || []
  const filteredPages = pages.filter(page => `${page.title} ${page.relpath} ${page.source_url || ""}`.toLowerCase().includes(filter.toLowerCase()))
  const pageName = selected?.relpath || docData?.book_name || "Full document"
  const safeSource = selected?.source_url && /^https?:\/\//i.test(selected.source_url) ? selected.source_url : undefined

  return <Dialog open={!!domain} onOpenChange={open => { if (!open) onClose() }}>
    <DialogContent className="flex h-[94dvh] max-h-[94dvh] w-[96vw] max-w-[1250px] min-w-0 flex-col gap-0 overflow-hidden rounded-lg bg-card p-0 sm:h-[88dvh]">
      <header className="space-y-3 border-b p-4 pr-12 sm:p-5 sm:pr-12">
        <div className="flex min-w-0 items-center gap-3"><BookOpen className="h-6 w-6 shrink-0 text-primary" aria-hidden /><div className="min-w-0"><DialogTitle className="break-words text-xl font-semibold tracking-tight">{domain || "Reader"}</DialogTitle><DialogDescription>Local captured document · {pages.length} individual pages</DialogDescription></div></div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" disabled={loading || !fileContent || !!error} onClick={()=>void copy()}>{copied ? <Check/> : <Copy/>}{copied ? "Copied" : "Copy Markdown"}</Button>
          <Button variant="outline" size="sm" disabled={!docData?.folder} onClick={()=>void openFolder()}><FolderOpen /> Folder</Button>
          {domain && onOpenHistory && <Button variant="outline" size="sm" disabled={!docData} onClick={()=>onOpenHistory(domain)}><GitCompare /> History & diff</Button>}
          {domain && onOpenExport && <Button variant="outline" size="sm" disabled={!docData} onClick={()=>onOpenExport(domain)}><ArrowDownToLine /> Export</Button>}
        </div>
      </header>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col md:flex-row">
        <aside aria-label="Document pages" className="flex max-h-[34vh] min-h-0 shrink-0 flex-col border-b bg-muted/15 md:max-h-none md:w-64 md:border-b-0 md:border-r">
          <div className="border-b p-3"><label htmlFor="reader-search" className="sr-only">Filter document pages</label><div className="relative"><Search aria-hidden className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground"/><Input id="reader-search" className="pl-9" value={filter} placeholder="Filter pages" onChange={event=>setFilter(event.target.value)}/></div></div>
          <div className="min-h-0 flex-1 space-y-1 overflow-y-auto p-2">
            <button type="button" aria-current={!selected ? "page" : undefined} onClick={()=>void selectPage(null)} className={`flex w-full items-center gap-2 rounded-md p-2 text-left text-sm ${!selected ? "bg-primary/10 font-semibold text-primary" : "hover:bg-muted"}`}><BookOpen className="h-4 w-4 shrink-0"/>Full document</button>
            {filteredPages.map(page=><button type="button" key={page.relpath} aria-current={selected?.relpath === page.relpath ? "page" : undefined} onClick={()=>void selectPage(page)} className={`flex w-full items-start gap-2 rounded-md p-2 text-left text-sm ${selected?.relpath === page.relpath ? "bg-primary/10 font-semibold text-primary" : "hover:bg-muted"}`}><FileText className="mt-0.5 h-4 w-4 shrink-0"/><span className="min-w-0 break-words">{page.title || page.relpath}</span></button>)}
          </div>
        </aside>
        <article className="flex min-h-0 min-w-0 flex-1 flex-col bg-background">
          {selected && <div className="space-y-1 border-b px-4 py-3 text-xs"><div className="flex flex-wrap items-center gap-2"><Badge variant="outline">Source provenance</Badge><span className="break-all font-mono text-muted-foreground">{pageName}</span></div>{safeSource ? <a href={safeSource} target="_blank" rel="noopener noreferrer" className="block break-all text-primary underline">{safeSource}</a> : <p className="text-muted-foreground">Source URL not recorded.</p>}<p className="break-all font-mono text-muted-foreground">Stored content hash: {selected.content_hash || "Not recorded"}</p></div>}
          {loading ? <div role="status" className="p-5 text-sm text-muted-foreground">Loading document…</div>
            : error ? <div role="alert" className="m-4 rounded-md border border-destructive/30 p-4 text-sm text-destructive">{error}</div>
            : <div className="min-h-0 flex-1 overflow-hidden"><MarkdownViewer content={fileContent} title={pageName} domain={domain || undefined} theme={theme} /></div>}
        </article>
      </div>
    </DialogContent>
  </Dialog>
}
