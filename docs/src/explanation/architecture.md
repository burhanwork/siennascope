```@meta
CurrentModule = SiennaScope
```

# Explanation: Architecture

SiennaScope is built around one idea: **a single canonical dataset, studied by two
independent engines, rendered by one studio.** This page explains that
dual-implementation design and why it exists.

## The dual-implementation design

```@raw html
<div class="admonition is-info">
<p class="admonition-title">In one sentence</p>
<p>An authoritative Julia/Sienna package defines the physics; a dependency-light
Python pipeline mirrors it for reproducibility; both read the same CSVs and emit
the same JSON.</p>
</div>
```

There are two engines:

1. **`SiennaScope.jl` — the authoritative engine.**
   This is the source of truth for the model. It builds the system with
   PowerSystems.jl and runs the three studies with the full Sienna stack:
   PowerSimulations.jl for the UC→ED production-cost simulation, a JuMP investment
   model for capacity expansion, and PowerFlows.jl + PowerNetworkMatrices.jl for
   power flow. It uses real binary unit commitment, real AC power flow, and the
   canonical Sienna device formulations.

2. **`siennascope_pipeline` (Python) — the reproducible mirror.**
   A self-contained pipeline (`numpy`/`scipy`/`pandas` only) that reads the *same*
   `data/raw/*.csv`, runs an LP dispatch, DC-OPF snapshots and the same
   multi-period expansion, and writes the *same* JSON schema. It runs anywhere,
   in seconds, with no Julia toolchain.

### Why two engines?

| Goal | How the dual design serves it |
|------|-------------------------------|
| **Authoritativeness** | The Julia engine is the reference. When fidelity matters — commitment binaries, AC voltages, Sienna formulations — it is the answer. |
| **Reproducibility** | The Python engine regenerates every published number on a laptop or in CI without installing the Sienna stack, so results are never a black box. |
| **Portability** | Reviewers, students and CI can reproduce the study with `pip install -r requirements.txt && python3 run_pipeline.py`. |
| **Cross-validation** | Running both against one dataset is a built-in differential test: the engines should agree on aggregates (fuel mix, emissions, prices, build-out) to within their modeling-fidelity gap. |
| **Separation of concerns** | The canonical CSVs are the contract. Neither engine owns the data; both consume it. |

This is the same philosophy behind the Sienna ecosystem itself: a clean data
model (PowerSystems.jl) decoupled from the solvers that consume it.

## The shared contract: data in, JSON out

Both engines are pure functions of the same two interfaces.

**Input — `data/raw/*.csv`:**

| File | Defines |
|------|---------|
| `buses.csv` | 12 buses, 3 zones, load shares, layout coordinates. |
| `branches.csv` | 17 branches (14 lines + 3 interties), impedances, ratings. |
| `generators.csv` | 27 generators: tech, capacity, costs, emissions, capacity credit. |
| `storage.csv` | 3 battery fleets: power, energy, efficiency. |
| `candidates.csv` | Expansion build options: capex, FOM, lifetime, capacity credit. |

**Output — `results/*.json`:** `system`, `operations`, `powerflow`, `expansion`
and `meta`, with a shared `tech_meta`/`zone_meta` vocabulary (labels, colors,
groupings) in `meta.json` that the studio uses for consistent presentation.

On the Julia side this export is [`export_all`](@ref); on the Python side it is
`siennascope_pipeline/exporter.py`. They are written to the same schema *on
purpose*.

## Data-flow diagram

```mermaid
flowchart TD
    subgraph DATA["Canonical dataset · data/raw/*.csv"]
        CSV["buses · branches · generators<br/>storage · candidates"]
    end

    subgraph JULIA["SiennaScope.jl · authoritative engine"]
        BS["build_tri_regional_system<br/>(PowerSystems.jl)"]
        OPS["run_production_cost<br/>(PowerSimulations.jl · UC→ED)"]
        EXP["run_capacity_expansion<br/>(JuMP investment LP)"]
        PF["run_power_flow<br/>(PowerFlows.jl · PTDF)"]
        EX1["export_all → *.julia.json"]
        BS --> OPS --> EX1
        BS --> EXP --> EX1
        BS --> PF --> EX1
    end

    subgraph PY["siennascope_pipeline · reproducible mirror"]
        LS["load_system"]
        TS["build_profiles"]
        DSP["run_annual_dispatch"]
        SNP["solve_snapshot (DC-OPF)"]
        PEX["run_expansion"]
        EX2["exporter → *.json"]
        LS --> DSP --> EX2
        LS --> SNP --> EX2
        LS --> PEX --> EX2
        TS --> DSP
        TS --> SNP
    end

    CSV --> BS
    CSV --> LS

    EX1 --> RESULTS["results/*.json"]
    EX2 --> RESULTS
    EX2 --> WEBDATA["web/src/data/*.json"]
    RESULTS --> STUDIO["web/ · React results studio"]
    WEBDATA --> STUDIO
```

## Module layout (Julia)

The package is organized into focused includes, each owning one study:

| File | Responsibility |
|------|----------------|
| `systems/build_system.jl` | Build a `System` from the canonical CSVs. |
| `operations/production_cost.jl` | UC→ED sequential simulation (PowerSimulations.jl). |
| `expansion/capacity_expansion.jl` | Multi-period investment model in JuMP. |
| `powerflow/power_flow.jl` | AC/DC power flow and PTDF analysis (PowerFlows.jl). |
| `analytics/results.jl` | Result extraction and JSON export. |
| `SiennaScope.jl` | Module entry, exports, [`run_study`](@ref), default solvers. |

The Python pipeline mirrors this structure file-for-file (`system.py`,
`dispatch.py`, `network.py`, `expansion.py`, `exporter.py`, `timeseries.py`,
`config.py`), so a reader can move between the two engines by analogy.

## Design principles

- **The dataset is the contract.** Change the CSVs and both engines follow; no
  code edits required for new buses, lines, generators or candidates.
- **Determinism over realism-by-noise.** Demand and renewable profiles are
  deterministic functions of the hour and zone, so the two engines are
  comparable and results are reproducible bit-for-bit within an engine.
- **Studies are independent functions of one `System`.** [`run_study`](@ref) is
  just orchestration; each study can be run, tested and reasoned about alone.
- **Analytics are decoupled from the studio.** The web app only ever sees JSON,
  so the front end and the models evolve independently.

See [Formulations](formulations.md) for the mathematics each engine implements.
