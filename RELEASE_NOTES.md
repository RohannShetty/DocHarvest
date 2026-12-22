# DocHarvest v11.8.0

A local-first compatibility and documentation release with safer client setup
and a rebuilt project showcase.

### Added

- A packaged, source-traceable compatibility registry: 108 client/surface
  records and one shared skill-path entry. It includes all 19 CC Switch entries,
  Kilo Code, and the wider Skillshare discovery inventory without presenting
  discovered clients as live-tested integrations.
- 41 selectable `docharvest init` route IDs (11 additions). Configuration
  writers, native client commands, and manual setup instructions are distinct.
  `docharvest init --catalog` returns the registry as JSON without reading or
  modifying existing client settings.
- A searchable showcase directory with 20 setup recipes, plus detailed Codex,
  Kilo Code, and OpenCode setup pages. These three pages are excluded from
  indexing until their live verification status changes.

### Changed

- Rebuilt the homepage and documentation navigation, using actual product
  captures. Coverage, optional outputs, MCP profiles, privacy, and recorded
  demonstrations are described accurately; metadata and discovery exports
  follow the registry rather than a keyword list.
- Improved desktop and showcase keyboard navigation, dialog focus and Escape
  handling, clipboard feedback, and reduced-motion behavior.

### Fixed

- Kilo Code JSONC edits preserve comments and unrelated settings; TOML and YAML
  edits reject ambiguous configurations and dry runs avoid displaying existing
  credentials.
- Empty captures report a no-content warning without an extra network probe;
  case-insensitive output-name collisions preserve both documents and links.
- Missing TOML parsing support is reported explicitly rather than silently
  ignoring settings.
- The standalone executable bundles the compatibility registry used by the
  read-only catalog and installer selection, along with the bundled DocHarvest skill.

[Full changelog](CHANGELOG.md)
