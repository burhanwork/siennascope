import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { orderedTechs, techColor, techLabel } from "../lib/data";
import { TooltipShell } from "./common";

export function GenerationMix({
  generation,
  height = 260,
}: {
  generation: Record<string, number>;
  height?: number;
}) {
  const total = Object.values(generation).reduce((a, b) => a + Math.max(b, 0), 0);
  const data = orderedTechs(Object.keys(generation))
    .filter((t) => generation[t] > 0.5)
    .map((t) => ({
      name: techLabel(t),
      tech: t,
      value: Math.max(generation[t], 0),
      color: techColor(t),
    }));

  return (
    <div className="relative">
      <ResponsiveContainer width="100%" height={height}>
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            innerRadius="62%"
            outerRadius="92%"
            paddingAngle={1.5}
            stroke="none"
            startAngle={90}
            endAngle={-270}
            isAnimationActive
            animationDuration={900}
          >
            {data.map((d) => (
              <Cell key={d.tech} fill={d.color} />
            ))}
          </Pie>
          <Tooltip
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const d = payload[0].payload as { name: string; value: number; color: string };
              return (
                <TooltipShell
                  rows={[{ name: d.name, value: d.value, color: d.color }]}
                  footer={`${((d.value / total) * 100).toFixed(1)}% of generation`}
                />
              );
            }}
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-mono text-2xl font-semibold text-white">
          {(total / 1000).toFixed(1)}
        </span>
        <span className="text-[11px] uppercase tracking-wider text-slate-400">TWh / yr</span>
      </div>
    </div>
  );
}
