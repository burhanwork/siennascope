import { useState } from "react";
import { Section } from "../components/Section";
import { ChartFrame, Legend, Reveal } from "../components/ui";
import { DispatchStack } from "../charts/DispatchStack";
import { DurationCurve } from "../charts/DurationCurve";
import { GenerationMix } from "../charts/GenerationMix";
import { operations, orderedTechs, techColor, techLabel } from "../lib/data";
import { pct } from "../lib/format";

export function OperationsSection() {
  const [week, setWeek] = useState<"summer_week" | "winter_week">("summer_week");
  const block = operations[week];
  const k = operations.kpis;

  const stackTechs = orderedTechs(
    Object.keys(block.dispatch).filter((t) => block.dispatch[t].some((v) => Math.abs(v) > 0.5)),
  );

  const cfTechs = orderedTechs(Object.keys(operations.capacity_factor)).filter(
    (t) => operations.capacity_factor[t] > 0.001,
  );

  return (
    <Section
      id="operations"
      eyebrow="Study 1 · Production cost"
      title="Hourly operations across a full weather year"
      description="An 8,760-hour economic dispatch co-optimizes thermal commitment, renewables, hydro and storage. In the Julia package this is a sequential PowerSimulations.jl unit-commitment → economic-dispatch simulation; here every hour is reproduced by the pipeline."
    >
      <Reveal>
        <ChartFrame
          title="Generation dispatch — representative week"
          subtitle="Stacked output by technology · dashed line is demand"
          right={
            <div className="flex rounded-lg border border-white/10 bg-ink-850/80 p-0.5 text-xs">
              {([
                ["summer_week", "Summer peak"],
                ["winter_week", "Winter peak"],
              ] as const).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => setWeek(key)}
                  className={`whitespace-nowrap rounded-md px-2.5 py-1 font-medium transition-colors ${
                    week === key ? "bg-brand text-ink-950" : "text-slate-400 hover:text-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          }
        >
          <DispatchStack week={block} />
          <div className="mt-3">
            <Legend items={stackTechs.map((t) => ({ label: techLabel(t), color: techColor(t) }))} />
          </div>
        </ChartFrame>
      </Reveal>

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Reveal>
          <ChartFrame title="Annual generation mix" subtitle="Share of energy served by technology">
            <div className="grid grid-cols-1 items-center gap-4 sm:grid-cols-2">
              <GenerationMix generation={k.generation_gwh} />
              <div className="space-y-1.5">
                {orderedTechs(Object.keys(k.generation_gwh))
                  .filter((t) => k.generation_gwh[t] > 0.5)
                  .map((t) => (
                    <div key={t} className="flex items-center justify-between text-xs">
                      <span className="inline-flex items-center gap-1.5 text-slate-300">
                        <span className="h-2.5 w-2.5 rounded-[3px]" style={{ backgroundColor: techColor(t) }} />
                        {techLabel(t)}
                      </span>
                      <span className="font-mono text-slate-400">
                        {(k.generation_gwh[t] / 1000).toFixed(1)} TWh
                      </span>
                    </div>
                  ))}
              </div>
            </div>
          </ChartFrame>
        </Reveal>

        <Reveal delay={0.08}>
          <ChartFrame title="Capacity factors" subtitle="Realized utilization by technology">
            <div className="space-y-2.5 pt-1">
              {cfTechs.map((t) => (
                <div key={t}>
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="text-slate-300">{techLabel(t)}</span>
                    <span className="font-mono text-slate-400">{pct(operations.capacity_factor[t])}</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-white/5">
                    <div
                      className="h-full rounded-full"
                      style={{ width: `${operations.capacity_factor[t] * 100}%`, backgroundColor: techColor(t) }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </ChartFrame>
        </Reveal>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Reveal>
          <ChartFrame
            title="Price duration curve"
            subtitle={`System marginal price · avg $${k.avg_price.toFixed(2)}/MWh`}
          >
            <DurationCurve curve={operations.price_duration} color="#f59e0b" unit="$/MWh" label="Price" />
          </ChartFrame>
        </Reveal>
        <Reveal delay={0.08}>
          <ChartFrame
            title="Load duration curve"
            subtitle={`Peak ${(k.peak_demand_mw / 1000).toFixed(1)} GW · min ${(k.min_demand_mw / 1000).toFixed(1)} GW`}
          >
            <DurationCurve curve={operations.load_duration} color="#38bdf8" unit="MW" label="Load" />
          </ChartFrame>
        </Reveal>
      </div>
    </Section>
  );
}
