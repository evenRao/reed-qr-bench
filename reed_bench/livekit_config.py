"""Interactive setup for the optional LiveKit Cloud voice credentials."""

import os
import shutil
import warnings
from getpass import GetPassWarning, getpass
from importlib.util import find_spec
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from dotenv import dotenv_values, set_key

from . import ROOT, dotenv_path, state_directory

FIELDS = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")


def cloud_url(value):
    url = value.strip()
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme == "wss"
            and parsed.hostname
            and parsed.username is None
            and not any(char.isspace() for char in url)
        ):
            return url
    except ValueError:
        pass
    raise ValueError("Enter a valid wss:// LiveKit Cloud project URL")


def _save_credentials(path, values):
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=".livekit-", delete=False) as stream:
        staged = Path(stream.name)
    try:
        if path.exists():
            shutil.copyfile(path, staged)
        for field, value in zip(FIELDS, values, strict=True):
            set_key(str(staged), field, value)
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def configure_livekit(*, first_run=False, root=ROOT):
    path = dotenv_path(root)
    marker = state_directory(root) / ".livekit-cloud-setup"
    if first_run:
        if marker.is_file():
            return
        existing = dotenv_values(path)
        if all(os.environ.get(field, existing.get(field)) for field in FIELDS):
            return
        while True:
            answer = input("Set up LiveKit Cloud voice control? [y/N] ").strip().lower()
            if answer in ("y", "yes"):
                break
            if answer in ("", "n", "no"):
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.touch()
                return
            print("Enter yes or no.")

    url = cloud_url(input("LiveKit Cloud project URL: "))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            key = getpass("LiveKit API key: ").strip()
            secret = getpass("LiveKit API secret: ").strip()
    except GetPassWarning as error:
        raise ValueError("Use a terminal that supports hidden credential entry") from error
    if not key or not secret:
        raise ValueError("Enter both a LiveKit API key and API secret")
    _save_credentials(path, (url, key, secret))
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    print(f"LiveKit Cloud credentials saved to {path}.")
    if any(field in os.environ for field in FIELDS):
        print("LiveKit environment variables take precedence over credentials in .env.")
    if find_spec("livekit.agents") is None:
        print("Install voice support with: uv tool install --force 'reed-qr-bench[voice]'")
