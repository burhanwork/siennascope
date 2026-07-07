# Changelog

All notable changes to SiennaScope are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-06-15

### Added

- **System builder** (`src/systems`) — constructs the Tri-Regional Interconnection
  `PowerSystems.System` (12 buses, 17 branches, 27 generators, 3 storage fleets,
  3 zones) from the canonical CSV dataset, including hourly demand and
  variable-resource time series.
- **Production-cost operations** (`src/operations`) — sequential
  unit-commitment → economic-dispatch simulation with `PowerSimulations.jl`,
  coupled by a `SemiContinuousFeedforward`.
- **Capacity expansion** (`src/expansion`) — multi-period `JuMP` investment model
  with a planning-reserve-margin constraint and a declining CO₂ cap
  (the "Net-Zero by 2045" scenario).
- **Power flow** (`src/powerflow`) — AC/DC power-flow solutions and PTDF-based
  branch-loading and congestion analysis with `PowerFlows.jl`.
- **Analytics & export** (`src/analytics`) — result extraction and JSON export
  matching the results-studio schema.
- **Reproducible Python pipeline** (`pipeline/`) — a NumPy/SciPy re-implementation
  of all three studies that regenerates the result artifacts without a Julia
  toolchain.
- **Results studio** (`web/`) — an interactive Vite + React + TypeScript dashboard
  (dispatch, prices, generation mix, capacity build-out, emissions glide path, and
  an animated transmission network / LMP map).
- **Documentation** (`docs/`) — a Documenter.jl site organized by the Diátaxis
  framework, plus a structured technical training curriculum.
- **Continuous integration** — GitHub Actions for Julia tests (across versions and
  operating systems), the Python pipeline, the web build, documentation, and
  format checks.

[Unreleased]: https://github.com/burhanwork/siennascope/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/burhanwork/siennascope/releases/tag/v1.0.0
