import { useState } from "react"
import { ArrowDownToLine, ArrowRight, BookOpen, CheckCircle2, CircleAlert, Clipboard, ExternalLink, FileText, GitCompare, Globe2, Layers3, ListChecks, Loader2, Plus, Settings2, Square, Trash2, Terminal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Switch } from "@/components/ui/switch"
import { pyApi, type CaptureRunSummary } from "@/lib/bridge"
import { canonicalDomainFromUrl } from "@/lib/flow"
import { normalizeCaptureUrl } from "@/lib/captureJob"
import { useCaptureConfig } from "./hooks/useCaptureConfig"
import type { useCaptureStream } from "./hooks/useCaptureStream"
import { LiveLogStream } from "./components/LiveLogStream"
import type { LogEntry } from "./types"
import { toast } from "sonner"

export interface CaptureStudioProps {
  controller: ReturnType<typeof useCaptureStream>
  onOpenDocReader: (domain: string) => void
  onOpenDiff?: (domain: string) => void
  onOpenExport?: (domain: string) => void
}

const outcomes: Record<string, string> = {
  running: "Capturing", cancelling: "Cancellation requested", completed: "Captured",
  partial: "Partial result", failed: "Failed", cancelled: "Cancelled",
}

function ResultRow({ result, onOpenDocReader, onOpenDiff, onOpenExport, onRetry }: {
  result: CaptureRunSummary
  onRetry?: () => void
  onOpenDocReader: (domain: string) => void
  onOpenDiff?: (domain: string) => void
  onOpenExport?: (domain: string) => void
}) {
  const domain = canonicalDomainFromUrl(result.url)
  const saved = Boolean(result.library_path || result.book_file || result.partial_path || result.report_path)
  const good = result.outcome === "completed"
  return (
    <details className="rounded-md border bg-card px-4 py-3">
      <summary className="flex cursor-pointer flex-wrap items-center gap-3 text-sm">
        {good ? <CheckCircle2 aria-hidden className="h-4 w-4 text-success" /> : <CircleAlert aria-hidden className="h-4 w-4 text-muted-foreground" />}
        <span className="min-w-0 flex-1 break-all font-medium">{domain || result.url}</span>
        <Badge variant="outline">{outcomes[result.outcome || "failed"] || "Result"}</Badge>
        <span className="font-mono text-xs">{result.pages_captured ?? 0} pages</span>
      </summary>
      <div className="mt-3 space-y-3 border-t pt-3 text-sm">
        <p className="break-all text-muted-foreground">{result.url}</p>
        {result.error && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 p-3 text-destructive">{result.error}</p>}
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {[["Failed", result.pages_failed ?? result.stats?.failed], ["Skipped", result.skipped], ["Revalidated", result.pages_revalidated], ["Retained", result.pages_retained]].map(([label, value]) => <div key={String(label)} className="rounded-md border p-2"><span className="block text-xs text-muted-foreground">{label}</span><span className="font-mono">{value ?? "—"}</span></div>)}
        </div>
        {result.warnings && result.warnings.length > 0 && <ul className="list-disc space-y-1 break-words pl-5 text-muted-foreground">{result.warnings.map((warning, i) => <li key={i}>{warning}</li>)}</ul>}
        {!!result.failed_urls?.length && <details><summary className="cursor-pointer font-medium">Failed URLs ({result.failed_urls.length})</summary><ul className="mt-2 space-y-2">{result.failed_urls.map(([url, error], i) => <li key={i} className="break-all border-b pb-1 text-xs"><div>{url}</div><p className="text-muted-foreground">{error}</p></li>)}</ul></details>}
        {onRetry && <div className="flex flex-wrap items-center gap-2"><Button size="sm" variant="outline" onClick={onRetry}>Retry source</Button><p className="text-xs text-muted-foreground">Runs the source again with its original settings. Previously saved versions are kept according to your snapshot settings.</p></div>}
        {saved && <div className="space-y-2">
          {result.library_path && <p className="break-all font-mono text-xs">Library: {result.library_path}</p>}
          {result.local_path && <p className="break-all font-mono text-xs">Local: {result.local_path}</p>}
          {result.partial_path && <p className="break-all rounded-md border p-2 text-xs">Partial capture kept separately: <span className="font-mono">{result.partial_path}</span>. Existing active library was not replaced.</p>}
          {result.report_path && <p className="break-all font-mono text-xs">Capture report: {result.report_path}</p>}
          {result.book_file && <p className="break-all font-mono text-xs text-muted-foreground">Document: {result.book_file}</p>}
          <div className="flex flex-wrap gap-2">
            {result.library_path && <><Button size="sm" onClick={() => onOpenDocReader(domain)}><BookOpen /> Open reader</Button>{onOpenDiff && <Button size="sm" variant="outline" onClick={() => onOpenDiff(domain)}><GitCompare /> History</Button>}{onOpenExport && <Button size="sm" variant="outline" onClick={() => onOpenExport(domain)}><ArrowDownToLine /> Export</Button>}</>}
            {result.report_path && <Button variant="outline" size="sm" onClick={async () => {
              try { const res = await pyApi.openFile(result.report_path!); if (!res.success) throw new Error(res.error || "Could not open report") }
              catch (e) { toast.error(e instanceof Error ? e.message : "Could not open report") }
            }}><FileText/>Open report</Button>}
            {result.book_file && <Button variant="outline" size="sm" onClick={async () => {
              try { const res = await pyApi.openFile(result.book_file!); if (!res.success) throw new Error(res.error || "Could not open document") }
              catch (e) { toast.error(e instanceof Error ? e.message : "Could not open document") }
            }}><ExternalLink /> Open file</Button>}
          </div>
        </div>}
      </div>
    </details>
  )
}

export function CaptureStudio({ controller, onOpenDocReader, onOpenDiff, onOpenExport }: CaptureStudioProps) {
  const [mode, setMode] = useState<"single" | "batch">("single")
  const [batchUrls, setBatchUrls] = useState<string[]>([])
  const [batchInput, setBatchInput] = useState("")
  const [configOpen, setConfigOpen] = useState(false)
  const [autoScroll, setAutoScroll] = useState(true)
  const [clearedAt, setClearedAt] = useState<{job: string; seq: number} | null>(null)
  const config = useCaptureConfig()
  const { job, busy, connected } = controller
  const activeMode = busy && job ? job.mode : mode
  const optionsInvalid = config.workers < 1 || config.workers > 32 || !Number.isInteger(config.workers)
    || config.timeout <= 0 || config.timeout > 300 || !Number.isFinite(config.timeout)
    || (config.maxPages !== "" && (!Number.isInteger(Number(config.maxPages)) || Number(config.maxPages) <= 0))
    || (config.renderSpa && config.renderAvailable !== true)
  const effective = busy && job ? job.options : config.getApiOptions()
  const preflightBlocked = activeMode === "single" && config.preflight?.success === false
  const sources = activeMode === "batch" ? batchUrls : config.normalized.url ? [config.normalized.url] : []
  const canStart = connected && !busy && sources.length > 0 && !config.detecting && !preflightBlocked && !optionsInvalid
  const addSources = () => {
    const lines = batchInput.split(/\r?\n/).map(s => s.trim()).filter(Boolean)
    if (!lines.length) return
    const checked = lines.map(normalizeCaptureUrl)
    const invalid = checked.findIndex(item => !item.url)
    if (invalid >= 0) { toast.error(`Line ${invalid + 1}: ${checked[invalid].error}`); return }
    const combined = [...new Set([...batchUrls, ...checked.map(item => item.url!)])]
    if (combined.length > 100) { toast.error("A batch supports at most 100 sources."); return }
    setBatchUrls(combined)
    setBatchInput("")
  }
  const logs: LogEntry[] = controller.logs.filter(event => !clearedAt || clearedAt.job !== job?.id || (event.sequence ?? 0) > clearedAt.seq).map(event => ({
    id: String(event.sequence ?? 0), time: event.observed_at ? new Date(event.observed_at * 1000).toLocaleTimeString() : "",
    level: event.kind === "failed" ? "error" : event.kind, message: event.message || event.title || "", url: event.url, title: event.title,
  }))
  const progress = job?.progress
  const committedPages = job?.pages_captured ?? job?.results.reduce((sum, r) => sum + (r.pages_captured || 0), 0) ?? 0
  const ongoingPercent = typeof progress?.percent === "number" ? Math.min(99, Math.max(0, progress.percent)) : null
  const state = job?.state
  const selectedCount = busy && job ? job.urls.length : sources.length
  const stageIndex = !job ? 0 : busy ? (progress?.kind === "written" ? 2 : 1) : job.results.some(r => r.book_file || r.library_path) ? 3 : -1

  return (
    <div className="mx-auto w-full max-w-[1500px] space-y-5 p-4 sm:p-7">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="sheet-label text-primary">YOUR WORKSPACE / CAPTURE</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Capture workbench</h1>
          <p className="mt-1 text-sm text-muted-foreground">Turn public documentation into a local, source-linked library.</p>
        </div>
        <Badge variant="outline" className="h-8 gap-2 px-3">{connected ? <CheckCircle2 className="h-3.5 w-3.5 text-success" /> : <CircleAlert className="h-3.5 w-3.5" />}{connected ? "Local bridge connected" : "Connection unavailable"}</Badge>
      </header>

      {!connected && <div role="status" className="rounded-md border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive">Live status is unavailable. Existing job information is preserved; start and cancel remain disabled until reconnection. {controller.error}</div>}

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1.55fr)_minmax(280px,1fr)]">
        <section className="sheet-panel min-w-0 space-y-4 rounded-lg p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div><h2 className="text-base font-semibold">Choose a source</h2><p className="mt-0.5 text-xs text-muted-foreground">One URL or a sequential queue.</p></div>
            <div className="flex rounded-md border bg-background p-1" role="group" aria-label="Capture mode">
              <Button size="sm" variant={activeMode === "single" ? "secondary" : "ghost"} disabled={busy} aria-pressed={activeMode === "single"} onClick={() => setMode("single")}>Single URL</Button>
              <Button size="sm" variant={activeMode === "batch" ? "secondary" : "ghost"} disabled={busy} aria-pressed={activeMode === "batch"} onClick={() => setMode("batch")}>Batch queue</Button>
            </div>
          </div>
          {activeMode === "single" ? (
            <div className="space-y-2">
              <label htmlFor="capture-url" className="text-sm font-medium">Documentation URL</label>
              <div className="flex flex-wrap items-center gap-2">
                <div className="relative min-w-[180px] flex-1"><Globe2 className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" aria-hidden/><Input id="capture-url" className="h-11 pl-10 font-mono text-sm" value={busy && job?.current_url ? job.current_url : config.url} onChange={event => config.setUrl(event.target.value)} disabled={busy} autoComplete="off" placeholder="https://docs.example.com" aria-invalid={!!config.url && !config.normalized.url} aria-describedby="capture-url-hint" /></div>
                <Button variant="outline" className="h-11" aria-label="Paste documentation URL" disabled={busy} onClick={async () => { try { config.setUrl((await navigator.clipboard.readText()).trim()) } catch { toast.error("Clipboard access unavailable") } }}><Clipboard /></Button>
                <Button variant="outline" className="h-11" disabled={busy || config.detecting || !config.normalized.url || !connected} onClick={() => void config.checkSource()}>{config.detecting ? <Loader2 className="animate-spin" /> : <ListChecks />} Check source</Button>
              </div>
              <p id="capture-url-hint" className="break-all text-xs text-muted-foreground">{busy && job?.current_url ? `Active: ${job.current_url}` : config.url && !config.normalized.url ? config.normalized.error : config.normalized.url ? `Target: ${config.normalized.url}` : "Bare public hostnames use HTTPS. Source eligibility is checked before capture."}</p>
              {config.preflight && !busy && <div role="status" className={`rounded-md border p-3 text-sm ${config.preflight.success ? "bg-background" : "border-destructive/30 text-destructive"}`}>
                {config.preflight.success ? <>
                  <p className="font-medium">Provider: {config.preflight.provider || "generic"}</p>
                  <p className="mt-1 text-xs text-muted-foreground">{config.preflight.evidence || "Source preflight completed; capture will recheck eligibility."}</p>
                  {config.preflight.site_versions?.length ? <div className="mt-2 flex flex-wrap gap-2">{config.preflight.site_versions.map(version => <Button key={version} size="sm" variant={config.selectedVersions.includes(version) ? "secondary" : "outline"} aria-pressed={config.selectedVersions.includes(version)} onClick={() => config.toggleVersion(version)}>{version}</Button>)}</div> : null}
                </> : <p>Source check failed: {config.preflight.error || "No confirmed response"}.</p>}
              </div>}
            </div>
          ) : (
            <div className="space-y-2">
              {!busy && <><label htmlFor="batch-sources" className="text-sm font-medium">URLs (one per line)</label><textarea id="batch-sources" rows={3} value={batchInput} onChange={event => setBatchInput(event.target.value)} className="w-full rounded-md border bg-background p-3 font-mono text-sm" placeholder={"https://docs.example.com\nhttps://other.example.com/docs"} /><Button variant="outline" onClick={addSources}><Plus /> Add URLs</Button></>}
              <div className="max-h-48 overflow-y-auto divide-y rounded-md border" aria-label="Batch queue">
                {(busy && job ? job.urls : batchUrls).map((url, idx) => <div key={url} className="flex items-start gap-3 p-2 text-sm"><span className="font-mono text-xs text-muted-foreground">{idx+1}</span><span className="flex-1 break-all">{url}</span>{busy && job ? <Badge variant="outline">{job.results[idx]?.outcome || (job.index === idx ? "Running" : "Queued")}</Badge> : <Button variant="ghost" size="icon" className="h-8 w-8" aria-label={`Remove ${url}`} onClick={() => setBatchUrls(prev => prev.filter(item => item !== url))}><Trash2 /></Button>}</div>)}
                {!busy && !batchUrls.length && <p className="p-3 text-xs text-muted-foreground">Queue is empty. Add up to 100 distinct documentation URLs.</p>}
              </div>
            </div>
          )}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border bg-background/50 p-3">
            <div className="min-w-0"><p className="text-sm font-medium">Capture settings</p><p className="text-xs text-muted-foreground">{effective.max_pages == null ? "All eligible pages" : `${effective.max_pages} pages max per source`} · {String(effective.workers)} workers · {effective.output_mode === "both" ? "Library + local" : String(effective.output_mode)} · {effective.render ? "Browser rendering" : "HTTP reader"}</p></div>
            <Button variant="outline" size="sm" disabled={busy} aria-expanded={configOpen} onClick={() => setConfigOpen(v => !v)}><Settings2 /> Advanced pipeline</Button>
          </div>
          {config.configError && <p role="status" className="text-sm text-destructive">{config.configError}</p>}
          {config.defaultsChanged && !configOpen && <p role="status" className="text-xs text-muted-foreground">Preferences changed. Open Advanced pipeline to apply saved defaults to this draft.</p>}
          {configOpen && <div className="space-y-4 border-t pt-4">
            <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-medium">Advanced pipeline studio</h3><Button variant="ghost" size="sm" disabled={busy} onClick={() => void config.reloadDefaults()}>Use saved defaults</Button></div>
            {config.defaultsChanged && <p className="text-xs text-muted-foreground">Saved preferences changed. Use saved defaults to apply them to this draft; an active run is never changed.</p>}
            {config.configInfo && <p className="text-xs text-muted-foreground">Saved defaults: {config.configInfo.sources?.length || 0} configuration files; draft overrides are shown above.</p>}
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="space-y-1 text-sm">Maximum pages<Input type="number" min={1} value={config.maxPages} onChange={event => config.setMaxPages(event.target.value === "" ? "" : Number(event.target.value))} disabled={busy} placeholder="All" /></label>
              <label className="space-y-1 text-sm">Workers<Input type="number" min={1} max={32} value={config.workers} onChange={event => config.setWorkers(Number(event.target.value))} disabled={busy} /></label>
              <label className="space-y-1 text-sm">Timeout (seconds)<Input type="number" min={1} max={300} value={config.timeout} onChange={event => config.setTimeout(Number(event.target.value))} disabled={busy} /></label>
              <label className="space-y-1 text-sm sm:col-span-2">Path scope<Input value={config.pathScope} onChange={event=>config.setPathScope(event.target.value)} placeholder="/docs/, /api/" disabled={busy} /></label>
              <label className="space-y-1 text-sm">Save to<select className="h-9 w-full rounded-md border bg-background px-2 text-sm" value={config.outputMode} onChange={event => config.setOutputMode(event.target.value as "library"|"local"|"both")} disabled={busy}><option value="library">Library</option><option value="local">Local files</option><option value="both">Both</option></select></label>
              <label className="space-y-1 text-sm sm:col-span-3">Excluded paths<Input value={config.excludePaths} onChange={event=>config.setExcludePaths(event.target.value)} placeholder="/archive/" disabled={busy}/></label>
            </div>
            <div className="flex flex-wrap gap-2"><Button variant="outline" size="sm" disabled={busy} onClick={() => config.setMaxPages(20)}>Quick test · 20 pages</Button><Button variant="outline" size="sm" disabled={busy} onClick={() => config.setMaxPages("")}>No page limit</Button></div>
            <div className="space-y-3 text-sm">
              <label className="flex items-center gap-2"><Switch checked={config.renderSpa} onCheckedChange={config.setRenderSpa} disabled={busy || config.renderAvailable !== true}/> Browser rendering <span className="text-xs text-muted-foreground">{config.renderAvailable === true ? "Installed" : "Not verified / unavailable"}</span></label>
              <label className="flex items-center gap-2"><Switch checked={config.snapshot} onCheckedChange={config.setSnapshot} disabled={busy}/> Keep version snapshots</label>
              <label className="flex items-center gap-2"><Switch checked={config.fullRefresh} onCheckedChange={config.setFullRefresh} disabled={busy}/> Full refresh (re-fetch eligible pages)</label>
            </div>
          </div>}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-4">
            <p className="text-xs text-muted-foreground">{optionsInvalid ? "Review capture settings and rendering readiness." : busy ? "One owned capture is active." : config.maxPages === "" ? "No page limit. Use a quick test for unfamiliar sites." : `${selectedCount} source${selectedCount === 1 ? "" : "s"} ready.`}</p>
            {busy
              ? <Button variant="outline" className="border-destructive text-destructive" disabled={!connected || controller.actionPending || state === "cancelling"} onClick={() => void controller.cancel()}><Square />{state === "cancelling" ? "Cancelling…" : job?.mode === "batch" ? "Cancel Batch" : "Cancel capture"}</Button>
              : <Button className="h-11 px-5" disabled={!canStart} onClick={() => void controller.start(sources, config.getApiOptions(), activeMode)}>{activeMode === "batch" ? "Run Batch" : "Start capture"} <ArrowRight /></Button>}
          </div>
        </section>

        <section className="sheet-panel min-w-0 space-y-4 rounded-lg p-4 sm:p-5" aria-label="Capture status">
          <div className="flex items-start justify-between"><div><h2 className="text-base font-semibold">Capture status</h2><p className="mt-0.5 text-xs text-muted-foreground">Actual engine events and saved results.</p></div><Badge variant="outline">{state ? outcomes[state] : "Idle"}</Badge></div>
          <ol className="space-y-2" aria-label="Capture stages">
            {[[Globe2, "Source", "Public URL & scope"], [Layers3, "Capture", "Discover and extract"], [ListChecks, "Verify", "Write outputs & provenance"], [BookOpen, "Output", "Saved document set"]].map(([Icon, title, detail], i) => { const Mark = Icon as typeof Globe2; return <li key={String(title)} className={`flex items-center gap-3 rounded-md border p-3 ${stageIndex === i ? "border-primary/50 bg-primary/5" : ""}`}><div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border bg-background"><Mark className="h-4 w-4 text-muted-foreground" /></div><div className="min-w-0 flex-1"><p className="text-sm font-medium">{String(title)}</p><p className="text-xs text-muted-foreground">{String(detail)}</p></div>{stageIndex === i && <Badge variant="outline">Current</Badge>}</li> })}
          </ol>
          <div aria-live="polite" aria-atomic="true" className="rounded-md border bg-background p-3 text-sm">
            <p className="break-all font-medium">{job?.current_url || (state ? outcomes[state] : "No capture running")}</p>
            {busy && job && <><p className="my-1 text-xs text-muted-foreground">Source {job.index + 1} of {job.urls.length}{ongoingPercent !== null ? " · estimated discovery progress" : " · discovering content"}</p>
              <div className="h-2 w-full overflow-hidden rounded bg-muted" role="progressbar" aria-label="Capture progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={ongoingPercent ?? undefined}><div className="h-full rounded bg-primary transition-[width]" style={{width: ongoingPercent === null ? "0%" : `${ongoingPercent}%`}} /></div>
            </>}
            <div className="mt-3 grid grid-cols-3 gap-2">
              {[[committedPages, "Saved"], [progress?.downloaded ?? 0, "Fetched"], [progress?.failed ?? 0, "Failed"]].map(([count, label]) => <div key={String(label)}><span className="block font-mono text-xl font-semibold tabular-nums">{count}</span><span className="text-xs text-muted-foreground">{label}</span></div>)}
            </div>
          </div>
          {!job && <p className="text-xs text-muted-foreground">Start a source to see capture and output evidence here.</p>}
          {job?.mode === "batch" && <p className="text-xs text-muted-foreground">{job.results.length} of {job.urls.length} processed · {job.results.filter(r=>r.outcome==="completed").length} complete · {job.results.filter(r=>r.outcome==="partial").length} partial · {job.results.filter(r=>r.outcome==="failed").length} failed</p>}
        </section>
      </div>
      {!!job?.results.length && <section className="space-y-2" aria-label="Capture results"><div className="flex items-center gap-2"><FileText className="h-4 w-4 text-primary"/><h2 className="font-semibold">Results & outputs</h2></div>{job.results.map((result,i) => <ResultRow key={`${job.id}-${i}`} result={result} onRetry={connected && !busy && ["partial", "failed", "cancelled"].includes(result.outcome || "") ? () => void controller.retrySource(job.id, i) : undefined} onOpenDocReader={onOpenDocReader} onOpenDiff={onOpenDiff} onOpenExport={onOpenExport} />)}</section>}
      <details className="sheet-panel rounded-lg p-4"><summary className="flex cursor-pointer items-center gap-2 text-sm font-medium"><Terminal className="h-4 w-4" /> Live engine log <Badge variant="outline">{logs.length}</Badge></summary><div className="mt-3"><LiveLogStream logs={logs} autoScroll={autoScroll} setAutoScroll={setAutoScroll} onClear={()=>{if(job)setClearedAt({job:job.id,seq:controller.logs[controller.logs.length-1]?.sequence??0})}}/></div></details>
    </div>
  )
}
export default CaptureStudio
