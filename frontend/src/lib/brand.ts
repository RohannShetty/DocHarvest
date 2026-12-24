/**
 * Read the brand tokens at runtime.
 *
 * Canvas-rendered or SVG-string surfaces (Mermaid diagrams) cannot use Tailwind
 * classes, so they ask for the live CSS custom properties instead. The fallbacks
 * below are the last-resort values and are the only raw hexes allowed outside
 * src/styles/ - tests/test_brand_tokens.py enforces that.
 */
export const BRAND_FALLBACK = {
  bond: "#0D1C19",
  bond2: "#142722",
  bond3: "#1B3029",
  rule: "#30463D",
  ruleStrong: "#748D7D",
  ink: "#F0F4ED",
  ink2: "#A4B6AD",
  ink3: "#93A79C",
  match: "#C3E86B",
  matchDeep: "#ADD456",
  alert: "#FFADAE",
  ok: "#80D8AB"
} as const

export type BrandTokens = Record<keyof typeof BRAND_FALLBACK, string>

const CSS_VAR: Record<keyof typeof BRAND_FALLBACK, string> = {
  bond: "--bond",
  bond2: "--bond-2",
  bond3: "--bond-3",
  rule: "--rule",
  ruleStrong: "--rule-strong",
  ink: "--ink",
  ink2: "--ink-2",
  ink3: "--ink-3",
  match: "--match",
  matchDeep: "--match-deep",
  alert: "--alert",
  ok: "--ok"
}

export function brandTokens(): BrandTokens {
  const out = { ...BRAND_FALLBACK } as BrandTokens
  if (typeof window === "undefined" || !document.documentElement) return out
  const computed = getComputedStyle(document.documentElement)
  for (const key of Object.keys(BRAND_FALLBACK) as (keyof typeof BRAND_FALLBACK)[]) {
    const value = computed.getPropertyValue(CSS_VAR[key]).trim()
    if (value) out[key] = value
  }
  return out
}
