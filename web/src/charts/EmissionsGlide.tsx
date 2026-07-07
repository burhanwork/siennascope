import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ExpansionData } from "../lib/types";
import { TooltipShell, axisStyle, gridStyle } from "./common";

export function EmissionsGlide({ data }: { data: ExpansionData }) {
  const rows = data.periods.map((year, i) => ({
    year,
    emissions: data.emissions_mt[i],
    cap: data.emissions_cap_mt[i],
    investment: data.investment_busd[i],
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <ComposedChart data={rows} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
        <defs>
          <linearGradient id="capArea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ef4444" stopOpacity={0.18} />
            <stop offset="100%" stopColor="#ef4444" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid {...gridStyle} vertical={false} />
        <XAxis dataKey="year" {...axisStyle} />
        <YAxis
          yAxisId="emis"
          {...axisStyle}
          width={48}
          label={{ value: "MtCO₂", position: "top", fill: "#64748b", fontSize: 10, dx: 12 }}
        />
        <YAxis yAxisId="inv" orientation="right" {...axisStyle} width={40} />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const p = payload[0].payload as {
              emissions: number;
              cap: number;
              investment: number;
            };
            return (
              <TooltipShell
                title={`${label}`}
                rows={[
                  { name: "Emissions", value: p.emissions, color: "#38bdf8" },
                  { name: "CO₂ cap", value: p.cap, color: "#ef4444" },
                  { name: "New investment ($B)", value: p.investment, color: "#a3e635" },
                ]}
              />
            );
          }}
        />
        <Bar
          yAxisId="inv"
          dataKey="investment"
          fill="#a3e635"
          fillOpacity={0.22}
          radius={[4, 4, 0, 0]}
          barSize={26}
        />
        <Area
          yAxisId="emis"
          type="monotone"
          dataKey="cap"
          stroke="#ef4444"
          strokeWidth={1.5}
          strokeDasharray="5 4"
          fill="url(#capArea)"
          isAnimationActive={false}
        />
        <Line
          yAxisId="emis"
          type="monotone"
          dataKey="emissions"
          stroke="#38bdf8"
          strokeWidth={2.6}
          dot={{ r: 3, fill: "#38bdf8" }}
          isAnimationActive
          animationDuration={1100}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
