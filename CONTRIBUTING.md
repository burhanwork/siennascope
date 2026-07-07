# Contributing to SiennaScope

Thanks for your interest in improving SiennaScope. This project takes one
transmission system end-to-end through three coupled studies — production-cost
operations (UC -> ED), multi-period capacity expansion, and network power flow —
on top of the [Sienna](https://www.nrel.gov/analysis/sienna.html) stack
(PowerSystems.jl, PowerSimulations.jl, PowerFlows.jl, PowerAnalytics.jl,
PowerNetworkMatrices.jl).

The repository is a monorepo with three coupled components:

| Path        | Component                              | Toolchain          |
| ----------- | -------------------------------------- | ------------------ |
| `src/`, `test/` | Julia package (`SiennaScope`)      | Julia 1.9 / 1.10 / 1.11 |
| `pipeline/` | Reproducible analytics pipeline        | Python 3.10+       |
| `web/`      | Results studio (dashboard)             | Node 18+           |

This guide covers setting up all three, the coding standards we enforce, the
branch/PR workflow, and how to regenerate the committed `results/` artifacts and
dashboard data.

---

## Code of Conduct

This project and everyone participating in it is governed by the
[Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating you
are expected to uphold it. Report unacceptable behavior to
[conduct@siennascope.dev](mailto:conduct@siennascope.dev).

---

## Getting the source

```bash
git clone https://github.com/burhanwork/siennascope
cd SiennaScope.jl
```

---

## 1. Julia package

The Julia package is the core of SiennaScope. It builds the Tri-Regional
Interconnection system and runs the three studies.

### Setup

Install [Julia](https://julialang.org/downloads/) 1.10 (the LTS we develop
against; CI also covers 1.9 and 1.11). From the repository root:

```bash
julia --project -e 'using Pkg; Pkg.instantiate()'
```

This resolves and installs the dependencies pinned in `Project.toml`. The root
`Manifest.toml` is intentionally not committed, so `Pkg.instantiate()` will
generate it for your platform and Julia version.

### Running the package

```julia
using SiennaScope

sys = build_tri_regional_system()
run_production_cost(sys)
run_capacity_expansion(sys)
run_power_flow(sys)

# Or run the full triptych and emit analytics to results/
run_study(sys)
```

### Running the tests

Always run the full test suite before opening a pull request:

```bash
julia --project -e 'using Pkg; Pkg.test()'
```

The suite is organized as `test/runtests.jl` including `test_system.jl`,
`test_operations.jl`, `test_expansion.jl`, and `test_powerflow.jl`. New
behavior must be covered by a test in the matching file.

---

## 2. Python pipeline

`pipeline/` is a reproducible pipeline (`run_pipeline.py` plus the
`siennascope_pipeline/` package) that post-processes study outputs into the
analytics JSON consumed by the dashboard. It depends on numpy, scipy, and
pandas.

### Setup

```bash
cd pipeline
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Running the pipeline

```bash
cd pipeline
python3 run_pipeline.py
```

This writes the analytics artifacts into `results/*.json`.

---

## 3. Web results studio

`web/` is a Vite + React 18 + TypeScript application styled with Tailwind and
charting with Recharts and framer-motion. It reads the committed JSON in
`web/src/data/`.

### Setup and build

```bash
cd web
npm install
npm run build      # production build into web/dist
```

### Local development

```bash
cd web
npm run dev        # Vite dev server with hot reload
```

---

## Regenerating results and dashboard data

The committed `results/*.json` and `web/src/data/*.json` files are generated
artifacts. Regenerate them whenever you change the system, a study, or the
pipeline:

1. Re-run the studies from Julia to refresh raw study outputs:

   ```bash
   julia --project -e 'using SiennaScope; run_study(build_tri_regional_system())'
   ```

2. Re-run the Python pipeline to rebuild the analytics JSON in `results/`:

   ```bash
   cd pipeline && python3 run_pipeline.py
   ```

3. Sync the dashboard data and rebuild the web app:

   ```bash
   cd web && npm run build
   ```

Commit the regenerated `results/*.json` and `web/src/data/*.json` alongside the
code change that motivated them, so the dashboard always matches the model.

---

## Coding standards

### Julia

We follow the SciML / Sienna style and enforce it with
[JuliaFormatter](https://github.com/domluna/JuliaFormatter.jl) using the `sciml`
style. Format your changes before committing:

```julia
using JuliaFormatter
format(".")        # uses the sciml style configured in .JuliaFormatter.toml
```

CI rejects unformatted code. Additional expectations:

- Public functions exported from `SiennaScope` carry docstrings.
- Prefer explicit, descriptive names over abbreviations.
- Do not introduce new public APIs without tests and docs.

### Python

- Target Python 3.10+.
- Keep modules within `siennascope_pipeline/` focused and importable.
- Follow PEP 8; type-annotate public functions.

### TypeScript / React

- Strict TypeScript; no `any` in committed code.
- Components are function components with hooks.
- Run `npm run build` (which type-checks) before committing.

---

## Branch and pull-request workflow

1. Fork the repository (external contributors) or create a topic branch
   (maintainers). Never commit directly to `main`.
2. Name branches descriptively: `feature/...`, `fix/...`, `docs/...`,
   `refactor/...`, or `chore/...`.
3. Make focused commits (see commit conventions below).
4. Ensure all three components build and the Julia test suite passes.
5. Push your branch and open a pull request against `main`, filling out the
   [pull request template](.github/PULL_REQUEST_TEMPLATE.md).
6. Address review feedback. A maintainer will merge once CI is green and the PR
   is approved.

---

## Commit conventions

We use [Conventional Commits](https://www.conventionalcommits.org/). The commit
subject is `type(scope): summary`, for example:

```
feat(expansion): add net-zero-by-2045 retirement constraints
fix(powerflow): correct PTDF sign on reversed branches
docs(contributing): document dashboard data regeneration
test(operations): cover infeasible UC handling
chore(ci): bump julia matrix to 1.11
```

Common types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`,
`ci`. Suggested scopes mirror the source layout: `system`, `operations`,
`expansion`, `powerflow`, `analytics`, `pipeline`, `web`, `docs`, `ci`.

- Keep the subject in the imperative mood and under ~72 characters.
- Explain the "why" in the body when it is not obvious.
- Reference issues with `Closes #123` in the body or PR description.

---

## Reporting bugs and requesting features

Use the GitHub issue templates:

- [Bug report](.github/ISSUE_TEMPLATE/bug_report.md)
- [Feature request](.github/ISSUE_TEMPLATE/feature_request.md)

For security-sensitive reports, follow [SECURITY.md](SECURITY.md) instead of
opening a public issue.

---

## License

By contributing, you agree that your contributions will be licensed under the
[BSD-3-Clause License](LICENSE) that covers this project.
