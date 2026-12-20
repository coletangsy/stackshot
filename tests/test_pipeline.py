from pathlib import Path

import pytest
from PIL import Image

from stackshot.options import ConvertOptions
from stackshot.pipeline import StackshotPipeline


class FakeAdapter:
    def __init__(self, color):
        self.color = color
        self.calls = []

    def render(self, input_path, work_dir, options):
        self.calls.append((Path(input_path), Path(work_dir), options))
        frame = Path(work_dir) / "frame.png"
        Image.new("RGB", (options.width, 10), self.color).save(frame)
        return [frame]


def test_pipeline_selects_adapter_by_extension_and_stitches(tmp_path):
    adapter = FakeAdapter("red")
    pipeline = StackshotPipeline(adapters={".html": adapter})
    source = tmp_path / "page.html"
    target = tmp_path / "out.png"
    source.write_text("<p>Hello</p>", encoding="utf-8")

    pipeline.convert(source, target, ConvertOptions(width=120))

    assert adapter.calls[0][0] == source
    with Image.open(target) as image:
        assert image.size == (120, 10)


def test_pipeline_rejects_unsupported_extension(tmp_path):
    source = tmp_path / "input.txt"
    source.write_text("hello", encoding="utf-8")
    pipeline = StackshotPipeline(adapters={})

    with pytest.raises(ValueError, match="Unsupported input format"):
        pipeline.convert(source, tmp_path / "out.png", ConvertOptions())


def test_single_output_follows_symlink_and_preserves_mode(tmp_path):
    target = tmp_path / "result.png"
    target.write_bytes(b"old")
    target.chmod(0o600)
    link = tmp_path / "link.png"
    link.symlink_to(target.name)
    source = tmp_path / "page.html"
    source.touch()

    StackshotPipeline({".html": FakeAdapter("red")}).convert(source, link, ConvertOptions(width=120))

    assert link.is_symlink()
    assert target.stat().st_mode & 0o777 == 0o600
    with Image.open(target) as image:
        assert image.size == (120, 10)


def test_direct_pipeline_rejects_source_alias_before_render(tmp_path):
    source = tmp_path / "page.html"
    source.write_bytes(b"original")
    alias = tmp_path / "output.png"
    alias.symlink_to(source)
    adapter = FakeAdapter("red")

    with pytest.raises(ValueError, match="page.html"):
        StackshotPipeline({".html": adapter}).convert(source, alias, ConvertOptions(width=120))

    assert not adapter.calls
    assert source.read_bytes() == b"original"
    assert alias.is_symlink()
