# DocHarvest — Fieldnotes identity

DocHarvest remains the project, application, distribution name and CLI.
Fieldnotes is its visual direction, not a second product or package.

## Reproducible identity

* **Single source:** brand/tokens.json defines light/dark roles, typography and radius.
* **Three surfaces:** run node scripts/sync-brand-tokens.mjs for the desktop, website and Python tokens.
* **One mark:** run node scripts/build-brand-kit.mjs for the README tile/glyph, desktop mark, site favicon, public assets, brand board and social SVG.
* **Social image:** with the existing locked website dependencies installed, run node scripts/render-social-preview.mjs. This renders the canonical social SVG to matching 1280×640 website and repository PNGs, and the SVG identity board to its 2400×1800 PNG. All source and artifact digests are recorded in brand/social-preview.json.
* Run both generators with --check. The asset check verifies the SVG/PNG digest pair even without an image renderer. Never hand-edit generated assets.

## Brand promise and naming

Collect public documents that you are permitted to keep. Retain source evidence
and make the captured library useful to a human reader and a coding agent.
Capture is best-effort; absence, access restrictions and format limitations must
remain visible. Never show invented live counts, measurements, testimonials, or
results. Label historical captured examples with their actual recording date.

* Product: **DocHarvest**.
* Package, import, CLI and library directory: **docharvest**.
* Compatibility alias: **gitbook-dl** remains unchanged.
* Product UI voice: short plain-language commands, specific outcomes, clear
  warning and recovery guidance.

## Mark

A folded paper outline flows into an angular harvested leaf. The leaf is a
single accent representing a saved document; it is not a status light.

[Canonical visual reference](../../brand/brand-kit.svg).

### Geometry (512 × 512 grid)

Tile: x=16, y=16, width=480, height=480, radius=104, deep spruce canvas.

| Element | SVG geometry | Style |
|---|---|---|
| Paper outline | M122 106H253L328 181V406H122Z | 24px ink stroke, no fill |
| Fold | M253 106V181H328 | 22px ink stroke |
| Rules | M176 226H260M176 272H238 | 18px secondary ink stroke |
| Harvest leaf | M248 366L306 263L399 218L376 302Z | Accent fill |
| Leaf stem | M248 366L355 277 | 14px canvas stroke |

Use the self-contained dark tile at app/favicon sizes. The transparent glyph
follows preferred light/dark colour schemes when the embedding browser supports
SVG media queries. Do not redraw it with an unrelated icon. Wordmark is typed,
not baked into the mark: Archivo semibold at reading size.

## Colour, type and layout

Light surfaces use warm field paper with spruce ink, restrained green links and
controls. Dark surfaces use deep spruce, warm pale type and a pear accent.
Secondary text remains readable; hairlines separate surfaces, not decorations.

| Role | Light | Dark |
|---|---|---|
| Canvas | #F6F5EF | #0D1C19 |
| Panel / paper | #FFFDF8 | #142722 |
| Raised | #E9EDE3 | #1B3029 |
| Primary ink | #142A26 | #F0F4ED |
| Secondary ink | #566B63 | #A4B6AD |
| Accent | #22694E | #C3E86B |
| Success | #17674A | #80D8AB |
| Warning | #8A4920 | #F4C77A |
| Error | #A42830 | #FFADAE |

Use semantic roles derived by the token generator. Do not confuse selected,
running, successful, blocked, or failed states: provide status text and
accessible icons alongside colour. Focus rings and required control outlines
must not depend on colour alone.

Archivo for prose and headings, Geist Mono for commands, filenames, counts and
hashes. Keep normal prose at 16px, compact labels 12–14px, tabular numerals for
live counters. Spacing: 4, 8, 12, 16, 24, 32px; tool panels at 8px radius, controls
at 6px, 1px separators and minimal shadows; generous section spacing for the site.

## Product and website surfaces

Capture is the desktop's primary task. Advanced controls and batch work use
progressive disclosure; library, reader, search and proof belong together.
Public website lead: one installation action, one recorded output specimen, one
source–capture–verify–library visual path. The path is a conceptual diagram,
not a capture recording. Use actual current desktop screenshots only after the
release candidate has run, with version and capture evidence. Do not reuse
old application screenshots as evidence for a new version.

Movement follows real state changes. Focus and keyboard return must work.
Respect reduced motion: do not require animation or color to convey a result.
Remotion / HyperFrames are optional production tools for standalone promotional
walkthroughs; do not install their runtime in the capture or reading application.

## Reviewed guidance for this redesign

Reference-only reads of exact official skill sources: Taste design-taste-frontend
bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb (one subject, task hierarchy, responsive
inspection); UI/UX Pro Max 813772fca40395c162d07851e652ce9f01d1c0f1 (contrast,
target sizes, stable feedback); shadcn 3f0c4acdb926c227e3d39f500802815f8de261c3
(reuse existing components and tokens). Remotion best practices 2d814248b8204fd4ee081ec67a8d334f020a3b88 (standalone video work only); HyperFrames Creative historical official revision be80a308023b224b27a6c8739315d1b6598f149c (real content, declared palette, grounded composition). No third-party skill hooks, dynamic CLIs,
credential access or unreviewed installers are part of the application.
