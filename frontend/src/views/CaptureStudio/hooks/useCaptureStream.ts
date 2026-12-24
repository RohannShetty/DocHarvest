import { useState, useEffect, useRef, useCallback } from "react"
import { pyApi, type CaptureOptionsPayload, type CaptureStatusResponse } from "@/lib/bridge"
import { emptyProjection, projectCapture, activeCapture } from "@/lib/captureJob"
import { toast } from "sonner"

/** Lives in App, not the capture route. Server snapshots restore lost event
 * delivery and preserve the immutable single/batch mode across page reloads. */
export function useCaptureStream(onCaptureCompleted: () => void) {
  const [projection, setProjection] = useState(emptyProjection)
  const projectionRef = useRef(projection)
  const mounted = useRef(false)
  const requestSeq = useRef(0)
  const lastAccepted = useRef(0)
  const completionRef = useRef(onCaptureCompleted)
  const refreshedJobs = useRef(new Set<string>())
  const actionLock = useRef(false)
  const [actionPending, setActionPending] = useState(false)
  useEffect(() => { completionRef.current = onCaptureCompleted }, [onCaptureCompleted])

  const apply = useCallback((response: CaptureStatusResponse) => {
    const next = projectCapture(projectionRef.current, response)
    projectionRef.current = next
    if (mounted.current) setProjection(next)
    const job = next.job
    if (next.connected && job && !activeCapture(job, next.workerAlive) && !refreshedJobs.current.has(job.id)) {
      refreshedJobs.current.add(job.id)
      completionRef.current()
    }
  }, [])

  const refresh = useCallback(async () => {
    const seq = ++requestSeq.current
    const current = projectionRef.current
    const last = current.logs[current.logs.length - 1]
    try {
      const response = await pyApi.getCaptureStatus(current.job?.id, last?.sequence ?? 0)
      if (!mounted.current || seq < lastAccepted.current) return
      lastAccepted.current = seq
      apply(response)
    } catch (error) {
      if (!mounted.current || seq < lastAccepted.current) return
      lastAccepted.current = seq
      apply({ success: false, worker_alive: false, job: null, logs: [], error: error instanceof Error ? error.message : String(error) })
    }
  }, [apply])

  useEffect(() => {
    mounted.current = true
    let stopped = false
    let timer: ReturnType<typeof setTimeout>
    const tick = async () => {
      await refresh()
      if (!stopped) timer = setTimeout(tick, activeCapture(projectionRef.current.job, projectionRef.current.workerAlive) ? 650 : 1800)
    }
    void tick()
    // SSE events are hints, not state transitions. The poll rehydrates any missed
    // events and protects against callbacks delayed by the native WebView.
    const done = () => { void refresh() }
    window.onCaptureDone = done
    return () => {
      mounted.current = false
      stopped = true
      clearTimeout(timer)
      if (window.onCaptureDone === done) window.onCaptureDone = undefined
    }
  }, [refresh])

  const start = useCallback(async (urls: string[], options: CaptureOptionsPayload, mode: "single" | "batch") => {
    if (actionLock.current || !projectionRef.current.connected || activeCapture(projectionRef.current.job, projectionRef.current.workerAlive)) return
    actionLock.current = true
    setActionPending(true)
    try {
      const response = mode === "batch" ? await pyApi.startBatch(urls, options) : await pyApi.startCapture(urls[0], options)
      if (!response.success || !response.job_id) toast.error(response.error || "Capture start not confirmed")
      await refresh()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Capture start unavailable")
      await refresh()
    } finally {
      actionLock.current = false
      setActionPending(false)
    }
  }, [refresh])

  const retrySource = useCallback(async (jobId: string, sourceIndex: number) => {
    const current = projectionRef.current
    if (actionLock.current || !current.connected || current.job?.id !== jobId || activeCapture(current.job, current.workerAlive)) return
    actionLock.current = true
    setActionPending(true)
    try {
      const response = await pyApi.retryCapture(jobId, sourceIndex)
      if (!response.success || !response.job_id) toast.error(response.error || "Retry not confirmed")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Retry unavailable")
    } finally {
      await refresh()
      actionLock.current = false
      setActionPending(false)
    }
  }, [refresh])

  const cancel = useCallback(async () => {
    const { job, connected } = projectionRef.current
    if (!connected || !job || actionLock.current || !activeCapture(job, projectionRef.current.workerAlive)) return
    actionLock.current = true
    setActionPending(true)
    try {
      const response = await pyApi.cancelCapture(job.id)
      if (!response.success) toast.error(response.error || "Cancellation not confirmed")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Cancellation unavailable")
    } finally {
      await refresh()
      actionLock.current = false
      setActionPending(false)
    }
  }, [refresh])

  return { ...projection, actionPending, busy: actionPending || activeCapture(projection.job, projection.workerAlive), start, retrySource, cancel, refresh }
}
