---
title: "Publishing a release"
description: "How ESHANA is released: merge to main and one pipeline publishes to PyPI, creates the attested GitHub release and deploys the docs, in that order."
---

# Publishing a release

ESHANA is published as open-source libraries ([ADR-011](../adr/011-open-source-distribution.md)). The Python
distribution is [`eshana` on PyPI](https://pypi.org/project/eshana/). Rust crates follow on crates.io (`BIND-07`).

**In short:** raise the version, pass the gates, merge to `main`. The `release` workflow does the rest, in order, and
each step shows on GitHub: the PyPI upload as a deployment of the `pypi` environment (repository page → Deployments),
the attested release under Releases, and the site as a `github-pages` deployment.

```mermaid
flowchart LR
  M["merge to main"] --> P["plan: version, on PyPI?, release?"]
  P -->|"not on PyPI"| W["wheels: Linux, macOS, Windows, sdist"]
  W --> Y["pypi environment: publish, install check"]
  P -->|"already on PyPI"| Y
  Y -->|"no GitHub release"| R["release: attest PyPI files, SBOM, v-tag"]
  Y --> D["docs: deploy the site"]
  R --> D
```

| Step | Runs when | Shows on GitHub |
|---|---|---|
| plan | every push to `main` | the run summary: version, on PyPI, release exists |
| wheels | PyPI does not have the version | Actions artifacts |
| PyPI | always after plan; publishes only when needed, then checks `pip install` works | Deployments → `pypi`, linking to the version on PyPI |
| GitHub release | the release `v<version>` does not exist yet | Releases: changelog section, wheels, sdist, SBOM, `SHA256SUMS`, attestations |
| docs | PyPI has the version | Deployments → `github-pages` |

A version published from a maintainer's machine (sections 2–3) is picked up the same way: on the next merge the
pipeline sees it on PyPI, records the deployment, creates the release and deploys the site. The steps below are the
manual route and the checks to run before merging.

## 1. Gates (all must pass)

```bash
make verify            # fmt, clippy -D warnings, Rust tests, Python tests, tracker freshness
make accuracy-suite    # birth-chart accuracy, ~970 checks (add ESHANA_SPK for the spk provider)
make acceptance-wheel  # Gherkin capability suite against the built wheel in a fresh venv: must say PROMOTE
make deny audit        # licences and RustSec advisories
make scan              # dist scan of the wheel and sdist: secrets, licences, malware heuristics
make docs-check        # docs front matter, links, ADR index
```

The scan blocks on any malware-scanner heuristic nobody has reviewed. Reviewed ones are listed in `.scan-dist.toml`,
each with its reason and scoped to the files it covers, so the same pattern anywhere else still blocks. Three are
accepted: reading an HTTP request body in the two local servers (`eshana/intake.py`, `eshana/app.py`), and the
`eshana studio` home page calling its own server (`eshana/assets/app-home.js`). Adding one is the maintainers'
decision, recorded with its date. The vulnerability step cannot install Linux wheels on macOS, so scan a folder
holding the macOS wheel and the sdist, and compare the Linux wheels' contents with them.

A failing security check is a bug to fix, not a warning to dismiss.

## 2. Build

```bash
make dist              # sdist + abi3 wheel for this machine, into dist/
make dist-linux        # manylinux wheels for x86_64 and aarch64 (cross-built with zig)
```

The wheels are `abi3`: one wheel per platform serves CPython 3.9 and later. Any other platform installs from the
sdist, which needs a Rust toolchain (`rustup`).

## 3. Publish

The token is read from the environment. Keep it in a git-ignored `.env` at the repository root:

```bash
# .env  (git-ignored; never commit it)
UV_PUBLISH_TOKEN=pypi-...
UV_PUBLISH_TOKEN_TESTPYPI=pypi-...
```

```bash
make publish-test      # TestPyPI first
make publish           # PyPI
```

Both targets load only the `UV_PUBLISH_TOKEN*` lines from `.env` and pass them to `uv publish`. The token is never
printed. A version can be uploaded only once: bump `version` in `crates/eshana-python/pyproject.toml` and the
workspace `Cargo.toml` for every release, and move the `CHANGELOG.md` entry from *Unreleased*.

## 4. Check what shipped

```bash
uv run --no-project --with eshana==<version> -- python -c "import eshana; print(eshana.__version__)"
uv run --no-project --with eshana==<version> -- eshana report --date 2000-01-01 --time 12:00 --tz UTC -o /tmp/x.html
```

Then record the release in `planning/backlog.json` (`BIND-06` → `released`) and regenerate `TRACKING.md`.

### Attestations, SBOM and the GitHub release

The pipeline's release step (`.github/workflows/attest.yml`, also runnable by hand:
`gh workflow run attest.yml -f version=<version>`) downloads exactly the files PyPI serves, checks them against PyPI's
SHA-256, writes a CycloneDX SBOM ([scripts/sbom.py](../../scripts/sbom.py): every Rust crate compiled into the wheel,
with licences) and `SHA256SUMS`, signs build-provenance and SBOM attestations with GitHub's Sigstore-backed service,
and creates the GitHub release `v<version>` with the changelog section and all of those files attached. Anyone can
then check a download:

```bash
gh attestation verify eshana-<version>-<tags>.whl --repo Neo-Pragnya/ESHANA
```

When the wheels were built on a maintainer's machine, the provenance says which workflow and commit observed those
digests, not that GitHub built them; when the pipeline builds them, it is full build provenance.
`make sbom` writes the same SBOM for a local `dist/` (into `target/sbom/`, so `make publish` does not upload it).

## 5. The website

The docs site (GitHub Pages) is deployed by the pipeline's docs step (`.github/workflows/docs-site.yml`) after PyPI has
the version, so the site never shows a version that cannot be installed. It fails on demo drift
(`build_demo.py --check`), docs checks and `astro check`, so run `make demo docs-check` before merging. To redeploy
without a code change: Actions → docs-site → *Run workflow*.

## 6. Publishing from CI

For the pipeline to upload a new version itself, PyPI must accept GitHub's upload, once:

- **Trusted publishing (recommended, no secret):** PyPI → project `eshana` → Publishing → add a GitHub publisher:
  repository `Neo-Pragnya/ESHANA`, workflow `release.yml`, environment `pypi`.
- **Or a token:** add a project-scoped PyPI token as the secret `PYPI_API_TOKEN` of the `pypi` environment
  (repository Settings → Environments → pypi). The pipeline uses it when it is present.

Without either, a version not yet on PyPI stops at the PyPI step with that instruction, and the manual route
(`make publish`) still works; the next merge then records it, releases it and deploys the site.
