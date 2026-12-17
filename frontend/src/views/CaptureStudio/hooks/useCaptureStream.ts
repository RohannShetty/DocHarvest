import { useState, useEffect, useRef, useCallback } from "react"
import { pyApi, CaptureProgressPayload, CaptureDonePayload, CaptureOptionsPayload } from "@/lib/bridge"
import { canonicalDomainFromUrl } from "@/lib/flow"
import { RingBuffer } from "./ringBuffer"
import { LogEntry, LiveTelemetry } from "../types"
import { BatchController } from "@/lib/batch"
import { toast } from "sonner"

export interface UseCaptureStreamOptions {
  onCaptureCompleted: () => void
  batchControllerRef?: React.MutableRefObject<BatchController>
  batchRunningRef?: React.MutableRefObject<boolean>
}

export function useCaptureStream(options: UseCaptureStreamOptions) {
  const { onCaptureCompleted, batchControllerRef, batchRunningRef } = options

  const ringBufferRef = useRef<RingBuffer<LogEntry>>(new RingBuffer<LogEntry>(5000))
  const [logs, setLogs] = useState<LogEntry[]>([])
  const dirtyLogsRef = useRef<boolean>(false)
  const rafIdRef = useRef<number | null>(null)

  // Telemetry state
  const [telemetry, setTelemetry] = useState<LiveTelemetry>({
    elapsedSec: 0,
    discovered: 0,
    downloaded: 0,
    failed: 0,
    currentUrl: undefined,
    progressPct: 0,
  })

  // Capture execution flags
  const [isCapturing, setIsCapturing] = useState<boolean>(false)
  const [isComplete, setIsComplete] = useState<boolean>(false)
  const [captureError, setCaptureError] = useState<string | null>(null)
  const [lastDomain, setLastDomain] = useState<string>("")

  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const capturingRef = useRef<boolean>(false)
  const onCaptureCompletedRef = useRef(onCaptureCompleted)
  useEffect(() => {
    onCaptureCompletedRef.current = onCaptureCompleted
  }, [onCaptureCompleted])

  // Clean up any pending rAF or interval timer on unmount.
  useEffect(() => {
    return () => {
      if (rafIdRef.current !== null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(rafIdRef.current)
        rafIdRef.current = null
      }
      if (timerRef.current) {
        clearInterval(timerRef.current)
        timerRef.current = null
      }
    }
  }, [])

  // Append a log entry to ring buffer and schedule an on-demand rAF flush.
  const appendLog = useCallback((entry: Omit<LogEntry, "id" | "time">) => {
    const fullEntry: LogEntry = {
      id: Math.random().toString(36).substring(2, 9),
      time: new Date().toLocaleTimeString(),
      ...entry,
    }
    ringBufferRef.current.push(fullEntry)
    dirtyLogsRef.current = true

    if (typeof requestAnimationFrame !== "function") {
      dirtyLogsRef.current = false
      setLogs(ringBufferRef.current.toArray())
      return
    }

    if (rafIdRef.current === null) {
      rafIdRef.current = requestAnimationFrame(() => {
        rafIdRef.current = null
        if (dirtyLogsRef.current) {
          dirtyLogsRef.current = false
          setLogs(ringBufferRef.current.toArray())
        }
      })
    }
  }, [])

  const clearLogs = useCallback(() => {
    ringBufferRef.current.clear()
    dirtyLogsRef.current = false
    if (rafIdRef.current !== null && typeof cancelAnimationFrame === "function") {
      cancelAnimationFrame(rafIdRef.current)
      rafIdRef.current = null
    }
    setLogs([])
  }, [])

  // Register bridge callbacks once for the lifetime of CaptureStudio.
  useEffect(() => {
    window.onCaptureProgress = (data: CaptureProgressPayload) => {
      setTelemetry((prev) => ({
        ...prev,
        discovered: typeof data.discovered === "number" ? data.discovered : prev.discovered,
        downloaded: typeof data.downloaded === "number" ? data.downloaded : prev.downloaded,
        failed: typeof data.failed === "number" ? data.failed : prev.failed,
        progressPct: typeof data.percent === "number" ? Math.min(100, Math.max(0, data.percent)) : prev.progressPct,
        currentUrl: data.url || prev.currentUrl,
      }))

      let level: LogEntry["level"] = "info"
      if (data.kind === "downloaded") level = "downloaded"
      else if (data.kind === "discovered") level = "discovered"
      else if (data.kind === "failed") level = "error"
      else if (data.kind === "warn") level = "warn"
      else if (data.kind === "written") level = "written"

      const message =
        data.message ||
        (data.title ? `Downloaded: ${data.title}` : data.url || "Processing...")

      appendLog({
        level,
        url: data.url,
        title: data.title,
        message,
      })
    }

    window.onCaptureDone = (data: CaptureDonePayload) => {
      capturingRef.current = false

      if (batchRunningRef?.current && batchControllerRef?.current) {
        batchControllerRef.current.markComplete({
          success: data.success,
          cancelled: data.cancelled,
          error: data.error ?? undefined,
        })
        return
      }

      if (timerRef.current) {
        clearInterval(timerRef.current)
        timerRef.current = null
      }

      setIsCapturing(false)
      if (data.success) {
        setIsComplete(true)
        setCaptureError(null)
        setTelemetry((prev) => ({ ...prev, progressPct: 100 }))
        toast.success(
          `Documentation capture complete! ${data.pages_downloaded || 0} pages saved to Library.`
        )
      } else {
        setIsComplete(false)
        if (data.cancelled) {
          toast.warning("Capture canceled by user.")
          setCaptureError("Capture was cancelled before finishing.")
        } else {
          const err = data.error || "Capture encountered an error."
          setCaptureError(err)
          toast.error(`Capture failed: ${err}`)
        }
      }
      onCaptureCompletedRef.current()
    }

    return () => {
      window.onCaptureProgress = undefined
      window.onCaptureDone = undefined
    }
  }, [appendLog, batchControllerRef, batchRunningRef])

  const startCapture = useCallback(
    async (crawlUrl: string, apiOptions: CaptureOptionsPayload): Promise<boolean> => {
      const trimmed = crawlUrl.trim()
      if (!trimmed) {
        toast.error("Please enter a valid documentation URL")
        return false
      }

      setLastDomain(canonicalDomainFromUrl(trimmed))

      setIsCapturing(true)
      capturingRef.current = true
      setIsComplete(false)
      setCaptureError(null)
      clearLogs()
      setTelemetry({
        elapsedSec: 0,
        discovered: 0,
        downloaded: 0,
        failed: 0,
        currentUrl: undefined,
        progressPct: 0,
      })

      if (timerRef.current) clearInterval(timerRef.current)
      const startTime = Date.now()
      timerRef.current = setInterval(() => {
        const sec = Math.floor((Date.now() - startTime) / 1000)
        setTelemetry((prev) => ({ ...prev, elapsedSec: sec }))
      }, 1000)

      try {
        const res = await pyApi.startCapture(trimmed, apiOptions)
        if (!res.success) {
          const errMsg = res.error || "Could not start capture"
          toast.error(`Could not start capture: ${errMsg}`)
          setIsCapturing(false)
          capturingRef.current = false
          setCaptureError(errMsg)
          if (timerRef.current) {
            clearInterval(timerRef.current)
            timerRef.current = null
          }
          return false
        }
        toast.info("Crawl engine started in background")
        return true
      } catch (err: unknown) {
        const errMsg = err instanceof Error ? err.message : String(err)
        toast.error(`Error: ${errMsg}`)
        setIsCapturing(false)
        capturingRef.current = false
        setCaptureError(errMsg)
        if (timerRef.current) {
          clearInterval(timerRef.current)
          timerRef.current = null
        }
        return false
      }
    },
    [clearLogs]
  )

  const cancelCapture = useCallback(async () => {
    toast.warning("Aborting capture thread...")
    try {
      await pyApi.cancelCapture()
    } catch {
      // Ignore
    }
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
  }, [])

  const forceReset = useCallback(async () => {
    try {
      const res = await pyApi.resetCapture()
      if (res.success) {
        if (res.worker_still_running) {
          capturingRef.current = true
          setIsCapturing(true)
          setIsComplete(false)
          setCaptureError(null)
          toast.warning(
            "A capture worker is still running. State kept busy and locks preserved; try again shortly."
          )
          return
        }
        toast.success(
          `Cleared capture state and released ${res.cleared_locks ?? 0} active lock(s).`
        )
        setCaptureError(null)
        setIsCapturing(false)
        capturingRef.current = false
        if (timerRef.current) {
          clearInterval(timerRef.current)
          timerRef.current = null
        }
      } else {
        toast.error("Failed to reset capture state.")
      }
    } catch (err: unknown) {
      const errMsg = err instanceof Error ? err.message : String(err)
      toast.error(`Error resetting: ${errMsg}`)
    }
  }, [])

  return {
    logs,
    telemetry,
    isCapturing,
    isComplete,
    captureError,
    lastDomain,
    startCapture,
    cancelCapture,
    forceReset,
    appendLog,
    clearLogs,
    capturingRef,
    setTelemetry,
    setIsCapturing,
    setIsComplete,
    setCaptureError,
    setLastDomain,
    timerRef,
  }
}
