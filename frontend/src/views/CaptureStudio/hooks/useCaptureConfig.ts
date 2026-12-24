import { useState, useEffect, useCallback, useRef } from "react"
import { pyApi, type CaptureOptionsPayload, type DetectResponse, type ConfigResponse } from "@/lib/bridge"
import { normalizeCaptureUrl } from "@/lib/captureJob"
import { toggleVersionSelection } from "@/lib/flow"

type Output = "library" | "local" | "both"

function listValue(value: unknown): string {
  return Array.isArray(value) ? value.map(String).join(", ") : typeof value === "string" ? value : ""
}

export function useCaptureConfig() {
  const [url, updateUrl] = useState("")
  const [detecting, setDetecting] = useState(false)
  const [preflight, setPreflight] = useState<DetectResponse | null>(null)
  const [selectedVersions, setSelectedVersions] = useState<string[]>([])
  const [workers, setWorkers] = useState(8)
  const [maxPages, setMaxPages] = useState<number | string>("")
  const [timeout, setTimeoutValue] = useState(20)
  const [pathScope, setPathScope] = useState("")
  const [excludePaths, setExcludePaths] = useState("")
  const [outputMode, setOutputMode] = useState<Output>("library")
  const [renderSpa, setRenderSpa] = useState(false)
  const [snapshot, setSnapshot] = useState(true)
  const [fullRefresh, setFullRefresh] = useState(false)
  const [renderAvailable, setRenderAvailable] = useState<boolean | null>(null)
  const [configInfo, setConfigInfo] = useState<ConfigResponse | null>(null)
  const [defaultsChanged, setDefaultsChanged] = useState(false)
  const [configError, setConfigError] = useState<string | null>(null)
  const seq = useRef(0)
  const defaultSeq = useRef(0)

  const setUrl = useCallback((value: string) => {
    ++seq.current
    setPreflight(null)
    setDetecting(false)
    setSelectedVersions([])
    updateUrl(value)
  }, [])

  function applyValues(response: ConfigResponse) {
    const v = response.values || {}
    setWorkers(typeof v.workers === "number" && v.workers > 0 ? v.workers : 8)
    setMaxPages(typeof v.max_pages === "number" && v.max_pages > 0 ? v.max_pages : "")
    setTimeoutValue(typeof v.timeout === "number" && v.timeout > 0 ? v.timeout : 20)
    setPathScope(listValue(v.path_scope))
    setExcludePaths(listValue(v.exclude_paths))
    setRenderSpa(v.render === true)
    setSnapshot(v.snapshot !== false)
    setFullRefresh(v.full_refresh === true)
    const hasSources = Array.isArray(response.sources) && response.sources.length > 0
    setOutputMode(hasSources && (v.output_mode === "both" || v.output_mode === "local" || v.output_mode === "library") ? v.output_mode : "library")
  }

  const reloadDefaults = useCallback(async () => {
    const id = ++defaultSeq.current
    try {
      const response = await pyApi.getConfig()
      if (id !== defaultSeq.current) return
      if (!response.success) throw new Error(response.error || "Could not load saved settings")
      setConfigInfo(response)
      applyValues(response)
      setDefaultsChanged(false)
      setConfigError(null)
    } catch (error) {
      if (id === defaultSeq.current) setConfigError(error instanceof Error ? error.message : "Could not load saved settings")
    }
  }, [])

  useEffect(() => {
    void reloadDefaults()
    let cancelled = false
    void pyApi.isRenderAvailable().then(res => {
      if (!cancelled) setRenderAvailable(res.available === true)
    }).catch(() => { if (!cancelled) setRenderAvailable(false) })
    const saved = () => setDefaultsChanged(true)
    window.addEventListener("docharvest:configuration-saved", saved)
    return () => {
      ++defaultSeq.current
      ++seq.current
      cancelled = true
      window.removeEventListener("docharvest:configuration-saved", saved)
    }
  }, [reloadDefaults])

  const checkSource = useCallback(async () => {
    const target = normalizeCaptureUrl(url)
    if (!target.url) return
    const id = ++seq.current
    setDetecting(true)
    setPreflight(null)
    setSelectedVersions([])
    try {
      const response = await pyApi.detect(target.url)
      if (id !== seq.current) return
      setPreflight(response)
      if (response.success) setSelectedVersions(response.site_versions || [])
    } catch (error) {
      if (id === seq.current) setPreflight({ success: false, error: error instanceof Error ? error.message : "Source check failed" })
    } finally {
      if (id === seq.current) setDetecting(false)
    }
  }, [url])

  const toggleVersion = useCallback((version: string) => {
    setSelectedVersions(prev => toggleVersionSelection(prev, version))
  }, [])

  const getApiOptions = (): CaptureOptionsPayload => ({
    max_pages: maxPages === "" ? null : Number(maxPages),
    workers, timeout,
    path_scope: pathScope.trim() || null,
    exclude_paths: excludePaths.trim() || null,
    output_mode: outputMode,
    site_versions: selectedVersions.length ? selectedVersions : null,
    render: renderSpa,
    snapshot, full_refresh: fullRefresh,
  })
  return {
    url, setUrl, normalized: normalizeCaptureUrl(url), detecting, preflight, checkSource,
    selectedVersions, toggleVersion, workers, setWorkers, maxPages, setMaxPages,
    timeout, setTimeout: setTimeoutValue, pathScope, setPathScope, excludePaths, setExcludePaths,
    outputMode, setOutputMode, renderSpa, setRenderSpa, renderAvailable, snapshot, setSnapshot,
    fullRefresh, setFullRefresh, configInfo, defaultsChanged, reloadDefaults, configError, getApiOptions,
  }
}
