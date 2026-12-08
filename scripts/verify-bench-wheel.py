"""Exercise the installed Bench console script from an empty working directory."""

import json
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen


def verify(launcher, directory):
    run = subprocess.run(
        [str(launcher), "--data-dir", "headless", "--run", "smoke"],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if run.returncode:
        raise RuntimeError(run.stderr or run.stdout)
    report = json.loads(run.stdout)
    if report["status"] != "completed" or sum(row["correct"] for row in report["summary"]) != 12:
        raise RuntimeError(f"Installed smoke run failed: {report}")

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    command = [str(launcher), "--no-browser", "--port", str(port), "--data-dir", "ui"]
    with subprocess.Popen(command, cwd=directory) as process:
        try:
            deadline = time.monotonic() + 15
            while True:
                try:
                    with urlopen(url, timeout=2) as response:
                        html = response.read().decode("utf-8")
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic() >= deadline:
                        raise
                    time.sleep(0.15)
            asset = re.search(r'src="(/assets/[^" ]+\.js)"', html)
            if not asset:
                raise RuntimeError("Bench UI is missing the built script")
            with urlopen(url + asset[1], timeout=5) as response:
                if not response.read():
                    raise RuntimeError("Bench could not serve the built script")
            with urlopen(url + "/api/bootstrap", timeout=5) as response:
                corpus_ids = {entry["id"] for entry in json.load(response)["corpora"]}
            if "zxing-subset" not in corpus_ids:
                raise RuntimeError("Installed Bench is missing the bundled ZXing corpus")
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        verify(Path(sys.argv[1]).resolve(), directory)
    print("Installed Bench command, smoke protocol, UI and corpus verified.")
