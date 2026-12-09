# Source upload and releases

Version `0.2.1`.

## Prepare source for upload

Create an archive from the explicit project-file allowlist:

```powershell
.\.venv\Scripts\python.exe scripts/build-release.py --source-only --output .cache/source-upload
```

Choose an empty output directory. This command does not invoke version control,
install dependencies, build the UI, or contact publication services. It packages
source, tests, workflows, lockfiles, docs, licenses, and the public corpus.
Credentials, reports, uploaded media, caches, repository metadata, dependencies,
and generated browser/release output are excluded. The command prints the ZIP's
SHA-256. Extract it and upload the project files, including `.github` and dotfiles.

## Build an application release

```powershell
uv sync --locked --extra voice
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe scripts/version.py --check
.\.venv\Scripts\python.exe scripts/check-workflows.py
.\.venv\Scripts\python.exe scripts/build-release.py --output .cache/release-check
.\.venv\Scripts\python.exe scripts/build-release.py --verify-directory .cache/release-check
```

The output directory must be empty. The build produces a Windows application ZIP,
Bench and tools wheels/source distributions, hash-locked runtime requirements,
Python/browser CycloneDX SBOMs, and `SHA256SUMS`. `release-manifest.json` records
bundled file hashes. The Bench wheel and source distribution include the built UI.

The application uses the pinned published SDK. No sibling checkout or Rust
compiler is required. A release ZIP contains its built UI and starts with:

```powershell
.\scripts\start-benchmark.ps1 -UseBuiltUI -SetupLiveKit
```

The first startup needs network access. Export important evidence before upgrades.
For rollback, extract a known-good release into a separate directory with its own
runtime and data; do not overwrite reports created by a newer version.

## Versioning

`VERSION` is authoritative for the app and tools package. To prepare a release,
replace `MAJOR.MINOR.PATCH` with the new version. The command updates the
manifests, lockfile metadata, and documented version together.

```powershell
python scripts/version.py --set MAJOR.MINOR.PATCH
uv lock --check
python scripts/version.py --check
```

Release tags must match `v` plus `VERSION`. The SDK is versioned separately. Change
its dependency constraints in both project manifests and regenerate `uv.lock`
when adopting another SDK version. Release checks reject local SDK source paths.

## Hosted checks and publication

Workflow definitions in `.github/workflows` are authoritative:

| Workflow | Responsibility |
| --- | --- |
| `ci.yml` | Formatting, versions, backend matrix, Windows browser/RTC, dependency audits, and packaging checks |
| `security.yml` | CodeQL analysis for Python, JavaScript/TypeScript, and Actions |
| `release.yml` | Verify a matching tag, rerun checks, and publish verified artifacts with provenance |
| `publish-pypi.yml` | Manually publish the wheel and source distribution for Bench and its tools dependency from an existing GitHub release |

Actions are pinned to commits. Pull requests receive no provider/publication
credentials. Cloud inference is not part of automated correctness tests.
Dependabot proposes dependency updates; review them through CI.

Before enabling publication:

1. Configure the default branch to match the workflow branch filters.
2. Enable dependency alerts, secret scanning/push protection where available, and
   advanced CodeQL setup. Do not enable a competing default CodeQL setup.
3. Protect the default branch with review, resolved conversations, required
   `CI passed` results, and blocked force pushes. Configure code-scanning rules
   for high/critical alerts; a successful analysis job alone does not enforce them.
4. Create the `release` environment with required review and protected `v*` tags.
   Restrict tag creation/update/deletion to maintainers.
5. Review completed checks, license/SBOM inventories, SDK compatibility, and
   deployment-specific acceptance results before creating a release tag.

Repository settings, runner availability, plan entitlements, and release approval
must be configured on the hosting service. They are not established by local
validation. Publication uses the workflow's scoped token and OIDC; no long-lived
publication secret is required for the configured GitHub Release destination.

## Publish to PyPI

1. In GitHub, create the `pypi` and `pypi-bench` environments. On PyPI, configure a [Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
   for each package using the GitHub owner, repository name, and `publish-pypi.yml`
   workflow. Use the `pypi` environment for `reed-qr-tools` and `pypi-bench` for
   `reed-qr-bench`. PyPI requires distinct publisher configurations when both
   packages are pending their first upload.
2. Push the commit and matching `v<VERSION>` tag. Wait for **Release** to publish
   the verified GitHub release, including its macOS LiveKit downloads.
3. In GitHub Actions, manually run **Publish Bench to PyPI** with that tag. It
   verifies the GitHub release and uploads the tools dependency before Bench. A
   retry skips files already on PyPI with the same checksum. A different file at
   the same version requires a new release version.
4. Verify the public install with `uv tool install reed-qr-bench` and launch it
   with `reed-qr-bench --setup-livekit`.
