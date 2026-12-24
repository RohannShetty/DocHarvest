# Media evidence and freshness

A product screenshot is evidence of the rendered application, not a brand illustration. The machine-readable `docs/media-manifest.json` is the source of truth for current product shots. An empty manifest has status `unavailable`; README and site must show text-only output evidence instead. Historical files remain available in Git history and must not be presented as current.

## Record actual captures

Run the exact installed candidate or its verified packaged browser companion against a deterministic loopback fixture containing only synthetic public-like content and no private data. Record the actual command, artifact SHA-256, product source commit, version, fixture identity/hash, date UTC, viewport CSS size, DPR, theme, visible screen and screenshot SHA-256. Record native desktop or packaged browser separately; never claim a browser-companion image is the native window. Do not create an image with a generator or redraw a capture.

Store screenshots under `assets/product/<shot>.png`; the site copy under `docs/public/assets/product/<shot>.png` must be byte-identical. Reference only manifested shots. Use the same underlying image and accurate visible state in README/site. If no actual capture exists, leave both free of product shots.

The product source SHA must be the commit used to build the application, not the commit that adds the evidence manifest (which would be circular). On a release candidate with full Git history, verify its ancestry and that the application did not change between the built commit and the published source. Record the final package digest and actual screenshot evidence outside Git if binary packages are not tracked. A hash/manifest test establishes integrity and reference consistency, not that a screenshot was really captured; the independent packaged runtime and visual check is still required.

Current status: captured. The Windows hosted browser companion completed its GUI acceptance journey on 2026-12-24. The manifest records two unchanged PNGs from that run at 1366×900, dark theme and DPR 1. The timestamp records the end of the successful GUI session. These images show only synthetic loopback content. The raw fixture hash records the actual Windows checkout bytes. The website browser gate is separate; the screenshots do not qualify it or the native WebView desktop window.
