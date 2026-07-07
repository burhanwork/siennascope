import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DurationCurve as Curve } from "../lib/types";
import { TooltipShell, axisStyle, gridStyle } from "./common";

export function DurationCurve({
  curve,
  color,
  unit,
  label,
  height = 240,
}: {
  curve: Curve;
  color: string;
  unit: string;
  label: string;
  height?: number;
}) {
  const rows = curve.pct.map((p, i) => ({ pct: p, value: curve.value[i] }));
  const id = `dc-${label.replace(/\s/g, "")}`;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={rows} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.7} />
            <stop offset="100%" stopColor={color} stopOpacity={0.04} />
          </linearGradient>
        </defs>
        <CartesianGrid {...gridStyle} vertical={false} />
        <XAxis
          dataKey="pct"
          {...axisStyle}
          type="number"
          domain={[0, 100]}
          ticks={[0, 25, 50, 75, 100]}
          tickFormatter={(v: number) => `${v}%`}
        />
        <YAxis {...axisStyle} width={48} />
        <Tooltip
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const d = payload[0].payload as { pct: number; value: number };
            return (
              <TooltipShell
                title={`${d.pct.toFixed(0)}% of hours`}
                rows={[{ name: label, value: d.value, color }]}
                footer={`${label} ≥ ${d.value.toFixed(1)} ${unit} for ${d.pct.toFixed(0)}% of the year`}
              />
            );
          }}
        />
        <Area
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={2}
          fill={`url(#${id})`}
          isAnimationActive
          animationDuration={900}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
