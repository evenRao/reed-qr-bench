# REED QR Bench

Version `0.2.2`.

A local QR demo and benchmark with three workspaces: **Test bench**,
**Experiments**, and **Reports**. It evaluates the installed REED QR SDK, its
provider-neutral tools package, and an independent OpenCV baseline over images
and LiveKit video. Optional OpenAI/Gemini image workflows and LiveKit voice use
explicitly enabled cloud requests.

## Start

Install the published app with [uv](https://docs.astral.sh/uv/getting-started/installation/),
then start Bench with local video support:

```sh
uv tool install reed-qr-bench
reed-qr-bench --setup-livekit
```

The package includes the browser UI, example protocols, and the ZXing corpus.
Bench opens [localhost:8765](http://127.0.0.1:8765). The optional LiveKit setup
downloads and verifies a local server for Windows x86-64, macOS (Intel or Apple
Silicon), or Linux x86-64 on the first run and reuses it on later runs. Bench
starts that server when a video workflow needs it. Run `reed-qr-bench` by itself
for image experiments. To refresh an installed release, run
`uv tool upgrade reed-qr-bench`. Install `"reed-qr-bench[voice]"` for the optional
cloud voice workflow.

On the first interactive `--setup-livekit` launch, Bench offers to configure
LiveKit Cloud voice before opening the browser. It saves the credentials in
the local `.env` file and remembers if you skip. Run
`reed-qr-bench --configure-livekit` to set up voice later or change the keys.

Bench stores installed-app reports in its per-user data directory. To use an
explicit report directory or skip opening the browser, pass `--data-dir PATH`
or `--no-browser`. If another service already uses port 7880, set
`REED_BENCH_LIVEKIT_PORT` to a free starting port. LiveKit also uses the next two
port numbers for RTC traffic.

### Start from a Windows checkout

Use uv and Node.js 22.12 or later to build the UI. The launcher installs the
locked runtime and does not require a separate SDK checkout or Rust toolchain.

```powershell
.\scripts\start-benchmark.ps1 -SetupLiveKit
```

Open [localhost:8765](http://127.0.0.1:8765). Omit `-SetupLiveKit` after the local
server is installed. If the port is occupied, choose `-Port 8766`. The launcher
checks the port before installing dependencies. Stop the app with Ctrl+C.

An extracted application release includes the built UI and does not need Node.js:

```powershell
.\scripts\start-benchmark.ps1 -UseBuiltUI -SetupLiveKit
```

The launcher restores the **pinned published SDK**. For a manually installed test
build, launch the existing environment directly with
`.\.venv\Scripts\python.exe -m reed_bench --port 8766` instead. Reports record the
installed SDK version and fingerprint; a version string alone cannot identify a build.

## Workspaces

| Workspace | Purpose |
| --- | --- |
| Test bench | Run a LiveKit fixture, camera, image/batch, recording, or encoding operation. View FPS, latency, CPU, memory, queue counters, and results. |
| Experiments | Freeze a protocol, select implementations and labelled inputs, set optional targets, and run repeatable attempts. |
| Reports | Inspect correctness and failures, compare compatible runs, and export JSON, CSV, HTML, or a checksummed evidence ZIP. |

No-code frames still produce measurements. Unlabelled uploads and arbitrary
camera scenes are unscored. **Completed** means execution finished, not that all
payloads were correct. Blank acceptance targets produce an **unrated** verdict.
Export evidence before using **Delete run**, which permanently removes its data.

The direct SDK and plugin share a decoder; their comparison measures integration
overhead. OpenCV is an independent decoder baseline. **Scanning disabled** is a
transport control. LiveKit transports video and is not a competing QR decoder.

## Configuration

Set the environment variables for the integrations you need before starting Bench,
or supply provider keys through **Integrations** for the host session. The source
checkout reads a local `.env` using `.env.example` as a template. An installed
app reads `.env` from `%LOCALAPPDATA%\reed-qr-bench` on Windows,
`~/Library/Application Support/reed-qr-bench` on macOS, or
`${XDG_DATA_HOME:-~/.local/share}/reed-qr-bench` on Linux. Camera, microphone and
paid API requests require an explicit action.

- OpenAI/Gemini: supply a key and exact model ID, select an image workflow, and
  enable **Allow paid cloud requests with these inputs**. Each attempt starts a
  fresh conversation. Consumer chat applications are outside the benchmark scope.
- Voice: supply LiveKit Cloud credentials and explicitly enable voice during a
  camera test. QR processing and agent/tool timing are measured separately.
- Reasoning effort is not currently a configurable request setting. Provider
  defaults apply; reported reasoning-token usage is retained in evidence.

Do not upload `.env`, local reports, recordings, caches, or environment directories.

## Headless runs and replay

```sh
reed-qr-bench --data-dir ./headless-runs --run smoke
reed-qr-bench --data-dir ./replayed-runs --replay evidence.zip
```

A data directory has one owning process. Choose a separate directory when the
browser host is running. Cloud replay also requires `--allow-cloud`. Replay
verifies input checksums and repeats software configuration; it cannot recreate
camera scenes, provider availability, hardware state, or network conditions.

## Development and documentation

```powershell
uv sync --locked --extra voice
npm --prefix web ci
npm --prefix web run build
```

| Document | Contents |
| --- | --- |
| [Architecture](docs/architecture.md) | Components, ownership, and data flow |
| [Methodology](docs/methodology.md) | Measurement scopes, scoring, statistics, and limitations |
| [Testing](docs/verification.md) | Backend, browser, RTC, and artifact checks |
| [Provider extensions](docs/provider-extensions.md) | Installed adapter contract |
| [Releases](docs/releases.md) | Source upload, packaging, CI, and versioning |

The installable capability is documented in
[REED QR tools](packages/reed-qr-tools/README.md).

## License

Project code uses the [MIT License](LICENSE). Third-party components retain their
own licenses; see [third-party notices](THIRD_PARTY_NOTICES.md).
