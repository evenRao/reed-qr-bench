"""Stage verified release distributions that are still missing from PyPI."""

import hashlib
import json
import shutil
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from version import check


def stage(dist, output, package, version):
    try:
        with urlopen(f"https://pypi.org/pypi/{package}/{version}/json", timeout=30) as response:
            published = {entry["filename"]: entry for entry in json.load(response)["urls"]}
    except HTTPError as error:
        if error.code != 404:
            raise
        published = {}
    destination = output / package
    name = package.replace("-", "_")
    for filename in (f"{name}-{version}-py3-none-any.whl", f"{name}-{version}.tar.gz"):
        path = dist / filename
        entry = published.get(filename)
        if entry:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if entry["digests"]["sha256"] != digest or entry["yanked"]:
                raise ValueError(f"Published file differs or is yanked: {filename}")
            print(f"Already published: {filename}")
        else:
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination / filename)


if __name__ == "__main__":
    version = check()
    for package in ("reed-qr-tools", "reed-qr-bench"):
        stage(Path(sys.argv[1]), Path(sys.argv[2]), package, version)
