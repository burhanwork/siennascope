import type { ReactNode } from "react";

export interface TooltipDatum {
  name: string;
  value: number;
  color: string;
}

/** Styled tooltip shell shared by all Recharts charts. */
export function TooltipShell({
  title,
  rows,
  footer,
}: {
  title?: string;
  rows: TooltipDatum[];
  footer?: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-white/10 bg-ink-850/95 px-3 py-2.5 shadow-glow backdrop-blur-md">
      {title && (
        <div className="mb-1.5 font-mono text-[11px] uppercase tracking-wider text-slate-400">
          {title}
        </div>
      )}
      <div className="space-y-1">
        {rows.map((r) => (
          <div key={r.name} className="flex items-center justify-between gap-4 text-xs">
            <span className="inline-flex items-center gap-1.5 text-slate-300">
              <span
                className="h-2 w-2 rounded-[2px]"
                style={{ backgroundColor: r.color }}
              />
              {r.name}
            </span>
            <span className="font-mono font-medium text-white">
              {r.value.toLocaleString("en-US", { maximumFractionDigits: 1 })}
            </span>
          </div>
        ))}
      </div>
      {footer && <div className="mt-1.5 border-t border-white/10 pt-1.5 text-xs text-slate-400">{footer}</div>}
    </div>
  );
}

export const axisStyle = {
  stroke: "#334155",
  tick: { fill: "#64748b", fontSize: 11, fontFamily: "JetBrains Mono, monospace" },
  tickLine: false,
} as const;

export const gridStyle = {
  stroke: "rgba(148,163,184,0.08)",
  strokeDasharray: "0",
} as const;
