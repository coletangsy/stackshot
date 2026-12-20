# stackshot Architecture

## Purpose and boundary

`stackshot` converts Markdown, HTML, PDF, and PowerPoint documents into one vertical PNG. It is a local Python package and CLI; it does not publish documents or retain a remote document store.

## Rendering flow

```text
CLI (`src/stackshot/cli.py`) or Python API
        ↓
options + optional layout manifest
        ↓
format adapter (`src/stackshot/adapters/`)
  ├─ Markdown → styled HTML
  ├─ HTML → page or slide states
  ├─ PDF → rendered page images
  └─ PPT/PPTX → LibreOffice PDF → page images
        ↓
pipeline (`pipeline.py`) → stitch (`stitch.py`)
        ↓
one vertical PNG
```

`options.py` normalizes width, scale, gap, background, CSS, and manifest settings. Markdown and HTML use Playwright Chromium for browser rendering; PDF uses PyMuPDF; PowerPoint depends on `soffice`/LibreOffice. `pipeline.py` resolves the appropriate adapter, captures frames, and sends them to the stitcher. The Python API in `__init__.py` shares this path with the CLI.

For HTML slide decks, the adapter captures each `.slide` state separately; ordinary scrolling pages use a full-page screenshot. Format-specific behavior stays in its adapter so each path remains independently testable.

The built-in pipeline checks single-document output paths even for direct calls. The public API checks injected pipelines, and the manifest entry point checks all layout inputs before rendering. Before any directory creation, the shared check rejects unreachable `..` components so creating a directory cannot expose a previously hidden alias. It compares resolved paths and existing file identities.

Single-document rendering keeps intermediate frames in temporary storage and stages the final PNG beside its destination. Layout rendering already stages both tiles and the final PNG under the output directory. Single-document output checks a symlink through its original path before resolving the existing target strictly. Layout output replaces the directory entry itself. Both replace the destination only after successful encoding. Replacement does not preserve inode identity, extended attributes or custom ACLs.

The Markdown adapter resolves relative image tokens before HTML generation. It rejects parent components, resolves image paths strictly and checks the source directory boundary. It emits a local file URL only when the original path reaches a regular file. The temporary document keeps its original base URL for other resources.

## Operational boundaries

- Use `uv sync`, `uv run pytest`, `uv run stackshot ...`, and `uv build` for normal checks.
- Install Chromium with `uv run playwright install chromium` when rendering HTML or Markdown. LibreOffice is required for PPT/PPTX.
- Output PNGs are caller-owned artifacts. Keep temporary source documents, browser state, and generated outputs outside the repository unless a fixture or example is intentionally tracked.
