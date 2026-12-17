import { useState, useEffect, useCallback, useRef } from "react"
import { pyApi, CaptureOptionsPayload, LockStatusResponse } from "@/lib/bridge"
import { toggleVersionSelection } from "@/lib/flow"

export type LockStatus = LockStatusResponse

export function useCaptureConfig() {
  const [url, setUrl] = useState<string>("")
  const [detecting, setDetecting] = useState<boolean>(false)
  const [detectedProvider, setDetectedProvider] = useState<string | null>(null)
  const [detectedVersions, setDetectedVersions] = useState<string[]>([])
  const [selectedVersions, setSelectedVersions] = useState<string[]>([])

  // Options
  const [maxPages, setMaxPages] = useState<number | string>("")
  const [workers, setWorkers] = useState<number>(8)
  const [pathScope, setPathScope] = useState<string>("")
  const [excludePaths, setExcludePaths] = useState<string>("")
  const [outputMode, setOutputMode] = useState<"library" | "local" | "both">("library")
  const [renderSpa, setRenderSpa] = useState<boolean>(false)

  // Locks
  const [lockStatus, setLockStatus] = useState<LockStatus | null>(null)
  const urlRef = useRef<string>(url)
  useEffect(() => {
    urlRef.current = url
  }, [url])
  const lockSeqRef = useRef<number>(0)
  const detectSeqRef = useRef<number>(0)

  // Initialize from the shared backend capture defaults (utils/config
  // CAPTURE_DEFAULTS) so the GUI, CLI, and TUI start from identical values.
  // The GUI keeps its library-safe output_mode unless a real config file
  // explicitly sets one.
  useEffect(() => {
    let cancelled = false
    void (async () => {
      try {
        const res = await pyApi.getConfig()
        if (cancelled || !res?.success) return
        const values = res.values || {}
        if (typeof values.workers === "number" && values.workers > 0) {
          setWorkers(values.workers)
        }
        if (typeof values.max_pages === "number" && values.max_pages > 0) {
          setMaxPages(values.max_pages)
        }
        if (Array.isArray(values.path_scope) && values.path_scope.length > 0) {
          setPathScope(
            values.path_scope.map((s) => String(s).trim()).filter(Boolean).join(", ")
          )
        } else if (typeof values.path_scope === "string" && values.path_scope.trim()) {
          setPathScope(values.path_scope.trim())
        }
        if (Array.isArray(values.exclude_paths) && values.exclude_paths.length > 0) {
          setExcludePaths(
            values.exclude_paths.map((s) => String(s).trim()).filter(Boolean).join(", ")
          )
        } else if (typeof values.exclude_paths === "string" && values.exclude_paths.trim()) {
          setExcludePaths(values.exclude_paths.trim())
        }
        if (typeof values.render === "boolean") {
          setRenderSpa(values.render)
        }
        const hasSources = Array.isArray(res.sources) && res.sources.length > 0
        if (
          hasSources &&
          (values.output_mode === "library" ||
            values.output_mode === "local" ||
            values.output_mode === "both")
        ) {
          setOutputMode(values.output_mode)
        }
      } catch {
        // Config is best-effort; the GUI's built-in defaults stay usable.
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  const refreshLockStatus = useCallback(async (targetDomain?: string) => {
    const seq = ++lockSeqRef.current
    try {
      const target = targetDomain ?? urlRef.current
      const res = await pyApi.getLockStatus(target || undefined)
      if (seq === lockSeqRef.current && res && res.success) {
        setLockStatus(res)
      }
    } catch {
      // Ignore background lock status fetch errors
    }
  }, [])

  useEffect(() => {
    void refreshLockStatus()
  }, [refreshLockStatus])

  // Debounced URL detection, lock refresh, and sequence guard against stale replies.
  useEffect(() => {
    let cancelled = false
    const trimmed = url.trim()
    if (!trimmed.startsWith("http://") && !trimmed.startsWith("https://")) {
      detectSeqRef.current += 1
      setDetecting(false)
      setDetectedProvider(null)
      setDetectedVersions([])
      setSelectedVersions([])
      const lockTimer = setTimeout(() => {
        if (!cancelled) {
          void refreshLockStatus("")
        }
      }, 350)
      return () => {
        cancelled = true
        clearTimeout(lockTimer)
      }
    }

    const timer = setTimeout(async () => {
      void refreshLockStatus(trimmed)
      const seq = ++detectSeqRef.current
      setDetecting(true)
      try {
        const res = await pyApi.detect(trimmed)
        if (cancelled || seq !== detectSeqRef.current) return
        if (res.success || res.detected) {
          setDetectedProvider(res.provider || "generic")
          const versions = Array.isArray(res.site_versions) ? res.site_versions : []
          setDetectedVersions(versions)
          setSelectedVersions(versions)
        } else {
          setDetectedProvider(null)
          setDetectedVersions([])
          setSelectedVersions([])
        }
      } catch {
        if (cancelled || seq !== detectSeqRef.current) return
        setDetectedProvider(null)
      } finally {
        if (!cancelled && seq === detectSeqRef.current) {
          setDetecting(false)
        }
      }
    }, 350)

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [url, refreshLockStatus])

  const handleToggleVersion = useCallback((version: string) => {
    setSelectedVersions((prev) => toggleVersionSelection(prev, version))
  }, [])

  const getApiOptions = useCallback((): CaptureOptionsPayload => {
    const parsedMax = maxPages !== "" ? parseInt(String(maxPages), 10) : NaN
    return {
      max_pages: Number.isFinite(parsedMax) && parsedMax > 0 ? parsedMax : null,
      workers: workers || 8,
      path_scope: pathScope.trim() || null,
      exclude_paths: excludePaths.trim() || null,
      output_mode: outputMode || "library",
      site_versions: selectedVersions.length > 0 ? selectedVersions : null,
      render: renderSpa,
    }
  }, [maxPages, workers, pathScope, excludePaths, outputMode, selectedVersions, renderSpa])

  return {
    url,
    setUrl,
    detecting,
    detectedProvider,
    detectedVersions,
    selectedVersions,
    toggleVersion: handleToggleVersion,
    maxPages,
    setMaxPages,
    workers,
    setWorkers,
    pathScope,
    setPathScope,
    excludePaths,
    setExcludePaths,
    outputMode,
    setOutputMode,
    renderSpa,
    setRenderSpa,
    lockStatus,
    refreshLockStatus,
    getApiOptions,
  }
}
