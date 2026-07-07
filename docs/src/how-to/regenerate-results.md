```@meta
CurrentModule = SiennaScope
```

# How-To: Regenerate Results

The web studio reads JSON analytics from `web/src/data/`. This guide shows how to
refresh those analytics — either with the **Julia/Sienna** engine or with the
**Python** pipeline. Both read the same `data/raw/*.csv` and write the same JSON
schema.

## Option A — the Julia engine

Run the full study from the repository root:

```julia
using SiennaScope
run_study()
```

This calls [`export_all`](@ref), writing five files to `results/` (default
`RESULTS_DIR`):

```
results/system.julia.json
results/operations.julia.json
results/powerflow.julia.json
results/expansion.julia.json
results/meta.julia.json
```

To write somewhere else, pass `results_dir`:

```julia
run_study(; results_dir = "web/src/data")
```

!!! note "The `.julia.json` suffix"
    The Julia engine writes `*.julia.json` so its artifacts sit beside the Python
    pipeline's `*.json` of the same schema without overwriting them. The web
    studio is wired to the pipeline's `*.json` by default; point the studio's
    data loader at the `*.julia.json` files (or drop the suffix when copying) to
    drive it from the Sienna engine instead.

### Regenerate one study at a time

```julia
sys = build_tri_regional_system()

ops = run_production_cost(sys; steps = 7)
exp = run_capacity_expansion(sys)
pf  = run_power_flow(sys)

SiennaScope.export_all(sys, SiennaScope.production_cost_metrics(ops), exp, pf)
```

[`export_all`](@ref) takes the system, the operations metrics
([`SiennaScope.production_cost_metrics`](@ref)), the
[`ExpansionResults`](../tutorials/capacity_expansion.md) and the
[`PowerFlowResults`](../tutorials/power_flow.md), and writes all five JSON files.

## Option B — the Python pipeline

The pipeline needs no Julia toolchain — only `numpy`, `scipy` and `pandas`:

```bash
cd pipeline
pip install -r requirements.txt
python3 run_pipeline.py
```

`run_pipeline.py` loads the canonical system, synthesizes the 8,760-hour
weather/demand year, runs the annual production-cost dispatch (365 daily LPs),
solves the network-constrained DC-OPF snapshots, and solves the multi-period
capacity-expansion plan. It writes the JSON artifacts to **both** `results/` and
`web/src/data/`, so the studio updates in place.

The console reports the headline numbers as it runs, e.g. the average price,
annual emissions, zonal price spreads and the Net-Zero NPV.

## Option C — refresh the web studio and rebuild

After regenerating the JSON (either engine), build the studio:

```bash
cd web
npm install
npm run build      # output in web/dist
```

For live development:

```bash
cd web
npm run dev        # Vite dev server with hot reload
```

## Which engine should I use?

| | Julia (`run_study`) | Python (`run_pipeline.py`) |
|---|---|---|
| **Fidelity** | Authoritative — full Sienna physics (UC binaries, AC power flow, Sienna formulations). | Reproducible mirror — LP dispatch, DC-OPF, same schema. |
| **Setup** | PowerSystems.jl + the Sienna stack + HiGHS. | Three pure-Python packages. |
| **Use when** | You want the reference Sienna results or are extending the models. | You want fast, portable regeneration on any machine/CI. |

Both produce the same analytics schema, so the studio renders either
interchangeably. See [Architecture](../explanation/architecture.md) for why both
engines exist.

## Verify the refresh

```bash
ls -la results/                       # five JSON files, fresh timestamps
```

```julia
using JSON3
JSON3.read(read("results/meta.julia.json", String)).generated_at   # new timestamp
```

If the studio still shows stale numbers, confirm the JSON landed in
`web/src/data/` (Option B does this automatically; for Option A copy or target
that directory) and that you re-ran `npm run build`.
