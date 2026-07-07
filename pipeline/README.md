# SiennaScope reproducible data pipeline

A transparent, dependency-light Python implementation of the SiennaScope
reference study. It exists so the **results studio** (the web dashboard) and the
documentation can be regenerated end-to-end *without* a Julia toolchain, while
remaining numerically comparable to the authoritative
[`SiennaScope.jl`](../src) implementation built on the Sienna platform.

> The Julia package is the production modeling code (PowerSystems.jl /
> PowerSimulations.jl / PowerFlows.jl). This pipeline is a faithful, auditable
> mirror that reads the **same** `data/raw/*.csv` dataset and reproduces the same
> three studies with classical linear-programming formulations.

## What it computes

| Study | Method | Key outputs |
|-------|--------|-------------|
| **Production cost** | 365 daily economic-dispatch LPs over an 8,760-hour year (curtailable VRE, energy-limited hydro, storage arbitrage, priced unserved energy) | Hourly prices, dispatch by technology, emissions, curtailment, capacity factors |
| **Power flow** | Network-constrained DC-OPF on the PTDF model for representative snapshots | Locational marginal prices (energy + congestion), branch flows & loadings, binding constraints |
| **Capacity expansion** | Multi-period investment LP with representative-day operations, a declining CO₂ cap, and a reserve-margin constraint | Capacity build-out, generation mix, emissions glide path, investment, reserve margin |

## Run it

```bash
cd pipeline
python3 -m pip install -r requirements.txt
python3 run_pipeline.py
```

This writes JSON artifacts to both `../results/` (canonical) and
`../web/src/data/` (bundled by the dashboard). The run is fully deterministic
(`config.RANDOM_SEED`) and completes in a few seconds.

## Layout

```
pipeline/
├── run_pipeline.py            # orchestration entry point
└── siennascope_pipeline/
    ├── config.py              # scenario parameters, tech taxonomy, display metadata
    ├── system.py              # CSV ingest + DC network matrices (B-bus, PTDF)
    ├── timeseries.py          # deterministic 8,760-hour load/solar/wind/hydro synthesis
    ├── dispatch.py            # annual production-cost economic dispatch
    ├── network.py             # DC-OPF + PTDF power-flow analysis
    ├── expansion.py           # multi-period capacity-expansion LP
    └── exporter.py            # assemble compact JSON result artifacts
```

## Relationship to the Julia package

The pipeline intentionally uses LP relaxations (no commitment binaries) so it is
fast and reproducible anywhere Python runs. The Julia package solves the richer
formulations — mixed-integer unit commitment, sequential UC→ED simulations with
feedforwards, and AC power flow — via the Sienna stack. Both consume the same
input dataset, so their headline results line up.
