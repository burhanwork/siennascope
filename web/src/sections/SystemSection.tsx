import { Section } from "../components/Section";
import { Card, ChartFrame, Legend, Reveal } from "../components/ui";
import { NetworkMap } from "../charts/NetworkMap";
import { orderedTechs, system, techColor, techLabel, zoneColor } from "../lib/data";
import { powerflow } from "../lib/data";
import { fmt } from "../lib/format";

export function SystemSection() {
  const snapshot = powerflow.snapshots.peak;
  const fleet = system.fleet_mw;
  const techs = orderedTechs(Object.keys(fleet).filter((t) => fleet[t] > 0));
  const maxCap = Math.max(...techs.map((t) => fleet[t]));

  return (
    <Section
      id="system"
      eyebrow="The system"
      title="A three-zone test interconnection, built in PowerSystems.jl"
      description={
        <>
          {system.name} — {system.n_bus} buses, {system.n_branch} branches,{" "}
          {system.n_generators} generators and {system.n_storage} battery fleets across three
          zones connected by intertie lines. The same network drives every study below.
        </>
      }
    >
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        {/* network map */}
        <Reveal className="lg:col-span-3">
          <ChartFrame
            title="Transmission network"
            subtitle="Peak-hour snapshot · line loading & power flow direction"
            right={
              <Legend
                items={[
                  { label: "<40%", color: "#334155" },
                  { label: "65%", color: "#f59e0b" },
                  { label: "85%", color: "#f97316" },
                  { label: "limit", color: "#ef4444" },
                ]}
              />
            }
          >
            <NetworkMap system={system} snapshot={snapshot} />
          </ChartFrame>
        </Reveal>

        {/* fleet bars */}
        <Reveal delay={0.08} className="lg:col-span-2">
          <ChartFrame title="Installed capacity" subtitle={`${fmt(system.total_capacity_mw)} MW total fleet`}>
            <div className="space-y-2.5">
              {techs.map((t) => (
                <div key={t}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="text-slate-300">{techLabel(t)}</span>
                    <span className="font-mono text-slate-400">{fmt(fleet[t])} MW</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-white/5">
                    <div
                      className="h-full rounded-full"
                      style={{ width: `${(fleet[t] / maxCap) * 100}%`, backgroundColor: techColor(t) }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </ChartFrame>
        </Reveal>
      </div>

      {/* zone cards */}
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {Object.entries(system.zone_meta).map(([zone, zmeta], i) => {
          const zfleet = system.fleet_by_zone_mw[zone] ?? {};
          const total = Object.values(zfleet).reduce((a, b) => a + b, 0);
          return (
            <Reveal key={zone} delay={i * 0.06}>
              <Card className="card-pad h-full">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: zoneColor(zone) }} />
                  <h3 className="font-semibold text-white">{zone}</h3>
                  <span className="ml-auto font-mono text-xs text-slate-400">{fmt(total)} MW</span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{zmeta.blurb}</p>
                <div className="mt-3 flex h-1.5 overflow-hidden rounded-full">
                  {orderedTechs(Object.keys(zfleet)).map((t) => (
                    <div
                      key={t}
                      title={`${techLabel(t)} ${fmt(zfleet[t])} MW`}
                      style={{ width: `${(zfleet[t] / total) * 100}%`, backgroundColor: techColor(t) }}
                    />
                  ))}
                </div>
              </Card>
            </Reveal>
          );
        })}
      </div>
    </Section>
  );
}
