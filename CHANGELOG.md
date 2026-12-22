# Changelog

## [Unreleased]

### Changed

- Moved owner assignment and merged remote branch cleanup from GitHub Actions to local commands.

### Fixed

- Resolve relative Markdown images within each document directory in single and two-column conversions. Keep broken image symlinks from displaying unrelated images.
- Preserve previous single-document PNGs when encoding fails and clean up partial output. Reject broken single-document output symlinks before rendering.
- Reject output paths that would overwrite a source document, manifest or stylesheet, including aliases hidden behind a missing directory followed by `..`.

### Added

- Added merged same-repository branch cleanup with pre-delete branch checks, an explicit SHA lease, and 22 regression tests.

### Documentation

- Added English contribution guidelines, issue and PR templates, and automatic owner assignment for new issues and same-repository PRs.
- Added repository guidance links, a renderer and adapter architecture overview, and a changelog on 2026-11-07.

This file starts tracking from 2026-11-07. Earlier implementation history remains in Git and the existing domain documents.
