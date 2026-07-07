import { Activity, DollarSign, Factory, Gauge, Leaf, Wind } from "lucide-react";
import { Section } from "../components/Section";
import { Card, Counter, Reveal } from "../components/ui";
import { expansion, operations } from "../lib/data";
import type { ReactNode } from "react";

const k = operations.kpis;

interface Kpi {
  icon: ReactNode;
  label: string;
  value: number;
  digits?: number;
  prefix?: string;
  suffix?: string;
  sub: string;
  accent: string;
}

const KPIS: Kpi[] = [
  {
    icon: <Activity className="h-5 w-5" />,
    label: "Annual demand served",
    value: k.demand_gwh / 1000,
    digits: 1,
    suffix: " TWh",
    sub: `peak ${(k.peak_demand_mw / 1000).toFixed(1)} GW · load factor ${(k.load_factor * 100).toFixed(0)}%`,
    accent: "#38bdf8",
  },
  {
    icon: <Wind className="h-5 w-5" />,
    label: "Renewable share",
    value: k.renewable_share * 100,
    digits: 1,
    suffix: "%",
    sub: `${(k.clean_share * 100).toFixed(0)}% carbon-free incl. nuclear`,
    accent: "#14b8a6",
  },
  {
    icon: <Leaf className="h-5 w-5" />,
    label: "CO₂ emissions",
    value: k.emissions_mt,
    digits: 2,
    suffix: " Mt",
    sub: `${k.emissions_rate_kg_per_mwh.toFixed(0)} kg/MWh grid intensity`,
    accent: "#a3e635",
  },
  {
    icon: <DollarSign className="h-5 w-5" />,
    label: "Avg. energy price",
    value: k.avg_price,
    digits: 2,
    prefix: "$",
    sub: `peak $${k.peak_price.toFixed(0)}/MWh · ${k.unserved_mwh.toFixed(0)} MWh unserved`,
    accent: "#f59e0b",
  },
  {
    icon: <Gauge className="h-5 w-5" />,
    label: "Capacity-expansion NPV",
    value: expansion.objective_busd,
    digits: 1,
    prefix: "$",
    suffix: "B",
    sub: `${expansion.scenario} · ${expansion.periods[0]}–${expansion.periods[expansion.periods.length - 1]}`,
    accent: "#c026d3",
  },
  {
    icon: <Factory className="h-5 w-5" />,
    label: "Decarbonization reached",
    value: (1 - expansion.emissions_mt[expansion.emissions_mt.length - 1] / expansion.emissions_mt[0]) * 100,
    digits: 0,
    suffix: "%",
    sub: `${expansion.emissions_mt[0].toFixed(1)} → ${expansion.emissions_mt[expansion.emissions_mt.length - 1].toFixed(2)} MtCO₂`,
    accent: "#22d3ee",
  },
];

export function Overview() {
  return (
    <Section
      id="overview"
      eyebrow="At a glance"
      title="One system, three studies, every number reproducible"
      description="Headline results from the SiennaScope platform — produced by the Julia/Sienna modeling engine and a reproducible pipeline from a single shared dataset. Hover any chart below to inspect the underlying values."
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {KPIS.map((kpi, i) => (
          <Reveal key={kpi.label} delay={i * 0.05}>
            <Card className="card-pad group relative overflow-hidden">
              <div
                className="absolute -right-8 -top-8 h-24 w-24 rounded-full opacity-20 blur-2xl transition-opacity group-hover:opacity-40"
                style={{ backgroundColor: kpi.accent }}
              />
              <div className="flex items-start justify-between">
                <div
                  className="inline-flex h-10 w-10 items-center justify-center rounded-xl"
                  style={{ backgroundColor: `${kpi.accent}1a`, color: kpi.accent }}
                >
                  {kpi.icon}
                </div>
              </div>
              <div className="mt-4 stat-value">
                <Counter
                  to={kpi.value}
                  digits={kpi.digits ?? 0}
                  prefix={kpi.prefix ?? ""}
                  suffix={kpi.suffix ?? ""}
                />
              </div>
              <div className="mt-1 text-sm font-medium text-slate-300">{kpi.label}</div>
              <div className="mt-1 text-xs text-slate-500">{kpi.sub}</div>
            </Card>
          </Reveal>
        ))}
      </div>
    </Section>
  );
}
