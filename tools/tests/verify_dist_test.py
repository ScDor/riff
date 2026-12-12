"""Exercise the release gate with Hatchling archives."""

import tarfile
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

import pytest
from hatchling.build import build_sdist, build_wheel

from tools.verify_dist import verify_dist


def test_verify_dist(tmp_path: Path) -> None:
    """Reject extra, incomplete and damaged distributions."""
    wheel = tmp_path / build_wheel(str(tmp_path))
    source = tmp_path / build_sdist(str(tmp_path))
    verify_dist(tmp_path)

    extra = tmp_path / "old.whl"
    extra.touch()
    with pytest.raises(SystemExit, match="Expected only"):
        verify_dist(tmp_path)
    extra.unlink()

    source_bytes = source.read_bytes()
    source.write_bytes(source_bytes[:-1])
    with pytest.raises(EOFError):
        verify_dist(tmp_path)
    with tarfile.open(source, "w:gz"):
        pass
    with pytest.raises(KeyError, match="riff/riff.py"):
        verify_dist(tmp_path)
    source.write_bytes(source_bytes)

    info = f"riff-{version('riff')}.dist-info"
    with ZipFile(wheel) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    with ZipFile(wheel, "w") as archive:
        for name, data in files.items():
            if name not in (
                "riff/utils.py",
                f"{info}/WHEEL",
                f"{info}/entry_points.txt",
            ):
                archive.writestr(name, data)
    with pytest.raises(KeyError, match="riff/utils.py"):
        verify_dist(tmp_path)
    with ZipFile(wheel, "a") as archive:
        archive.writestr("riff/utils.py", files["riff/utils.py"])
    with pytest.raises(KeyError, match="WHEEL"):
        verify_dist(tmp_path)
    with ZipFile(wheel, "a") as archive:
        archive.writestr(f"{info}/WHEEL", files[f"{info}/WHEEL"])
        archive.writestr(
            f"{info}/entry_points.txt", "[console_scripts]\nother = riff.riff:app"
        )
    with pytest.raises(SystemExit, match="console script"):
        verify_dist(tmp_path)

    wheel.write_bytes(wheel.read_bytes().replace(b"other =", b"wrong ="))
    with pytest.raises(SystemExit, match="Corrupt wheel member"):
        verify_dist(tmp_path)
