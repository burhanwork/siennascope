import { meta } from "../lib/data";

export function Footer() {
  return (
    <footer className="border-t border-white/5 bg-ink-950/60">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2">
            <div className="flex items-center gap-2.5">
              <img src="/favicon.svg" alt="" className="h-7 w-7" />
              <span className="text-[15px] font-bold tracking-tight text-white">
                Sienna<span className="text-brand-glow">Scope</span>
              </span>
            </div>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">
              An open-source platform for power-systems modeling and analytics on the Sienna
              stack: production-cost operations, capacity expansion, and power flow —
              reproducible from a single dataset.
            </p>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Studies</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li><a href="#operations" className="link-muted">Production cost</a></li>
              <li><a href="#powerflow" className="link-muted">Power flow</a></li>
              <li><a href="#expansion" className="link-muted">Capacity expansion</a></li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Built on</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li><span className="text-slate-400">PowerSystems.jl</span></li>
              <li><span className="text-slate-400">PowerSimulations.jl</span></li>
              <li><span className="text-slate-400">PowerFlows.jl</span></li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-3 border-t border-white/5 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            Released under the BSD-3-Clause license. Sienna, PowerSystems.jl and
            PowerSimulations.jl are open-source projects of their respective authors;
            SiennaScope is an independent project and is not endorsed by them.
          </p>
          <p className="font-mono">
            data generated {meta.generated_at} · v{meta.pipeline_version}
          </p>
        </div>
      </div>
    </footer>
  );
}
