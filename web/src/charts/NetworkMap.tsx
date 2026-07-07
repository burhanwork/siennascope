import { useMemo, useState } from "react";
import { zoneColor } from "../lib/data";
import type { Snapshot, SystemData } from "../lib/types";

type Mode = "loading" | "lmp";

const PAD = 12;
const VB = 120;

function loadingColor(pct: number): string {
  if (pct >= 99.5) return "#ef4444";
  if (pct >= 85) return "#f97316";
  if (pct >= 65) return "#f59e0b";
  if (pct >= 40) return "#22d3ee";
  return "#334155";
}

function lerp(a: number, b: number, t: number) {
  return a + (b - a) * t;
}

// cyan -> amber -> red ramp for LMP heat
function priceColor(t: number): string {
  const stops = [
    [34, 211, 238],
    [245, 158, 11],
    [239, 68, 68],
  ];
  const seg = t < 0.5 ? 0 : 1;
  const lt = t < 0.5 ? t / 0.5 : (t - 0.5) / 0.5;
  const [r, g, b] = stops[seg].map((c, i) => Math.round(lerp(c, stops[seg + 1][i], lt)));
  return `rgb(${r},${g},${b})`;
}

export function NetworkMap({
  system,
  snapshot,
}: {
  system: SystemData;
  snapshot: Snapshot;
}) {
  const [mode, setMode] = useState<Mode>("loading");
  const [hover, setHover] = useState<{ x: number; y: number; html: string } | null>(null);

  const { pos, lmpRange } = useMemo(() => {
    const xs = system.buses.map((b) => b.x);
    const ys = system.buses.map((b) => b.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const pos: Record<string, { x: number; y: number }> = {};
    for (const b of system.buses) {
      pos[b.id] = {
        x: PAD + ((b.x - minX) / (maxX - minX)) * (VB - 2 * PAD),
        // flip y so high-elevation Highlands sit toward the top
        y: PAD + ((maxY - b.y) / (maxY - minY)) * (VB - 2 * PAD),
      };
    }
    const lmps = Object.values(snapshot.lmp);
    return { pos, lmpRange: { min: Math.min(...lmps), max: Math.max(...lmps) } };
  }, [system, snapshot]);

  const maxGen = Math.max(...Object.values(snapshot.gen_by_bus), 1);

  return (
    <div className="relative">
      {/* mode toggle */}
      <div className="absolute right-0 top-0 z-10 flex rounded-lg border border-white/10 bg-ink-850/80 p-0.5 text-xs backdrop-blur">
        {(["loading", "lmp"] as Mode[]).map((m) => (
          <button
            key={m}
            onClick={() => setMode(m)}
            className={`whitespace-nowrap rounded-md px-2.5 py-1 font-medium transition-colors ${
              mode === m ? "bg-brand text-ink-950" : "text-slate-400 hover:text-white"
            }`}
          >
            {m === "loading" ? "Line loading" : "Nodal price"}
          </button>
        ))}
      </div>

      <style>{`@keyframes flowdash { to { stroke-dashoffset: -24; } }`}</style>

      <svg viewBox={`0 0 ${VB} ${VB}`} className="w-full" role="img" aria-label="Transmission network map">
        <defs>
          <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="1.4" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* branches */}
        {system.branches.map((br) => {
          const a = pos[br.from];
          const b = pos[br.to];
          const loadPct = snapshot.loading[br.id] ?? 0;
          const flow = snapshot.flows[br.id] ?? 0;
          const congested = snapshot.congested.includes(br.id);
          const color = mode === "loading" ? loadingColor(loadPct) : "#1e293b";
          const width = 0.5 + (br.rating / 1400) * 1.6;
          // animation speed scales with loading; reverse if flow is from->to negative
          const speed = Math.max(0.6, 2.6 - loadPct / 45);
          const reverse = flow < 0;
          return (
            <g key={br.id}>
              <line
                x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                stroke={color} strokeWidth={width} strokeLinecap="round"
                opacity={mode === "loading" ? 0.9 : 0.4}
              />
              {mode === "loading" && loadPct > 8 && (
                <line
                  x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                  stroke={congested ? "#fecaca" : "#e2e8f0"}
                  strokeWidth={width * 0.5}
                  strokeLinecap="round"
                  strokeDasharray="1.5 6"
                  opacity={congested ? 0.95 : 0.5}
                  style={{
                    animation: `flowdash ${speed}s linear infinite`,
                    animationDirection: reverse ? "reverse" : "normal",
                  }}
                />
              )}
              {/* invisible thick hover target */}
              <line
                x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                stroke="transparent" strokeWidth={4}
                onMouseMove={() =>
                  setHover({
                    x: ((a.x + b.x) / 2 / VB) * 100,
                    y: ((a.y + b.y) / 2 / VB) * 100,
                    html: `${br.name}|${Math.abs(flow).toFixed(0)} MW · ${loadPct.toFixed(0)}% of ${br.rating} MW${congested ? " · CONGESTED" : ""}`,
                  })
                }
                onMouseLeave={() => setHover(null)}
              />
            </g>
          );
        })}

        {/* buses */}
        {system.buses.map((bus) => {
          const p = pos[bus.id];
          const gen = snapshot.gen_by_bus[bus.id] ?? 0;
          const r = 1.6 + (gen / maxGen) * 3.2;
          const lmp = snapshot.lmp[bus.id] ?? 0;
          const t = (lmp - lmpRange.min) / Math.max(lmpRange.max - lmpRange.min, 1e-6);
          const fill = mode === "lmp" ? priceColor(t) : zoneColor(bus.zone);
          return (
            <g key={bus.id} filter="url(#nodeGlow)">
              <circle
                cx={p.x} cy={p.y} r={r}
                fill={fill}
                stroke="#0b1220" strokeWidth={0.5}
                onMouseMove={() =>
                  setHover({
                    x: (p.x / VB) * 100,
                    y: (p.y / VB) * 100,
                    html: `${bus.name} (${bus.zone})|${gen.toFixed(0)} MW gen · LMP $${lmp.toFixed(2)}`,
                  })
                }
                onMouseLeave={() => setHover(null)}
                className="cursor-pointer"
              />
              <text
                x={p.x} y={p.y - r - 1.4}
                textAnchor="middle"
                className="fill-slate-400"
                style={{ fontSize: 2.8, fontFamily: "JetBrains Mono, monospace" }}
              >
                {bus.id}
              </text>
            </g>
          );
        })}
      </svg>

      {hover && (
        <div
          className="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-full rounded-lg border border-white/10 bg-ink-850/95 px-2.5 py-1.5 text-xs shadow-glow backdrop-blur"
          style={{ left: `${hover.x}%`, top: `${hover.y - 1}%` }}
        >
          <div className="font-medium text-white">{hover.html.split("|")[0]}</div>
          <div className="font-mono text-[11px] text-slate-400">{hover.html.split("|")[1]}</div>
        </div>
      )}
    </div>
  );
}
