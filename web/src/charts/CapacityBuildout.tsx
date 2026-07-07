import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { orderedTechs, techColor, techLabel } from "../lib/data";
import type { ExpansionData } from "../lib/types";
import { TooltipShell, axisStyle, gridStyle } from "./common";

export function CapacityBuildout({ data }: { data: ExpansionData }) {
  const techs = orderedTechs(
    Object.keys(data.capacity_mw).filter((t) =>
      data.capacity_mw[t].some((v) => v > 1),
    ),
  );

  const rows = data.periods.map((year, i) => {
    const row: Record<string, number> = { year };
    for (const t of techs) row[t] = data.capacity_mw[t][i] / 1000; // GW
    return row;
  });

  return (
    <ResponsiveContainer width="100%" height={320}>
      <AreaChart data={rows} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
        <defs>
          {techs.map((t) => (
            <linearGradient key={t} id={`cap-${t}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={techColor(t)} stopOpacity={0.95} />
              <stop offset="100%" stopColor={techColor(t)} stopOpacity={0.5} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid {...gridStyle} vertical={false} />
        <XAxis dataKey="year" {...axisStyle} />
        <YAxis
          {...axisStyle}
          width={48}
          tickFormatter={(v: number) => `${v.toFixed(0)}`}
          label={{ value: "GW", position: "top", fill: "#64748b", fontSize: 10, dx: 8 }}
        />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const ordered = [...payload].reverse();
            const total = ordered.reduce((a, p) => a + (p.value as number), 0);
            return (
              <TooltipShell
                title={`${label}`}
                rows={ordered.map((p) => ({
                  name: techLabel(p.dataKey as string),
                  value: p.value as number,
                  color: p.color as string,
                }))}
                footer={`Total firm + variable  ${total.toFixed(1)} GW`}
              />
            );
          }}
        />
        {techs.map((t) => (
          <Area
            key={t}
            type="monotone"
            dataKey={t}
            stackId="cap"
            stroke={techColor(t)}
            strokeWidth={0}
            fill={`url(#cap-${t})`}
            isAnimationActive
            animationDuration={900}
          />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}
