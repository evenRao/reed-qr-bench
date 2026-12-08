# Testing

Run checks against the exact SDK and application build being released. Historical
results do not validate a newer build. Preserve reports with their package
fingerprints and protocol settings.

## Local checks

Install the locked development environment and browser dependencies:

```powershell
uv sync --locked --extra voice
npm --prefix web ci
```

This synchronizes the published SDK from the lockfile. To retain a manually
installed SDK, use the existing environment instead of synchronizing it.

```powershell
.\.venv\Scripts\python.exe scripts/version.py --check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check reed_bench packages/reed-qr-tools tests scripts
.\.venv\Scripts\ruff.exe format --check reed_bench packages/reed-qr-tools tests scripts
npm --prefix web run format:check
npm --prefix web run build
.\.venv\Scripts\python.exe scripts/check-workflows.py
```

Backend tests cover scoring, protocol bounds, installed tools, scheduling,
cancellation, deadlines, provider wire protocols, authenticated voice-tool
registration, report persistence, path containment, export integrity, and replay.
Provider and voice tests use controlled responses, not paid cloud inference.

## Local RTC

Install the pinned local service and ensure its ports are available. The test
owns its server and must not reuse an unrelated service.

```powershell
.\scripts\setup-livekit-demo.ps1
$env:REED_BENCH_RTC_TEST = '1'
try {
    .\.venv\Scripts\python.exe -m pytest tests/bench/test_livekit.py -q
} finally {
    Remove-Item Env:REED_BENCH_RTC_TEST
}
```

This covers positive/no-code video, the disabled-scanning control, track
replacement, multiple streams and rooms, reconnect, pause/resume, and recording
playback. It checks actual received/processed frames, source generations,
correctness, and recovery.

## Browser

After building the UI, run:

```powershell
.\.venv\Scripts\python.exe scripts/browser-check.py
```

The check starts an owned host on an available port, uses installed Microsoft
Edge with synthetic camera input, and reclaims its processes. It checks images,
encoding, experiments, report details/exports, live metrics, keyboard interactions,
unsupported-payload display, and mobile layout. Screenshots go to
`.cache/browser-qa`; the host log goes to `reports/browser-host.log`.

Use `--skip-rtc` only when intentionally omitting RTC/camera coverage. Set
`REED_QR_BROWSER` to override the browser executable. A skipped check is not a pass.

## Artifacts and release acceptance

Run the [release checks](releases.md) to build and verify the application ZIP,
tools wheel/source distribution, requirements, SBOMs, and checksums. CI installs
the tools wheel and SDK in a clean environment and runs the packaging smoke check
and an extracted application's headless protocol.

Before performance claims, rerun `protocols/public-corpus.json` against the exact
installed SDK, then use a larger independently labelled corpus appropriate to
the deployment. Synthetic tests and one successful image cannot establish field
accuracy. Unsupported complete payloads stay failures; partial byte segments are
not reconstructed into guessed answers.

Known measurement and lifecycle limits are maintained in
[methodology](methodology.md). Paid providers, cloud voice, physical cameras,
long-session behavior, and target-machine performance require separate acceptance
runs. Local checks do not establish hosted CI status, CodeQL alert closure, or
successful publication.
