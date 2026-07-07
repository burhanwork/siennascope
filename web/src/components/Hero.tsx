import { motion } from "framer-motion";
import { ArrowRight, Cpu, GitBranch, Zap } from "lucide-react";
import { expansion, meta, system } from "../lib/data";
import { Pill } from "./ui";

const SIENNA_PACKAGES = [
  "PowerSystems.jl",
  "PowerSimulations.jl",
  "PowerFlows.jl",
  "PowerAnalytics.jl",
];

export function Hero() {
  return (
    <section id="top" className="relative overflow-hidden">
      {/* animated blueprint backdrop */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.35]"
        style={{
          backgroundImage:
            "linear-gradient(to right, rgba(148,163,184,0.07) 1px, transparent 1px), linear-gradient(to bottom, rgba(148,163,184,0.07) 1px, transparent 1px)",
          backgroundSize: "44px 44px",
          maskImage: "radial-gradient(ellipse 80% 60% at 50% 0%, black, transparent 75%)",
          WebkitMaskImage: "radial-gradient(ellipse 80% 60% at 50% 0%, black, transparent 75%)",
        }}
      />
      <div className="pointer-events-none absolute -top-24 left-1/2 h-72 w-[42rem] -translate-x-1/2 rounded-full bg-brand/20 blur-[120px]" />

      <div className="relative mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 sm:pt-20 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          className="max-w-3xl"
        >
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-brand/25 bg-brand/10 px-3 py-1 text-xs font-medium text-brand-glow">
            <Zap className="h-3.5 w-3.5" />
            Open-source power-systems platform · built on Sienna
          </div>

          <h1 className="text-balance text-4xl font-extrabold leading-[1.05] tracking-tight text-white sm:text-6xl">
            Power systems modeling,
            <span className="bg-gradient-to-r from-brand-glow via-brand to-brand-violet bg-clip-text text-transparent">
              {" "}
              end to end.
            </span>
          </h1>

          <p className="mt-6 max-w-2xl text-pretty text-lg leading-relaxed text-slate-300">
            The <span className="font-semibold text-white">Ultra Tech Sienna Reference
            Platform</span> is an open-source platform for power-systems modeling and
            analytics on the Sienna stack. It takes a transmission system through{" "}
            <span className="text-brand-glow">production-cost operations</span>,{" "}
            <span className="text-brand-amber">multi-decade capacity expansion</span>, and{" "}
            <span className="text-brand-violet">network power flow</span> in one reproducible
            workflow.
          </p>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <a
              href="#overview"
              className="group inline-flex items-center gap-2 rounded-xl bg-brand px-5 py-2.5 text-sm font-semibold text-ink-950 transition-transform hover:scale-[1.02]"
            >
              Explore the platform
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </a>
            <a
              href="#capabilities"
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-5 py-2.5 text-sm font-semibold text-slate-200 transition-colors hover:bg-white/10"
            >
              Platform capabilities
            </a>
          </div>

          <div className="mt-8 flex flex-wrap gap-2">
            {SIENNA_PACKAGES.map((p) => (
              <Pill key={p} color="#38bdf8">
                {p}
              </Pill>
            ))}
          </div>
        </motion.div>

        {/* stat strip */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
          className="mt-14 grid grid-cols-2 gap-4 sm:grid-cols-4"
        >
          <HeroStat icon={<GitBranch className="h-4 w-4" />} value={`${system.n_bus}-bus`} label="3-zone test system" />
          <HeroStat icon={<Cpu className="h-4 w-4" />} value="3 studies" label="ops · expansion · power flow" />
          <HeroStat icon={<Zap className="h-4 w-4" />} value={`${system.total_capacity_mw.toLocaleString()} MW`} label="installed fleet" />
          <HeroStat icon={<ArrowRight className="h-4 w-4" />} value={expansion.scenario} label={`${expansion.periods[0]}–${expansion.periods[expansion.periods.length - 1]} pathway`} />
        </motion.div>
        <p className="mt-4 font-mono text-[11px] text-slate-500">
          dataset · {meta.study} · seed {meta.seed}
        </p>
      </div>
    </section>
  );
}

function HeroStat({ icon, value, label }: { icon: React.ReactNode; value: string; label: string }) {
  return (
    <div className="card card-pad">
      <div className="mb-2 inline-flex h-8 w-8 items-center justify-center rounded-lg bg-brand/10 text-brand-glow">
        {icon}
      </div>
      <div className="font-mono text-lg font-semibold text-white">{value}</div>
      <div className="mt-0.5 text-xs text-slate-400">{label}</div>
    </div>
  );
}
