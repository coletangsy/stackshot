import tempfile
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image

from stackshot import ConvertOptions, convert, pipeline
from stackshot.adapters.pdf import PdfAdapter
from stackshot.cli import main


@pytest.mark.parametrize("alias", ["same", "relative", "symlink", "hardlink"])
def test_source_collision_is_rejected_before_render(tmp_path, monkeypatch, capsys, alias):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "original.md"
    source.write_bytes(b"original")
    output = tmp_path / "out.png"
    if alias == "same":
        output = source
    elif alias == "relative":
        output = Path(source.name)
    elif alias == "symlink":
        output.symlink_to(source)
    else:
        output.hardlink_to(source)

    pipeline = Mock()
    with pytest.raises(ValueError, match="original.md"):
        convert(source, output, pipeline=pipeline)
    pipeline.convert.assert_not_called()
    assert main([str(source), "-o", str(output)]) == 1
    assert "original.md" in capsys.readouterr().err
    assert source.read_bytes() == b"original"
    assert output.samefile(source)
    assert output.is_symlink() == (alias == "symlink")


@pytest.mark.parametrize("name", ["layout.toml", "second.md", "style.css"])
def test_manifest_protects_all_declared_inputs(tmp_path, capsys, name):
    config = tmp_path / "layout.toml"
    config.write_text('columns=2\ninputs=["first.md","second.md"]\ncss="style.css"')
    for item in ("first.md", "second.md", "style.css"):
        (tmp_path / item).write_bytes(b"original")
    output = tmp_path / "out.png"
    output.hardlink_to(tmp_path / name)
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}

    assert main(["--config", str(config), "-o", str(output)]) == 1
    assert name in capsys.readouterr().err
    assert before == {p: p.read_bytes() for p in tmp_path.iterdir()}
    assert output.samefile(tmp_path / name)


def test_single_stylesheet_is_protected(tmp_path):
    source = tmp_path / "note.md"
    source.touch()
    css = tmp_path / "style.css"
    css.write_bytes(b"body {}")
    with pytest.raises(ValueError, match="style.css"):
        convert(source, css, css=css)
    assert css.read_bytes() == b"body {}"


@pytest.mark.parametrize("layout", [False, True])
@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("failure", ["render", "partial_frame", "encode"])
def test_failed_conversion_cleans_up_and_can_retry(tmp_path, monkeypatch, layout, existing, failure):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    source = tmp_path / "note.pdf"
    source.touch()
    config = tmp_path / "layout.toml"
    config.write_text('columns=2\ninputs=["note.pdf"]\nwidth=40')
    output = tmp_path / "out.png"
    if existing:
        Image.new("RGB", (1, 1), "blue").save(output)
    args = ["--config", str(config)] if layout else [str(source), "--width", "40"]
    args.extend(["-o", str(output)])
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}

    def render(self, source, work_dir, options):
        frame = work_dir / "frame.png"
        Image.new("RGB", (40, 20), "red").save(frame)
        return [frame]

    def fail(*args, **kwargs):
        if failure == "encode":
            args[1].write_bytes(b"partial")
        elif failure == "partial_frame":
            (args[2] / "frame.png").write_bytes(b"partial")
        raise OSError("Simulated failure")

    monkeypatch.setattr(PdfAdapter, "render", render)
    with monkeypatch.context() as patch:
        if failure in {"render", "partial_frame"}:
            patch.setattr(PdfAdapter, "render", fail)
        else:
            patch.setattr(pipeline, "stitch_document_tiles" if layout else "stitch_frames", fail)
        assert main(args) == 1
    assert before == {p: p.read_bytes() for p in tmp_path.iterdir()}
    assert main(args) == 0
    with Image.open(output) as image:
        assert image.size == (40, 10 if layout else 20)
        assert image.getpixel((0, 0)) == (255, 0, 0)
    assert set(tmp_path.iterdir()) == set(before) | {output}


@pytest.mark.parametrize("name", ["first.pdf", "second.pdf", "layout.toml", "style.css"])
def test_missing_parent_before_dotdot_cannot_hide_input_alias(tmp_path, monkeypatch, name):
    config = tmp_path / "layout.toml"
    config.write_text('columns=2\ninputs=["first.pdf","second.pdf"]\ncss="style.css"')
    for item in ("first.pdf", "second.pdf", "style.css"):
        (tmp_path / item).write_bytes(b"original")
    source = tmp_path / name
    alias = tmp_path / "output.png"
    alias.hardlink_to(source)
    output = tmp_path / "missing" / ".." / alias.name
    render = Mock(side_effect=AssertionError("Unexpected render"))
    monkeypatch.setattr(PdfAdapter, "render", render)
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}

    assert main(["--config", str(config), "-o", str(output)]) == 1
    if name == "first.pdf":
        assert main([str(source), "-o", str(output)]) == 1
        injected = Mock()
        with pytest.raises(ValueError, match="missing"):
            convert(source, output, pipeline=injected)
        injected.convert.assert_not_called()
        with pytest.raises(ValueError, match="missing"):
            pipeline.StackshotPipeline.default().convert(source, output, ConvertOptions())
    render.assert_not_called()
    assert alias.samefile(source)
    assert before == {p: p.read_bytes() for p in tmp_path.iterdir()}


@pytest.mark.parametrize("layout", [False, True])
def test_missing_parent_before_case_variant_preserves_source(tmp_path, monkeypatch, layout):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"original")
    config = tmp_path / "layout.toml"
    config.write_text('columns=2\ninputs=["source.pdf"]')
    output = tmp_path / "missing" / ".." / "SOURCE.PDF"
    args = ["--config", str(config)] if layout else [str(source)]
    render = Mock()
    monkeypatch.setattr(PdfAdapter, "render", render)

    assert main([*args, "-o", str(output)]) == 1
    render.assert_not_called()
    assert not (tmp_path / "missing").exists()
    assert source.read_bytes() == b"original"


def test_reachable_parent_allows_new_output_directory(tmp_path, monkeypatch):
    source = tmp_path / "note.pdf"
    source.touch()
    folder = tmp_path / "existing"
    folder.mkdir()
    output = folder / ".." / "new" / "out.png"

    def render(self, source, work_dir, options):
        frame = work_dir / "frame.png"
        Image.new("RGB", (10, 10), "red").save(frame)
        return [frame]

    monkeypatch.setattr(PdfAdapter, "render", render)
    convert(source, output, width=10)
    with Image.open(tmp_path / "new" / "out.png") as image:
        assert image.getpixel((0, 0)) == (255, 0, 0)


@pytest.mark.parametrize("target", ["absent/../other.txt", "file/../other.txt", "missing.png"])
def test_single_output_refuses_broken_symlink(tmp_path, monkeypatch, target):
    source = tmp_path / "note.pdf"
    source.touch()
    (tmp_path / "file").touch()
    other = tmp_path / "other.txt"
    other.write_bytes(b"unrelated")
    output = tmp_path / "broken.png"
    output.symlink_to(target)
    assert not output.exists()
    entries = set(tmp_path.iterdir())
    render = Mock(side_effect=AssertionError("Unexpected render"))
    monkeypatch.setattr(PdfAdapter, "render", render)

    assert main([str(source), "-o", str(output)]) == 1
    with pytest.raises(OSError, match="broken.png"):
        convert(source, output)

    render.assert_not_called()
    assert output.readlink() == Path(target)
    assert other.read_bytes() == b"unrelated"
    assert set(tmp_path.iterdir()) == entries


def test_layout_replaces_symlink_entry_without_following_it(tmp_path, monkeypatch):
    (tmp_path / "note.pdf").touch()
    config = tmp_path / "layout.toml"
    config.write_text('columns=2\ninputs=["note.pdf"]\nwidth=20')
    other = tmp_path / "other.txt"
    other.write_bytes(b"unrelated")
    output = tmp_path / "out.png"
    output.symlink_to("absent/../other.txt")
    frame = tmp_path / "frame.png"
    Image.new("RGB", (10, 10), "red").save(frame)
    monkeypatch.setattr(PdfAdapter, "render", Mock(return_value=[frame]))

    assert main(["--config", str(config), "-o", str(output)]) == 0
    assert not output.is_symlink()
    assert other.read_bytes() == b"unrelated"
    with Image.open(output) as image:
        assert image.size == (20, 10)
