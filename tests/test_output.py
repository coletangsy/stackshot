from pathlib import Path
from unittest.mock import Mock

import pytest

from stackshot import convert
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
