"""Verify an offline release without running ARM64 code or contacting a board."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def verify(archive):
    expected, name = archive.with_suffix(archive.suffix + ".sha256").read_text().strip().split("  ", 1)
    if name != archive.name or digest(archive) != expected:
        raise ValueError(f"Archive checksum mismatch: {archive}")
    cache = ROOT / ".cache/firefly-release"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="verify-", dir=cache) as temporary:
        directory = Path(temporary)
        with tarfile.open(archive, "r:gz") as source:
            members = source.getmembers()  # Read through gzip EOF, including its CRC.
            if len({member.name for member in members}) != len(members):
                raise ValueError("Duplicate archive members")
            source.extractall(directory, filter="data")
        manifest = directory / "FILES.sha256"
        recorded = set()
        for line in manifest.read_text().splitlines():
            sha256, relative = line.split("  ", 1)
            path = directory / relative
            if not path.resolve().is_relative_to(directory.resolve()):
                raise ValueError(f"Escaping manifest path: {relative}")
            if not path.is_file() or digest(path) != sha256:
                raise ValueError(f"Release checksum mismatch: {relative}")
            recorded.add(relative)
        files = {str(path.relative_to(directory)) for path in directory.rglob("*") if path.is_file()}
        if files - recorded != {"FILES.sha256"}:
            raise ValueError(f"Unmanifested files: {files - recorded}")
        package = json.loads((directory / "PACKAGE.json").read_text())
        backend, = package["backends"]
        if not package["standalone"] or not package["offline"]:
            raise ValueError("Not a standalone offline package")
        model = directory / "convert/artifacts/chess3d_m"
        report = json.loads((model / backend / "comparison.json").read_text())
        metadata = json.loads((model / "model.json").read_text())
        if not (report["passed"]
                and report["onnx_sha256"] == metadata["split_onnx_sha256"]
                and report["rknn_sha256"] == digest(model / backend / "model.rknn")):
            raise ValueError("Model verification mismatch")
        if list(model.glob("*/model.rknn")) != [model / backend / "model.rknn"]:
            raise ValueError("Unexpected extra RKNN models")
        for required in ("edgechess.sh", "web/frontend/dist/index.html",
                         "artifacts/tts/ru_RU-irina-medium.onnx",
                         ".runtime/site-packages/rknnlite/__init__.py",
                         ".runtime/site-packages/piper/__init__.py"):
            if not (directory / required).is_file():
                raise ValueError(f"Missing runtime component: {required}")
        if (directory / "START_HERE.md").exists():
            raise ValueError("START_HERE.md must remain on the build computer")
        for binary in (directory / ".runtime/python/bin/python3.10", directory / "stockfish/stockfish"):
            header = binary.read_bytes()[:20]
            if header[:4] != b"\x7fELF" or int.from_bytes(header[18:20], "little") != 183:
                raise ValueError(f"Expected ARM64 executable: {binary}")
        engine = json.loads((directory / "stockfish/manifest.json").read_text())
        for name, key in (("stockfish", "binary_sha256"), ("upstream.tar.gz", "archive_sha256")):
            if digest(directory / "stockfish" / name) != engine[key]:
                raise ValueError(f"Engine integrity mismatch: {name}")
        print(f"PASS {archive.name}: {backend}, {len(recorded)} verified files, "
              f"{archive.stat().st_size / 1024**2:.1f} MiB; no ARM64 code executed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    for path in parser.parse_args().archives:
        verify(path)
