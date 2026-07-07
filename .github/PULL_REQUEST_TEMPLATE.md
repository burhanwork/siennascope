<!-- Thanks for contributing to SiennaScope! Please fill out the sections below. -->

## Summary

<!-- What does this PR do, and why? Link any related issues (e.g. "Closes #123"). -->

## Type of change

- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that changes existing behavior)
- [ ] Documentation / training material
- [ ] Tooling / CI / refactor

## Affected components

- [ ] `src/` — SiennaScope.jl modeling package
- [ ] `pipeline/` — Python data pipeline
- [ ] `web/` — results studio
- [ ] `docs/` — documentation
- [ ] `data/` — canonical dataset

## Testing

<!-- Describe how you verified the change. -->

- [ ] `julia --project -e 'using Pkg; Pkg.test()'` passes
- [ ] `cd pipeline && python3 run_pipeline.py` runs and results validate
- [ ] `cd web && npm run build` passes
- [ ] Code is formatted (`JuliaFormatter`, `sciml` style)

## Checklist

- [ ] I have updated documentation where relevant
- [ ] I have added or updated tests where relevant
- [ ] I have updated `CHANGELOG.md` under `[Unreleased]`
