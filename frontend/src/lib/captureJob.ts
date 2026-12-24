import type { CaptureJobSnapshot, CaptureProgressPayload, CaptureStatusResponse } from "./bridge"

export interface CaptureProjection {
  job: CaptureJobSnapshot | null
  workerAlive: boolean
  connected: boolean
  logs: CaptureProgressPayload[]
  error?: string
}
export const emptyProjection: CaptureProjection = { job: null, workerAlive: false, connected: false, logs: [] }

/** The backend is the source of truth. A disconnected read never makes a live job idle. */
export function projectCapture(previous: CaptureProjection, response: CaptureStatusResponse): CaptureProjection {
  if (!response.success) return { ...previous, connected: false, error: response.error || "Capture status is unavailable." }
  const same = previous.job?.id === response.job?.id
  if (same && previous.job && response.job && response.job.revision < previous.job.revision) return previous
  const logs = same ? [...previous.logs, ...response.logs] : response.logs
  const unique = new Map(logs.map((entry) => [entry.sequence ?? 0, entry]))
  return { job: response.job, workerAlive: response.worker_alive, connected: true, logs: [...unique.values()].sort((a, b) => (a.sequence ?? 0) - (b.sequence ?? 0)).slice(-5000) }
}

export function normalizeCaptureUrl(raw: string): { url?: string; error?: string } {
  const input = raw.trim()
  if (!input) return { error: "Enter a documentation URL." }
  if (/\s/.test(input)) return { error: "A URL cannot contain spaces." }
  if (/^[a-z][a-z\d+.-]*:/i.test(input) && !/^https?:/i.test(input) && !/^(?:localhost|[a-z\d.-]+\.[a-z\d.-]+):\d+(?:[/?#]|$)/i.test(input)) {
    return { error: "Only HTTP and HTTPS URLs are supported." }
  }
  try {
    const parsed = new URL(/^[a-z][a-z\d+.-]*:\/\//i.test(input) ? input : `https://${input}`)
    if (!["https:", "http:"].includes(parsed.protocol) || parsed.username || parsed.password || !parsed.hostname) {
      return { error: "Use a public HTTP(S) address without embedded credentials." }
    }
    if (!parsed.hostname.includes(".") && parsed.hostname !== "localhost" && !parsed.hostname.startsWith("[")) {
      return { error: "Enter a hostname or a complete documentation URL." }
    }
    parsed.hash = ""
    return { url: parsed.toString() }
  } catch {
    return { error: "Enter a valid HTTP(S) URL." }
  }
}

export function activeCapture(job: CaptureJobSnapshot | null, workerAlive: boolean): boolean {
  return workerAlive || job?.state === "running" || job?.state === "cancelling"
}
