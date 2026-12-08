"""Provision the pinned local LiveKit server for an explicit CLI setup request."""

import hashlib
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

from . import INSTALLED, ROOT, __version__, state_directory

VERSION = "1.13.10"
UPSTREAM = f"https://github.com/livekit/livekit/releases/download/v{VERSION}"
MAC_RELEASE = f"https://github.com/evenRao/reed-qr-bench/releases/download/v{__version__}"
UPSTREAM_ASSETS = {
    ("Linux", "amd64"): "c25a3e45fb922e9a93c6443d10c0ed041ba64342097e38632331736630283165",
    ("Linux", "arm64"): "ff60607e1931ff078576882fa11c087aa5821d635ac0c47f56ff77e203e32006",
    ("Windows", "amd64"): "fd4b7c2c3c1e4c71adaa4f6a046ad1c0abaaaf1e09fae904b35bf231ffae11d2",
    ("Windows", "arm64"): "887587684dae37cd21db8a16c1bae0647a48868bfaf49f6dc4e5972de4d850f1",
}


def executable_path(root=ROOT):
    cache = state_directory(root) if INSTALLED and root == ROOT else root / ".cache"
    name = "livekit-server.exe" if os.name == "nt" else "livekit-server"
    return cache / "livekit" / VERSION / name


def _asset(system, machine):
    arch = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(
        machine.lower()
    )
    if system == "Darwin" and arch:
        return f"{MAC_RELEASE}/livekit_{VERSION}_darwin_{arch}.tar.gz", None
    if digest := UPSTREAM_ASSETS.get((system, arch)):
        suffix = "zip" if system == "Windows" else "tar.gz"
        return f"{UPSTREAM}/livekit_{VERSION}_{system.lower()}_{arch}.{suffix}", digest
    raise ValueError(f"Local LiveKit setup has no build for {system} {machine}")


def _copy_executable(archive, name, target):
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as package, package.open(name) as source:
            with target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
    else:
        with tarfile.open(archive, "r:gz") as package:
            member = package.getmember(name)
            if not member.isfile():
                raise ValueError("LiveKit archive has no regular executable")
            with package.extractfile(member) as source, target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
    target.chmod(0o755)


def install_livekit(root=ROOT):
    target = executable_path(root)
    if target.is_file():
        return target
    existing = shutil.which(target.name)
    if existing:
        try:
            result = subprocess.run(
                [existing, "--version"], capture_output=True, text=True, timeout=5, check=False
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
        else:
            if result.returncode == 0 and result.stdout.split()[-1:] == [VERSION]:
                return Path(existing).resolve()

    url, expected = _asset(platform.system(), platform.machine())
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        directory = Path(staging)
        archive = directory / url.rsplit("/", 1)[-1]
        if expected is None:
            with urlopen(url + ".sha256", timeout=30) as response:
                expected = response.read(64).decode("ascii")
        digest = hashlib.sha256()
        with urlopen(url, timeout=30) as response, archive.open("wb") as destination:
            while chunk := response.read(128 * 1024):
                destination.write(chunk)
                digest.update(chunk)
                if destination.tell() > 64 * 1024 * 1024:
                    raise ValueError("LiveKit archive exceeded 64 MiB")
        if digest.hexdigest() != expected:
            raise ValueError("LiveKit archive checksum mismatch")
        executable = directory / target.name
        _copy_executable(archive, target.name, executable)
        os.replace(executable, target)
    return target
