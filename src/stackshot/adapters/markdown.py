from dataclasses import replace
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

from ..options import ConvertOptions
from .html import HtmlAdapter


BUILTIN_CSS = """
body {
  margin: 0;
  background: #ffffff;
}
.markdown-body {
  box-sizing: border-box;
  max-width: 980px;
  margin: 0 auto;
  padding: 48px;
  color: #24292f;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: 16px;
  line-height: 1.55;
}
.markdown-body h1,
.markdown-body h2 {
  border-bottom: 1px solid #d0d7de;
  padding-bottom: 0.3em;
}
.markdown-body pre {
  background: #f6f8fa;
  border-radius: 6px;
  overflow: auto;
  padding: 16px;
}
.markdown-body code {
  background: #f6f8fa;
  border-radius: 4px;
  padding: 0.2em 0.4em;
}
.markdown-body pre code {
  background: transparent;
  padding: 0;
}
.markdown-body table {
  border-collapse: collapse;
  width: 100%;
}
.markdown-body th,
.markdown-body td {
  border: 1px solid #d0d7de;
  padding: 6px 13px;
}
.markdown-body img {
  max-width: 100%;
}
"""


def _image_url(src: str, source_dir: Path) -> str:
    try:
        url = urlsplit(src)
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            return src
        relative = Path(unquote(url.path, errors="strict"))
        if relative.anchor or ".." in relative.parts:
            return "about:blank"
        original = source_dir / relative
        image = original.resolve(strict=True)
        if not image.is_relative_to(source_dir):
            return "about:blank"
        # Resolving a link can collapse "file/.." even when traversal is impossible.
        if not original.is_file():
            return src
    except (OSError, RuntimeError, ValueError):
        # An unusable image should not prevent rendering the document.
        return src
    return urlsplit(image.as_uri())._replace(query=url.query, fragment=url.fragment).geturl()


def markdown_to_html_document(
    markdown_text: str, css_text: str | None, *, source_dir: Path | None = None
) -> str:
    markdown = MarkdownIt("commonmark").enable("table")
    env = {}
    tokens = markdown.parse(markdown_text, env)
    if source_dir is not None:
        root = source_dir.resolve()
        for block in tokens:
            for token in block.children or ():
                if token.type == "image":
                    token.attrSet("src", _image_url(token.attrGet("src"), root))
    body = markdown.renderer.render(tokens, markdown.options, env)
    css = BUILTIN_CSS if css_text is None else f"{BUILTIN_CSS}\n{css_text}"
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<style>{css}</style></head><body><main class=\"markdown-body\">"
        f"{body}</main></body></html>"
    )


class MarkdownAdapter:
    def __init__(self, html_adapter: HtmlAdapter | None = None):
        self.html_adapter = html_adapter or HtmlAdapter()

    def render(self, input_path: Path, work_dir: Path, options: ConvertOptions) -> list[Path]:
        markdown_text = input_path.read_text(encoding="utf-8")
        css_text = options.css_path.read_text(encoding="utf-8") if options.css_path else None
        html = markdown_to_html_document(markdown_text, css_text, source_dir=input_path.parent)
        html_path = work_dir / f"{input_path.stem or 'markdown'}.html"
        html_path.write_text(html, encoding="utf-8")
        html_options = replace(options, css_path=None)
        return self.html_adapter.render(html_path, work_dir, html_options)
