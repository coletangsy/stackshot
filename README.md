# stackshot

`stackshot` converts Markdown, HTML, PDF, and PowerPoint files into one vertical PNG.

## Maintainer Documentation

- [Repository guidance](AGENTS.md)
- [Architecture overview](ARCHITECTURE.md)
- [Changelog](CHANGELOG.md)

## Usage

```sh
uv sync
uv run stackshot input.md -o output.png
uv run stackshot input.pdf -o output.png
uv run stackshot input.pptx -o output.png
uv run stackshot input.html -o output.png
uv run pytest
uv build
```

Choose an output distinct from every input, including the layout manifest and stylesheet. Stackshot rejects aliases such as symbolic and hard links to those files. A directory before `..` in the output path must already be traversable. New output subdirectories after the last `..` are supported.

The built-in pipeline stages each final PNG in the destination directory before replacement. You need write access to that directory. Single-document output follows a symlink only when it reaches an existing writable file. Broken links are rejected even when only the final file is missing. Replacement copies ordinary permission bits from the existing file. Layout output replaces the directory entry, including a symlink. Other hard links retain the previous file.

The default output width is `1200px`.

```sh
uv run stackshot INPUT -o OUTPUT --width 1200 --scale 1 --gap 0 --bg "#ffffff" --css custom.css
```

Markdown uses built-in GitHub-like CSS unless `--css` is provided.

Relative Markdown images such as `![Chart](<images/sales chart.png>)` resolve under each Markdown file’s directory. Use a path without parent components (`..`). Links that lead outside that directory are blocked for these images. Broken image symlinks behave like missing images and do not stop conversion. This rule does not change ordinary links, raw HTML, remote URLs or CSS. Render only trusted documents.

## Layout manifests

Use `--config` to compose local source documents into a two-column PNG:

```sh
uv run stackshot --config layout.toml -o comparison.png
```

```toml
columns = 2
inputs = ["left.md", "right.pdf", "appendix.pptx"]
width = 1200
gap = 16
bg = "#ffffff"
css = "shared.css"
```

`inputs` and `css` paths are relative to the manifest. The optional `width`,
`scale`, `gap`, and `bg` values apply to every source; use the manifest rather
than rendering flags with `--config`. The stylesheet applies only to Markdown
and HTML sources.

## Python API

```python
from stackshot import convert

convert("input.md", "output.png", width=1200)
```

## Runtime Dependencies

HTML and Markdown rendering uses Playwright. Install browser binaries with:

```sh
uv run playwright install chromium
```

PowerPoint conversion requires LibreOffice or `soffice` on `PATH`.

## HTML Slide Decks

For HTML decks that use `.slide` elements and JavaScript navigation, `stackshot` captures each slide state separately and stitches those screenshots vertically. Regular scrolling HTML pages still use a normal full-page screenshot.

## Repository language

Write all repository content in English. Check new and edited content against the [language rules](AGENTS.md#repository-language) before opening a pull request.
