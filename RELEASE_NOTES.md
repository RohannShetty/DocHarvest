# DocHarvest v11.9.0

A broader public-content capture workflow, safer refreshes and a redesigned capture workbench.

### Added

- Capture public documentation, articles and wikis within a relevant same-site scope.
- Report discovered, captured, failed, retained, revalidated and removed pages. Preserve prior verified active output when a refresh is incomplete.
- Revalidate eligible unchanged library pages. Use `--full-refresh` to bypass DocHarvest conditional reuse.
- Single-source and batch jobs with retained process-session results, original-setting retry and a confined reader with source provenance.

### Changed

- Guard public requests, redirects, robots and access challenges. Retry bounded transient failures; manual retry still repeats the whole source.
- Refresh the DocHarvest Fieldnotes identity across desktop and website. Old screenshots do not represent this app.

Windows installed-wheel GUI companion passed the actual capture, cancellation, retry, reader and layout acceptance journey. The standalone Windows executable passed version, help and a controlled two-page loopback capture. The static website also passed 27 Edge page-width checks with zero reported HTTP errors. All 13 review CI jobs passed. This evidence does not establish native interactive desktop GUI qualification.

[Full changelog](CHANGELOG.md)
