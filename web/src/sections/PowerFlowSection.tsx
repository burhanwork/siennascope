import { useState } from "react";
import { AlertTriangle, ArrowRightLeft } from "lucide-react";
import { Section } from "../components/Section";
import { Card, ChartFrame, Reveal } from "../components/ui";
import { NetworkMap } from "../charts/NetworkMap";
import { system, zoneColor } from "../lib/data";
import { powerflow } from "../lib/data";
import { fmt } from "../lib/format";

const SNAPSHOT_LABELS: Record<string, string> = {
  peak: "Evening peak",
  solar_max: "Midday solar",
};

export function PowerFlowSection() {
  const keys = Object.keys(powerflow.snapshots);
  const [snapKey, setSnapKey] = useState(keys[0]);
  const snap = powerflow.snapshots[snapKey];
  const spread = powerflow.price_spread[snapKey];

  const branchName = (id: string) =>
    system.branches.find((b) => b.id === id)?.name ?? id;

  const zones = Object.keys(snap.zone_price).sort(
    (a, b) => snap.zone_price[b] - snap.zone_price[a],
  );
  const maxZonePrice = Math.max(...zones.map((z) => snap.zone_price[z]));

  return (
    <Section
      id="powerflow"
      eyebrow="Study 2 · Power flow"
      title="Network-constrained prices and congestion"
      description="A DC optimal power flow over the PTDF network produces locational marginal prices and branch flows. Switch the map to “Nodal price” to see how transmission limits separate cheap and expensive buses. In the Julia package this is the PowerFlows.jl + network-constrained PowerSimulations.jl workflow."
    >
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <div className="flex rounded-lg border border-white/10 bg-ink-850/80 p-0.5 text-xs">
          {keys.map((key) => (
            <button
              key={key}
              onClick={() => setSnapKey(key)}
              className={`whitespace-nowrap rounded-md px-3 py-1.5 font-medium transition-colors ${
                snapKey === key ? "bg-brand text-ink-950" : "text-slate-400 hover:text-white"
              }`}
            >
              {SNAPSHOT_LABELS[key] ?? key}
            </button>
          ))}
        </div>
        <span className="font-mono text-xs text-slate-500">
          {fmt(snap.total_load_mw)} MW load · energy ${snap.energy_price.toFixed(2)}/MWh · zonal spread ${spread.toFixed(2)}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        <Reveal className="lg:col-span-3">
          <ChartFrame
            title="Locational marginal pricing"
            subtitle="Toggle “Nodal price” · node color = LMP, line color = loading"
          >
            <NetworkMap key={snapKey} system={system} snapshot={snap} />
          </ChartFrame>
        </Reveal>

        <div className="space-y-4 lg:col-span-2">
          <Reveal>
            <ChartFrame title="Zonal prices" subtitle="Load-weighted LMP by zone">
              <div className="space-y-3">
                {zones.map((z) => (
                  <div key={z}>
                    <div className="mb-1 flex items-center justify-between text-sm">
                      <span className="inline-flex items-center gap-2 text-slate-200">
                        <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: zoneColor(z) }} />
                        {z}
                      </span>
                      <span className="font-mono font-medium text-white">
                        ${snap.zone_price[z].toFixed(2)}
                      </span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-white/5">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${(snap.zone_price[z] / maxZonePrice) * 100}%`, backgroundColor: zoneColor(z) }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </ChartFrame>
          </Reveal>

          <Reveal delay={0.08}>
            <Card className="card-pad">
              <div className="mb-3 flex items-center gap-2">
                {snap.congested.length > 0 ? (
                  <AlertTriangle className="h-4 w-4 text-orange-400" />
                ) : (
                  <ArrowRightLeft className="h-4 w-4 text-brand-glow" />
                )}
                <h3 className="text-sm font-semibold text-white">
                  Binding constraints
                  <span className="ml-2 font-mono text-xs font-normal text-slate-400">
                    {snap.congested.length} of {system.n_branch}
                  </span>
                </h3>
              </div>
              {snap.congested.length === 0 ? (
                <p className="text-sm text-slate-400">
                  No transmission limits bind in this snapshot — prices are uniform across the network.
                </p>
              ) : (
                <ul className="space-y-2">
                  {snap.congested.map((id) => (
                    <li key={id} className="flex items-center justify-between rounded-lg border border-orange-500/20 bg-orange-500/5 px-3 py-2">
                      <span className="text-sm text-slate-200">{branchName(id)}</span>
                      <span className="font-mono text-xs text-orange-300">
                        {fmt(Math.abs(snap.flows[id]))} MW · {snap.loading[id].toFixed(0)}%
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </Reveal>
        </div>
      </div>
    </Section>
  );
}
