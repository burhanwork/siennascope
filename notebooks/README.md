# SiennaScope Notebooks

Interactive [Pluto.jl](https://plutojl.org/) notebooks that accompany the
[training curriculum](../training/curriculum.md).

| Notebook | Curriculum module | What it covers |
|----------|-------------------|----------------|
| [`production_cost_tutorial.jl`](production_cost_tutorial.jl) | **M3** | Build the Tri-Regional system, inspect components, solve a 24-hour economic dispatch, plot a dispatch stack, and run a short sequential UC→ED simulation. |

## Prerequisites

- **Julia 1.9–1.11** with the SiennaScope repository checked out.
- **Pluto.jl** installed in your global environment:
  ```bash
  julia -e 'using Pkg; Pkg.add("Pluto")'
  ```

The notebook bootstraps its own package environment in its first cell: it creates
a temporary environment, `develop`s SiennaScope **from this checkout**, and adds
`DataFrames` and `Plots`. You do **not** need to pre-instantiate anything — but
the first run resolves and precompiles the full Sienna stack, which can take
several minutes.

## Launch

From the repository root:

```bash
julia -e 'using Pluto; Pluto.run()'
```

Pluto opens in your browser. In the **"Open a notebook"** box, paste the path to
the notebook, e.g.:

```
notebooks/production_cost_tutorial.jl
```

(or the absolute path), and press **Open**. Cells run top to bottom; Pluto is
reactive, so editing a cell re-runs everything that depends on it.

## Alternative: use the repository project directly

If you would rather run against the repository's own project (which already lists
every Sienna dependency) instead of the notebook's temporary environment:

1. Instantiate the project once:
   ```bash
   julia --project=. -e 'using Pkg; Pkg.instantiate()'
   ```
2. Add the notebook's plotting dependency to that project (one time):
   ```bash
   julia --project=. -e 'using Pkg; Pkg.add("Plots")'
   ```
3. Launch Pluto from that project and replace the notebook's setup cell with:
   ```julia
   begin
       import Pkg
       Pkg.activate(joinpath(@__DIR__, ".."))   # the SiennaScope project
       Pkg.instantiate()
   end
   ```

## Troubleshooting

- **`using SiennaScope` fails** — confirm you launched Pluto from the repository
  (so `joinpath(@__DIR__, "..")` resolves to the repo root containing
  `Project.toml`), or use the project-based setup above.
- **First run hangs on precompilation** — this is expected for the Sienna stack;
  let it finish once and it will be cached.
- **Plot does not render** — make sure the setup cell completed and `Plots` was
  added; re-run the `using` cell.
