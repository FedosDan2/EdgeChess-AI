"""Pinned Debian ARM64 Stockfish 12 for Firefly images with glibc 2.31.

Never installs a system package or executes the foreign binary. Keep Debian's
original source and patches with the executable for GPL source availability.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
from urllib.request import urlopen

BASE = "https://deb.debian.org/debian/pool/main/s/stockfish/"
FILES = {
    "stockfish_12-2_arm64.deb": "98c7bedb799ae5007456024a1913561de40a4241913ab45548698903693f6a2f",
    "stockfish_12.orig.tar.gz": "e7e91d29acd48cf8d6aa3f601d40aa66bf6f0fbeff2b9cf345f261019becbd3d",
    "stockfish_12-2.debian.tar.xz": "e50491b16fbd6a3dd5faa273afaea337d0dc1c9ddf995db06aaa974223084528",
}


def prepare(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = directory / name
        if not path.exists():
            temporary = path.with_suffix(path.suffix + ".part")
            with urlopen(BASE + name, timeout=120) as source, temporary.open("wb") as target:
                while block := source.read(1024 * 1024):
                    target.write(block)
            if hashlib.sha256(temporary.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch: {temporary}")
            temporary.replace(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch: {path}")
    unpacked = directory / "unpacked"
    subprocess.run(["dpkg-deb", "-x", str(directory / "stockfish_12-2_arm64.deb"),
                    str(unpacked)], check=True)
    binary = directory / "stockfish"
    binary.write_bytes((unpacked / "usr/games/stockfish").read_bytes())
    header = binary.read_bytes()[:20]
    if header[:4] != b"\x7fELF" or int.from_bytes(header[18:20], "little") != 183:
        raise ValueError("Expected ARM64 ELF executable")
    binary.chmod(0o755)
    upstream = directory / "upstream.tar.gz"
    with tarfile.open(upstream, "w:gz") as archive:
        for name in FILES:
            if not name.endswith(".deb"):
                archive.add(directory / name, arcname=name)
        copyright_path = unpacked / "usr/share/doc/stockfish/copyright"
        archive.add(copyright_path, arcname="copyright")
        data = (json.dumps(FILES, indent=2) + "\n").encode()
        info = tarfile.TarInfo("SHA256.json")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))
    manifest = {
        "version": "12", "distribution_version": "12-2", "architecture": "aarch64",
        "minimum_glibc": "2.31", "url": BASE + "stockfish_12-2_arm64.deb",
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "archive_sha256": hashlib.sha256(upstream.read_bytes()).hexdigest(),
        "license": "GPL-3.0-or-later", "source_distribution": "upstream.tar.gz",
        "note": "Compatibility build, not Stockfish 19; source tar and Debian patches included.",
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared Stockfish 12 ARM64: {directory}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
