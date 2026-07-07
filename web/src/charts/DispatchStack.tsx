import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { orderedTechs, techColor, techLabel } from "../lib/data";
import type { WeekBlock } from "../lib/types";
import { TooltipShell, axisStyle, gridStyle } from "./common";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function DispatchStack({ week }: { week: WeekBlock }) {
  const techs = orderedTechs(
    Object.keys(week.dispatch).filter((t) =>
      week.dispatch[t].some((v) => Math.abs(v) > 0.5),
    ),
  );

  const rows = week.load.map((load, i) => {
    const row: Record<string, number> = { hour: i, load, price: week.price[i] };
    for (const t of techs) {
      // Only show positive generation in the stack; storage charging shows as 0.
      row[t] = Math.max(week.dispatch[t][i], 0);
    }
    return row;
  });

  return (
    <ResponsiveContainer width="100%" height={340}>
      <AreaChart data={rows} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
        <defs>
          {techs.map((t) => (
            <linearGradient key={t} id={`g-${t}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={techColor(t)} stopOpacity={0.95} />
              <stop offset="100%" stopColor={techColor(t)} stopOpacity={0.55} />
            </linearGradient>
          ))}
        </defs>
        <CartesianGrid {...gridStyle} vertical={false} />
        <XAxis
          dataKey="hour"
          {...axisStyle}
          ticks={[0, 24, 48, 72, 96, 120, 144]}
          tickFormatter={(h: number) => DAYS[Math.floor(h / 24)] ?? ""}
        />
        <YAxis
          {...axisStyle}
          width={48}
          tickFormatter={(v: number) => `${(v / 1000).toFixed(0)}`}
          label={{
            value: "GW",
            angle: 0,
            position: "top",
            fill: "#64748b",
            fontSize: 10,
            dx: 8,
          }}
        />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const ordered = [...payload]
              .filter((p) => p.dataKey !== "price" && (p.value as number) > 0.5)
              .reverse();
            const hour = label as number;
            const price = (payload[0]?.payload as { price: number })?.price ?? 0;
            return (
              <TooltipShell
                title={`${DAYS[Math.floor(hour / 24)]} · ${String(hour % 24).padStart(2, "0")}:00`}
                rows={ordered.map((p) => ({
                  name: techLabel(p.dataKey as string),
                  value: p.value as number,
                  color: p.color as string,
                }))}
                footer={`System price  $${price.toFixed(2)}/MWh`}
              />
            );
          }}
        />
        {techs.map((t) => (
          <Area
            key={t}
            type="monotone"
            dataKey={t}
            stackId="gen"
            stroke={techColor(t)}
            strokeWidth={0}
            fill={`url(#g-${t})`}
            isAnimationActive={true}
            animationDuration={900}
          />
        ))}
        <Line
          type="monotone"
          dataKey="load"
          stroke="#e2e8f0"
          strokeWidth={1.6}
          strokeDasharray="4 3"
          dot={false}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
