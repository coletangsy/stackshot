import pytest

from stackshot.adapters.markdown import markdown_to_html_document


def test_markdown_to_html_document_includes_builtin_css_and_body_content():
    html = markdown_to_html_document("# Title\n\n- one\n- two", css_text=None)

    assert "<h1>Title</h1>" in html
    assert "<li>one</li>" in html
    assert ".markdown-body" in html
    assert "<body><main class=\"markdown-body\">" in html


def test_markdown_to_html_document_appends_custom_css():
    html = markdown_to_html_document("# Title", css_text="h1 { color: red; }")

    assert "h1 { color: red; }" in html


def test_markdown_resolves_only_document_images(tmp_path):
    folder = tmp_path / "source & notes"
    folder.mkdir()
    image = folder / "a b.png"
    image.touch()
    css = "body { background: url(a%20b.png); }"
    html = markdown_to_html_document(
        '![local](<a b.png?size=1#part>) [link](a%20b.png)\n\n'
        '![remote](https://example.org/a.png) ![missing](missing.png)\n\n'
        '<img src="a%20b.png">',
        css,
        source_dir=folder,
    )

    assert f'src="{image.as_uri()}?size=1#part"' in html
    assert 'href="a%20b.png"' in html
    assert 'src="https://example.org/a.png"' in html
    assert 'src="missing.png"' in html
    assert '<img src="a%20b.png">' in html
    assert css in html
    assert "<base" not in html


def test_markdown_does_not_resolve_images_outside_source_directory(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    outside = tmp_path / "outside.png"
    outside.touch()
    (folder / "alias.png").symlink_to(outside)

    html = markdown_to_html_document(
        "![parent](../outside.png) ![encoded](%2e%2e%2foutside.png) ![link](alias.png)",
        None,
        source_dir=folder,
    )

    assert "file:" not in html
    assert html.count('src="about:blank"') == 3


@pytest.mark.parametrize("target", ["absent/../other.png", "file/../other.png", "other.png"])
def test_image_symlink_must_reach_its_target(tmp_path, target):
    image = tmp_path / "other.png"
    image.touch()
    (tmp_path / "file").touch()
    link = tmp_path / "chart.png"
    link.symlink_to(target)

    html = markdown_to_html_document("![chart](chart.png)", None, source_dir=tmp_path)

    if target == "other.png":
        assert f'src="{image.as_uri()}"' in html
    else:
        assert not link.is_file()
        assert 'src="chart.png"' in html
        assert "other.png" not in html


def test_adapter_uses_each_source_directory(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from stackshot.adapters.markdown import MarkdownAdapter
    from stackshot.options import ConvertOptions

    monkeypatch.chdir(tmp_path)
    browser = Mock()
    for name in ("left", "right"):
        folder = tmp_path / name
        folder.mkdir()
        image = folder / "chart.png"
        image.touch()
        source = folder / "note.md"
        source.write_text("![chart](chart.png)")
        MarkdownAdapter(browser).render(source, tmp_path, ConvertOptions())
        html = browser.render.call_args.args[0].read_text()
        assert f'src="{image.as_uri()}"' in html
