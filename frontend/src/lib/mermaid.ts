import { brandTokens } from "@/lib/brand"

export type MermaidAPI = typeof import("mermaid")["default"]

let activeMermaidTheme: "dark" | "light" | null = null
let mermaidApi: MermaidAPI | null = null

/** Load Mermaid on demand so the ~1.6 MB library is not parsed at launch. */
export async function loadMermaid(): Promise<MermaidAPI> {
  if (!mermaidApi) {
    const mod = await import("mermaid")
    mermaidApi = mod.default
  }
  return mermaidApi
}

export function initMermaid(theme: "dark" | "light"): void {
  if (activeMermaidTheme === theme || mermaidApi === null) return
  const t = brandTokens()
  mermaidApi.initialize({
    startOnLoad: false,
    theme: theme === "dark" ? "dark" : "default",
    themeVariables: {
      darkMode: theme === "dark",
      background: t.bond,
      primaryColor: t.bond3,
      primaryTextColor: t.ink,
      primaryBorderColor: t.rule,
      lineColor: t.ruleStrong,
      secondaryColor: t.bond2,
      tertiaryColor: t.bond3,
      textColor: t.ink2,
      edgeLabelBackground: t.bond,
    },
    securityLevel: "strict",
  })
  activeMermaidTheme = theme
}
