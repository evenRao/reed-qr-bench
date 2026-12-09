import argparse
import asyncio
import json
import sys
import webbrowser
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Thread

from aiohttp import web

from . import ROOT, __version__
from .livekit_config import configure_livekit
from .livekit_install import install_livekit
from .replay import read_evidence
from .server import SUPERVISOR, create_app


def main(*, open_browser=False):
    parser = argparse.ArgumentParser(description="REED QR Bench")
    parser.add_argument("--version", action="version", version=f"REED QR Bench {__version__}")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Print the local URL only")
    parser.add_argument(
        "--setup-livekit",
        action="store_true",
        help="Prepare local LiveKit and offer Cloud voice setup in a terminal",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        help="Separate evidence directory for another host or headless verification",
    )
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument(
        "--configure-livekit",
        action="store_true",
        help="Set LiveKit Cloud voice credentials and exit",
    )
    operation.add_argument(
        "--run", type=Path, help="Execute a JSON protocol file or a bundled protocol name"
    )
    operation.add_argument(
        "--replay", type=Path, help="Verify and replay a previously exported evidence ZIP"
    )
    parser.add_argument(
        "--allow-cloud",
        action="store_true",
        help="Explicitly allow paid requests when replaying cloud evidence",
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    interactive = sys.stdin.isatty() and sys.stderr.isatty()
    if args.configure_livekit and not interactive:
        parser.error("--configure-livekit requires an interactive terminal")
    try:
        executable = (
            install_livekit() if args.setup_livekit and not args.configure_livekit else None
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"LiveKit setup failed: {error}\n")
    if executable:
        print(f"Local LiveKit server ready: {executable}", file=sys.stderr, flush=True)
    first_run_setup = (
        executable and interactive and not (args.run or args.replay or args.no_browser)
    )
    if args.configure_livekit or first_run_setup:
        try:
            configure_livekit(first_run=not args.configure_livekit)
        except (EOFError, KeyboardInterrupt):
            parser.exit(1, "LiveKit Cloud setup cancelled.\n")
        except (OSError, ValueError) as error:
            parser.exit(1, f"LiveKit Cloud setup failed: {error}\n")
        if args.configure_livekit:
            return
    if args.run or args.replay:

        async def headless():
            app = create_app(data_dir=args.data_dir, livekit_executable=executable)
            supervisor = app[SUPERVISOR]
            recording_path = None
            try:
                if args.replay:
                    previous, cases, recording = read_evidence(args.replay.read_bytes())
                    config = previous["config"]
                    if any(":" in m for m in config["implementations"]) and not args.allow_cloud:
                        raise ValueError("Replaying cloud evidence requires --allow-cloud")
                    config.update(corpus_id=None, image_ids=[])
                    supervisor.replay_cases = cases
                    if recording:
                        with NamedTemporaryFile(
                            dir=supervisor.store.root, suffix=".video", delete=False
                        ) as stream:
                            recording_path = Path(stream.name)
                            stream.write(recording)
                        supervisor.recordings["replay"] = recording_path
                        config["recording_id"] = "replay"
                    run = await supervisor.start(config)
                    run["replayed_from"] = previous["id"]
                else:
                    protocol = args.run
                    if not protocol.is_file() and len(protocol.parts) == 1 and not protocol.suffix:
                        protocol = ROOT / "protocols" / f"{protocol.name}.json"
                    run = await supervisor.start(json.loads(protocol.read_text("utf-8")))
                await supervisor.task
                print(
                    json.dumps(
                        {"id": run["id"], "status": run["status"], "summary": run["summary"]},
                        indent=2,
                    )
                )
            finally:
                await supervisor.close()
                supervisor.store.close()
                if recording_path:
                    recording_path.unlink(missing_ok=True)

        asyncio.run(headless())
    else:
        url = f"http://127.0.0.1:{args.port}"

        def ready(message):
            print(message, flush=True)
            if open_browser and not args.no_browser:
                Thread(target=webbrowser.open, args=(url,), daemon=True).start()

        web.run_app(
            create_app(data_dir=args.data_dir, livekit_executable=executable),
            host="127.0.0.1",
            port=args.port,
            print=ready,
        )


def launch():
    main(open_browser=True)


if __name__ == "__main__":
    main()
