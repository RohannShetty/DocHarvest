import { useCallback, useEffect, useRef, useState } from "react"
import { Activity, CircleAlert, Clipboard, Lock, RefreshCw, Terminal } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { pyApi, type CaptureJobSnapshot, type CaptureRunSummary, type LockStatusResponse, type SystemInfoResponse } from "@/lib/bridge"
import { toast } from "sonner"

function RunDetails({ result }: { result: CaptureRunSummary }) {
  return <details className="rounded-md border bg-background p-3"><summary className="flex flex-wrap items-center gap-2 text-sm"><span className="min-w-0 flex-1 break-all font-medium">{result.url}</span><Badge variant="outline">{result.outcome || "Unknown"}</Badge><span className="font-mono text-xs">{result.pages_captured ?? 0} saved</span></summary><div className="mt-3 space-y-2 border-t pt-3 text-sm">
    {result.error && <p role="alert" className="text-destructive">{result.error}</p>}
    <p className="text-muted-foreground">Provider: {result.provider || "Unknown"} · {result.duration_s ?? "?"} seconds · {result.pages_failed ?? result.stats?.failed ?? "?"} failed · {result.skipped ?? "?"} skipped</p>
    {!!result.warnings?.length && <ul className="list-disc space-y-1 pl-5 text-muted-foreground">{result.warnings.map((warning,i)=><li key={i}>{warning}</li>)}</ul>}
    {!!result.failed_urls?.length && <ul className="space-y-1">{result.failed_urls.map(([url,error],i)=><li key={i} className="break-all border-b py-1 text-xs">{url}<p className="text-muted-foreground">{error}</p></li>)}</ul>}
    {result.library_path && <p className="break-all font-mono text-xs">Library: {result.library_path}</p>}
    {result.local_path && <p className="break-all font-mono text-xs">Local: {result.local_path}</p>}
    {result.partial_path && <p className="break-all font-mono text-xs">Isolated partial bundle: {result.partial_path}</p>}
    {result.report_path && <p className="break-all font-mono text-xs">Capture report: {result.report_path}</p>}
  </div></details>
}

export function DiagnosticsView() {
  const [sysInfo, setSysInfo] = useState<SystemInfoResponse | null>(null)
  const [locks, setLocks] = useState<LockStatusResponse | null>(null)
  const [jobs, setJobs] = useState<CaptureJobSnapshot[]>([])
  const [currentJob, setCurrentJob] = useState<CaptureJobSnapshot | null>(null)
  const [workerAlive, setWorkerAlive] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const seq = useRef(0)
  const refresh = useCallback(async () => {
    const id = ++seq.current
    setLoading(true)
    try {
      const [runtime, lockStatus, status] = await Promise.all([pyApi.getSystemInfo(), pyApi.getLockStatus(), pyApi.getCaptureStatus(null,0,true)])
      if (id !== seq.current) return
      if (!status.success || !lockStatus.success) throw new Error(status.error || lockStatus.error || "Diagnostics unavailable")
      setSysInfo(runtime)
      setLocks(lockStatus)
      setCurrentJob(status.job)
      setJobs([...(status.history || [])].reverse())
      setWorkerAlive(status.worker_alive)
      setError(null)
    } catch (err) { if (id === seq.current) setError(err instanceof Error ? err.message : "Diagnostics unavailable") }
    finally { if (id === seq.current) setLoading(false) }
  }, [])
  useEffect(()=>{ void refresh(); return ()=>{++seq.current} },[refresh])
  const clearInactive = async () => {
    try {
      const response = await pyApi.clearInactiveLocks()
      if (!response.success) throw new Error(response.error || "No locks cleared")
      toast.success(`Released ${response.cleared_locks ?? 0} inactive locks`)
      await refresh()
    } catch(err) { toast.error(err instanceof Error ? err.message : "Cleanup unavailable") }
  }
  const copyReport = async () => {
    try {
      // Diagnostics are explicitly copied on user request; no telemetry.
      const report = { version: sysInfo?.version, platform: sysInfo?.platform, worker_alive: workerAlive, current_job: currentJob, recent_jobs: jobs, active_locks: locks?.active_locks }
      await navigator.clipboard.writeText(JSON.stringify(report,null,2))
      toast.success("Copied local diagnostic snapshot")
    } catch { toast.error("Could not copy diagnostic report") }
  }
  return <div className="mx-auto w-full max-w-6xl space-y-5 p-4 sm:p-7">
    <header className="flex flex-wrap items-start justify-between gap-3"><div><p className="sheet-label text-primary">SYSTEM / EVIDENCE</p><h1 className="mt-2 text-3xl font-semibold tracking-tight">Diagnostics</h1><p className="mt-1 text-sm text-muted-foreground">Observed runtime, storage locks and recent capture outcomes.</p></div><div className="flex gap-2"><Button variant="outline" disabled={loading || !!error || !sysInfo} onClick={()=>void copyReport()}><Clipboard/>Copy report</Button><Button variant="outline" disabled={loading} onClick={()=>void refresh()}><RefreshCw/>Refresh</Button></div></header>
    {error && <p role="alert" className="rounded-md border border-destructive/30 p-3 text-sm text-destructive"><CircleAlert className="mr-2 inline h-4 w-4"/>{error}. Displayed details may be stale.</p>}
    <div className="grid gap-4 md:grid-cols-2">
      <section className="sheet-panel space-y-3 rounded-lg p-4"><h2 className="flex items-center gap-2 font-semibold"><Activity className="h-4 w-4 text-primary"/>Runtime</h2>{[["App version",sysInfo?.version],["Python",sysInfo?.python],["Platform",sysInfo?.platform],["Storage",sysInfo?.library_dir],["Capture worker",locks ? workerAlive ? "Running" : "Stopped" : undefined]].map(([label,value])=><div key={label} className="flex flex-wrap justify-between gap-2 border-t pt-2 text-sm"><span className="text-muted-foreground">{label}</span><span className="break-all font-mono text-xs">{value || "Unverified"}</span></div>)}</section>
      <section className="sheet-panel space-y-3 rounded-lg p-4"><div className="flex flex-wrap items-center justify-between gap-2"><h2 className="flex items-center gap-2 font-semibold"><Lock className="h-4 w-4 text-primary"/>Storage locks</h2><Button variant="outline" size="sm" onClick={()=>void clearInactive()} disabled={!locks?.success || workerAlive || !!error}>Clear inactive locks</Button></div><p className="text-xs text-muted-foreground">Cleanup never cancels a running capture or releases live locks.</p>{locks?.success ? locks.active_locks.length ? locks.active_locks.map(lock=><div className="rounded-md border p-2 text-sm" key={lock.domain}><p className="break-all font-medium">{lock.domain}</p><p className="font-mono text-xs text-muted-foreground">PID {lock.pid ?? "?"} · {lock.is_stale ? "Stale" : "Active"} · {lock.age_seconds ?? "?"}s</p></div>) : <p className="text-sm">No active locks observed.</p> : <p className="text-sm text-muted-foreground">Lock status unverified.</p>}</section>
    </div>
    <section className="sheet-panel space-y-3 rounded-lg p-4"><h2 className="flex items-center gap-2 font-semibold"><Terminal className="h-4 w-4 text-primary"/>Capture reports</h2><p className="text-xs text-muted-foreground">Latest 12 completed jobs in this app session; inspect result details to diagnose a source.</p>
      {currentJob && !jobs.some(job=>job.id===currentJob.id) && <div className="rounded-md border p-3"><p className="font-medium">Current job: {currentJob.state}</p>{currentJob.results.map((result,i)=><RunDetails key={i} result={result}/>)}</div>}
      {!jobs.length && !currentJob && <p className="text-sm text-muted-foreground">No capture report recorded in this session.</p>}
      {jobs.map(job=><div className="space-y-2 rounded-md border p-3" key={job.id}><div className="flex flex-wrap justify-between gap-2 text-sm"><span className="font-medium">{job.mode === "batch" ? "Batch" : "Single source"} · {job.urls.length} source(s)</span><Badge variant="outline">{job.state}</Badge></div>{job.results.map((result,i)=><RunDetails key={i} result={result}/>)}</div>)}
    </section>
  </div>
}
