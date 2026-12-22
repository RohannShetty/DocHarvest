/**
 * Python PyWebView API client with fallbacks for standalone dev.
 */

export interface CaptureStats {
  discovered: number
  downloaded: number
  failed: number
}

export interface CaptureProgressPayload {
  kind: "discovered" | "downloaded" | "failed" | "info" | "written" | "warn"
  url?: string
  title?: string
  size_kb?: number
  message?: string
  count?: number
  done?: number
  downloaded?: number
  failed?: number
  discovered?: number
  total?: number
  percent?: number
  elapsed?: number
}

export interface CaptureRunSummary {
  url: string
  provider?: string
  pages_captured?: number
  skipped?: number
  warnings?: string[]
  local_path?: string | null
  library_path?: string | null
  book_file?: string | null
  manifest_file?: string | null
  version_id?: string | null
  duration_s?: number
  stats?: CaptureStats
  error?: string
  cancelled?: boolean
}

export interface CaptureDonePayload {
  success: boolean
  error?: string | null
  cancelled?: boolean
  pages_downloaded?: number
  result?: CaptureRunSummary
  stats?: CaptureStats
}

export interface CaptureOptionsPayload {
  max_pages?: number | null
  workers?: number
  timeout?: number
  path_scope?: string | null
  exclude_paths?: string | null
  output_mode?: "library" | "local" | "both"
  site_versions?: string[] | null
  snapshot?: boolean
  render?: boolean
}

export interface DetectResponse {
  success: boolean
  detected?: boolean
  url?: string
  provider?: string
  evidence?: string
  site_versions?: string[]
  error?: string
}

export interface StartCaptureResponse {
  success: boolean
  error?: string
  message?: string
}

export interface CancelCaptureResponse {
  success: boolean
  error?: string
}

export interface ResetCaptureResponse {
  success: boolean
  cleared_locks?: number
  worker_still_running?: boolean
  error?: string
}

export interface ActiveLockEntry {
  domain: string
  pid?: number
  created_at?: string
  age_seconds?: number
  is_stale?: boolean
}

export interface LockStatusResponse {
  success: boolean
  active_locks: ActiveLockEntry[]
  has_active_locks?: boolean
  domain_locked?: boolean
  target_lock?: ActiveLockEntry | null
  is_worker_alive?: boolean
  error?: string
}

export interface LibraryItem {
  domain: string
  title?: string
  url?: string
  source_url?: string
  provider?: string
  pages?: number
  total_pages?: number
  pages_count?: number
  page_count?: number
  size_bytes?: number
  created_at?: string
  last_captured?: string
  last_crawled?: string
  snapshot_count?: number
  versions?: string[]
  snapshots?: string[]
  path?: string
  folder?: string
}

export interface LibraryPageEntry {
  title: string
  relpath: string
  path: string
  size: number
}

export interface LibraryDocResponse {
  success: boolean
  domain?: string
  title?: string
  content?: string
  folder?: string
  path?: string
  pages?: LibraryPageEntry[]
  error?: string
}

export interface ReadFileResponse {
  success: boolean
  content?: string
  filename?: string
  error?: string
}

export interface DeleteDomainResponse {
  success: boolean
  error?: string
}

export interface RenameDomainResponse {
  success: boolean
  domain?: string
  error?: string
}

export interface OpenPathResponse {
  success: boolean
  path?: string
  error?: string
}

export interface SearchDocHit {
  domain: string
  url: string
  title: string
  section_heading: string
  snippet: string
  rank: number
}

export interface SnapshotInfo {
  version_id: string
  created_at: string
  pages: number
  size_bytes: number
}

export interface DiffChange {
  url?: string
  file?: string
  status?: string
  lines_added: number
  lines_removed: number
  diff_text: string
}

export interface DiffSnapshotsResponse {
  success: boolean
  domain?: string
  old_version?: string
  new_version?: string
  pages_added?: number
  pages_removed?: number
  pages_changed?: number
  lines_added?: number
  lines_removed?: number
  changes?: DiffChange[]
  error?: string
}

export interface DocGraphNeighbor {
  id: string
  label?: string
  type?: string
  relation?: string
}

export interface DocGraphNode {
  id: string
  label: string
  type: string
  file?: string
  snippet?: string
  connected_entities?: DocGraphNeighbor[]
}

export interface DocGraphEdge {
  source: string
  target: string
  relation: string
}

export interface DocGraphResponse {
  success: boolean
  domain?: string
  node_count?: number
  edge_count?: number
  nodes?: DocGraphNode[]
  edges?: DocGraphEdge[]
  matches_count?: number
  results?: DocGraphNode[]
  error?: string
}

export type DiagnosticsResponse = Partial<CaptureRunSummary>

export interface SystemInfoResponse {
  name: string
  version: string
  engine: string
  author?: string
  python?: string
  platform: string
  library_dir: string
  cwd?: string
}

export interface RenderAvailableResponse {
  available: boolean
}

export interface ExportDocResponse {
  success: boolean
  path?: string
  format?: string
  count?: number
  error?: string
}

export interface ConfigPathEntry {
  label: string
  path: string
  exists: boolean
}

export interface ConfigValues {
  workers?: number
  timeout?: number
  max_pages?: number
  retry_attempts?: number
  min_content_chars?: number
  output_mode?: string
  snapshot?: boolean
  render?: boolean
  path_scope?: string[] | string
  exclude_paths?: string[] | string
  [key: string]: unknown
}

export interface ConfigResponse {
  success: boolean
  values?: ConfigValues
  defaults?: Record<string, unknown>
  presets?: Record<string, Record<string, unknown>>
  sources?: string[]
  paths?: ConfigPathEntry[]
  path?: string
  error?: string
}

export interface PyWebViewApi {
  detect: (url: string) => Promise<DetectResponse>
  start_capture: (url: string, options: CaptureOptionsPayload) => Promise<StartCaptureResponse>
  cancel_capture: () => Promise<CancelCaptureResponse>
  reset_capture: () => Promise<ResetCaptureResponse>
  list_library: () => Promise<LibraryItem[]>
  get_library_doc: (domain: string) => Promise<LibraryDocResponse>
  delete_domain: (domain: string) => Promise<DeleteDomainResponse>
  rename_domain: (oldDomain: string, newDomain: string) => Promise<RenameDomainResponse>
  open_folder: (path: string) => Promise<OpenPathResponse>
  open_file: (path: string) => Promise<OpenPathResponse>
  read_file: (filePath: string) => Promise<ReadFileResponse>
  search_docs: (query: string, domain?: string) => Promise<SearchDocHit[]>
  list_snapshots: (domain: string) => Promise<SnapshotInfo[]>
  diff_snapshots: (domain: string, v1: string, v2: string) => Promise<DiffSnapshotsResponse>
  get_doc_graph: (domain: string, query?: string) => Promise<DocGraphResponse>
  get_diagnostics: () => Promise<DiagnosticsResponse>
  get_system_info: () => Promise<SystemInfoResponse>
  get_lock_status: (domain?: string) => Promise<LockStatusResponse>
  is_render_available: () => Promise<RenderAvailableResponse>
  export_doc: (domain: string, format: string, customPath?: string) => Promise<ExportDocResponse>
  get_config: () => Promise<ConfigResponse>
  save_config: (values: Record<string, unknown>, scope?: string) => Promise<ConfigResponse>
}

declare global {
  interface Window {
    pywebview?: {
      token?: string
      api: PyWebViewApi
    }
    onCaptureProgress?: (data: CaptureProgressPayload) => void
    onCaptureDone?: (data: CaptureDonePayload) => void
  }
}

// In browser dev mode (e.g. Vite dev server), initialize a lightweight proxy shim
// connecting window.pywebview.api to the Python backend over /api and SSE /api/events.
if (typeof window !== "undefined" && !window.pywebview) {
  window.pywebview = {
    api: new Proxy({} as PyWebViewApi, {
      get: (_target, prop) => {
        return async (...args: unknown[]) => {
          const headers: Record<string, string> = { "Content-Type": "application/json" }
          const token = window.pywebview?.token
          if (token) {
            headers["X-DocHarvest-Token"] = token
          }
          const resp = await fetch("/api/" + String(prop), {
            method: "POST",
            headers,
            body: JSON.stringify(args),
          })
          if (!resp.ok) {
            throw new Error(`API request failed with status ${resp.status}`)
          }
          return await resp.json()
        }
      },
    }),
  }

  try {
    const evt = new EventSource("/api/events")
    evt.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data) as { func?: unknown; data?: unknown } | null
        if (payload?.func === "onCaptureProgress" && typeof window.onCaptureProgress === "function") {
          window.onCaptureProgress(payload.data as CaptureProgressPayload)
        } else if (payload?.func === "onCaptureDone" && typeof window.onCaptureDone === "function") {
          window.onCaptureDone(payload.data as CaptureDonePayload)
        }
      } catch (err) {
        console.warn("Failed to dispatch event", err)
      }
    }
  } catch (err) {
    console.warn("SSE connection failed", err)
  }
}

export const pyApi = {
  detect: async (url: string): Promise<DetectResponse> => {
    if (window.pywebview?.api?.detect) return await window.pywebview.api.detect(url)
    return { success: true, detected: true, provider: 'generic', site_versions: [] }
  },
  startCapture: async (url: string, options: CaptureOptionsPayload): Promise<StartCaptureResponse> => {
    if (window.pywebview?.api?.start_capture) return await window.pywebview.api.start_capture(url, options)
    return { success: true, message: 'Simulated capture start' }
  },
  cancelCapture: async (): Promise<CancelCaptureResponse> => {
    if (window.pywebview?.api?.cancel_capture) return await window.pywebview.api.cancel_capture()
    return { success: true }
  },
  resetCapture: async (): Promise<ResetCaptureResponse> => {
    if (window.pywebview?.api?.reset_capture) return await window.pywebview.api.reset_capture()
    return { success: true, cleared_locks: 0 }
  },
  getLockStatus: async (domain?: string): Promise<LockStatusResponse> => {
    if (window.pywebview?.api?.get_lock_status) return await window.pywebview.api.get_lock_status(domain)
    return { success: true, active_locks: [], has_active_locks: false, domain_locked: false }
  },
  listLibrary: async (): Promise<LibraryItem[]> => {
    if (window.pywebview?.api?.list_library) return await window.pywebview.api.list_library()
    return []
  },
  getLibraryDoc: async (domain: string): Promise<LibraryDocResponse> => {
    if (window.pywebview?.api?.get_library_doc) return await window.pywebview.api.get_library_doc(domain)
    return {
      success: true,
      domain,
      title: `${domain} Documentation`,
      content: `# ${domain} Documentation\n\nNo document content loaded.`,
      pages: []
    }
  },
  readFile: async (filePath: string): Promise<ReadFileResponse> => {
    if (window.pywebview?.api?.read_file) return await window.pywebview.api.read_file(filePath)
    return { success: true, content: `# Page ${filePath}\n\nContent of ${filePath}`, filename: filePath }
  },
  deleteDomain: async (domain: string): Promise<DeleteDomainResponse> => {
    if (window.pywebview?.api?.delete_domain) return await window.pywebview.api.delete_domain(domain)
    return { success: true }
  },
  renameDomain: async (oldDomain: string, newDomain: string): Promise<RenameDomainResponse> => {
    if (window.pywebview?.api?.rename_domain) return await window.pywebview.api.rename_domain(oldDomain, newDomain)
    return { success: true, domain: newDomain }
  },
  openFolder: async (path: string): Promise<OpenPathResponse> => {
    if (window.pywebview?.api?.open_folder) return await window.pywebview.api.open_folder(path)
    return { success: true }
  },
  openFile: async (path: string): Promise<OpenPathResponse> => {
    if (window.pywebview?.api?.open_file) return await window.pywebview.api.open_file(path)
    return { success: true }
  },
  searchDocs: async (query: string, domain?: string): Promise<SearchDocHit[]> => {
    if (window.pywebview?.api?.search_docs) return await window.pywebview.api.search_docs(query, domain)
    return []
  },
  listSnapshots: async (domain: string): Promise<SnapshotInfo[]> => {
    if (window.pywebview?.api?.list_snapshots) return await window.pywebview.api.list_snapshots(domain)
    return []
  },
  diffSnapshots: async (domain: string, v1: string, v2: string): Promise<DiffSnapshotsResponse> => {
    if (window.pywebview?.api?.diff_snapshots) return await window.pywebview.api.diff_snapshots(domain, v1, v2)
    return { success: true, changes: [] }
  },
  getDocGraph: async (domain: string, query?: string): Promise<DocGraphResponse> => {
    if (window.pywebview?.api?.get_doc_graph) return await window.pywebview.api.get_doc_graph(domain, query)
    return { success: true, domain, node_count: 0, edge_count: 0, nodes: [], edges: [], results: [] }
  },
  getDiagnostics: async (): Promise<DiagnosticsResponse> => {
    if (window.pywebview?.api?.get_diagnostics) return await window.pywebview.api.get_diagnostics()
    return {}
  },
  getSystemInfo: async (): Promise<SystemInfoResponse> => {
    if (window.pywebview?.api?.get_system_info) return await window.pywebview.api.get_system_info()
    return {
      name: 'DocHarvest',
      version: '11.8.0',
      engine: 'DocHarvest Engine v11.8.0 (AST + FastMCP v2 + fpdf2)',
      platform: 'win32',
      library_dir: '~/.docharvest/docs'
    }
  },
  isRenderAvailable: async (): Promise<RenderAvailableResponse> => {
    if (window.pywebview?.api?.is_render_available) return await window.pywebview.api.is_render_available()
    return { available: false }
  },
  exportDoc: async (domain: string, format: string, customPath?: string): Promise<ExportDocResponse> => {
    if (window.pywebview?.api?.export_doc) return await window.pywebview.api.export_doc(domain, format, customPath)
    return { success: true, path: `exports/${domain}-docs.${format}`, format }
  },
  getConfig: async (): Promise<ConfigResponse> => {
    if (window.pywebview?.api?.get_config) return await window.pywebview.api.get_config()
    return {
      success: true,
      values: { workers: 5, timeout: 20, max_pages: 0, snapshot: true, render: false, output_mode: "both" },
      defaults: {},
      presets: {},
      sources: [],
      paths: []
    }
  },
  saveConfig: async (values: Record<string, unknown>, scope: string = "global"): Promise<ConfigResponse> => {
    if (window.pywebview?.api?.save_config) return await window.pywebview.api.save_config(values, scope)
    return { success: true, path: "(browser preview)", values }
  }
}
