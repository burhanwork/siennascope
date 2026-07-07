import { Section } from "../components/Section";
import { ChartFrame, Legend, Reveal, Card } from "../components/ui";
import { CapacityBuildout } from "../charts/CapacityBuildout";
import { EmissionsGlide } from "../charts/EmissionsGlide";
import { expansion, orderedTechs, techColor, techLabel } from "../lib/data";
import { pct } from "../lib/format";

export function ExpansionSection() {
  const e = expansion;
  const lastIdx = e.periods.length - 1;
  const buildTechs = orderedTechs(
    Object.keys(e.new_builds_mw).filter((t) => e.new_builds_mw[t].some((v) => v > 1)),
  );
  const totalInvestment = e.investment_busd.reduce((a, b) => a + b, 0);
  const cumNewBuild = (t: string) => e.new_builds_mw[t].reduce((a, b) => a + b, 0);

  const capLegend = orderedTechs(
    Object.keys(e.capacity_mw).filter((t) => e.capacity_mw[t].some((v) => v > 1)),
  ).map((t) => ({ label: techLabel(t), color: techColor(t) }));

  return (
    <Section
      id="expansion"
      eyebrow="Study 3 · Capacity expansion"
      title={`Planning the grid to ${e.periods[lastIdx]} — ${e.scenario}`}
      description="A multi-period investment model co-optimizes new generation and storage with representative-day operations under a declining CO₂ cap and a firm-capacity reserve constraint. It chooses what to build, and when, at least cost."
    >
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        <Reveal className="lg:col-span-3">
          <ChartFrame
            title="Capacity build-out"
            subtitle="Installed capacity by technology across planning periods"
            right={<Legend items={capLegend} />}
          >
            <CapacityBuildout data={e} />
          </ChartFrame>
        </Reveal>
        <Reveal delay={0.08} className="lg:col-span-2">
          <ChartFrame
            title="Emissions glide path"
            subtitle="CO₂ vs. cap (line/area) · new investment (bars)"
          >
            <EmissionsGlide data={e} />
          </ChartFrame>
        </Reveal>
      </div>

      {/* economics + what-gets-built */}
      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Reveal>
          <Card className="card-pad h-full">
            <h3 className="text-sm font-semibold text-white">Plan economics</h3>
            <dl className="mt-4 space-y-3 text-sm">
              <Row label="Net present value" value={`$${e.objective_busd.toFixed(1)}B`} />
              <Row label="Total new investment" value={`$${totalInvestment.toFixed(1)}B`} />
              <Row label="Demand growth" value={`${(e.assumptions.demand_growth * 100).toFixed(1)}%/yr`} />
              <Row label="Discount rate" value={pct(e.assumptions.discount_rate)} />
              <Row label="Reserve-margin target" value={pct(e.assumptions.reserve_margin_target)} />
              <Row label="Coal retirement" value={`${e.assumptions.coal_retirement_year}`} />
            </dl>
          </Card>
        </Reveal>

        <Reveal delay={0.06} className="lg:col-span-2">
          <Card className="card-pad h-full">
            <h3 className="text-sm font-semibold text-white">What gets built</h3>
            <p className="mt-1 text-xs text-slate-400">
              Cumulative new capacity added over the horizon, by technology.
            </p>
            <div className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3">
              {buildTechs.map((t) => (
                <div key={t} className="flex items-center gap-2.5">
                  <span className="h-8 w-1 rounded-full" style={{ backgroundColor: techColor(t) }} />
                  <div>
                    <div className="font-mono text-lg font-semibold text-white">
                      {(cumNewBuild(t) / 1000).toFixed(1)}
                      <span className="ml-1 text-xs font-normal text-slate-400">GW</span>
                    </div>
                    <div className="text-xs text-slate-400">{techLabel(t)}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-5 rounded-xl border border-white/5 bg-white/5 px-4 py-3 text-sm text-slate-300">
              Reserve margin held at or above target every period
              <span className="ml-2 font-mono text-xs text-brand-glow">
                ({e.reserve_margin.map((r) => `${(r * 100).toFixed(0)}%`).join(" · ")})
              </span>
            </div>
          </Card>
        </Reveal>
      </div>
    </Section>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between border-b border-white/5 pb-2">
      <dt className="text-slate-400">{label}</dt>
      <dd className="font-mono font-medium text-white">{value}</dd>
    </div>
  );
}
