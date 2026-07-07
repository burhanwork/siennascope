import {
  BookOpen,
  Boxes,
  GitPullRequest,
  LineChart,
  TerminalSquare,
  Workflow,
} from "lucide-react";
import type { ReactNode } from "react";
import { Section } from "../components/Section";
import { Card, Reveal } from "../components/ui";

interface Capability {
  icon: ReactNode;
  title: string;
  requirement: string;
  demonstrated: string;
  artifact: string;
}

const CAPABILITIES: Capability[] = [
  {
    icon: <Boxes className="h-5 w-5" />,
    title: "Sienna platform integration",
    requirement: "PowerSystems.jl · PowerSimulations.jl · PowerFlows.jl",
    demonstrated:
      "A typed PowerSystems.jl data model is built from CSV, then driven through PowerSimulations.jl decision/emulation models and PowerFlows.jl analysis.",
    artifact: "src/systems · src/operations · src/powerflow",
  },
  {
    icon: <TerminalSquare className="h-5 w-5" />,
    title: "Idiomatic Julia",
    requirement: "Scientific computing, the right way",
    demonstrated:
      "A clean Julia package — module structure, multiple dispatch, reproducible Project.toml environments, typed APIs and docstrings throughout.",
    artifact: "src/SiennaScope.jl · Project.toml",
  },
  {
    icon: <Workflow className="h-5 w-5" />,
    title: "Optimization models",
    requirement: "Developed, formulated, and tested",
    demonstrated:
      "Unit-commitment & economic-dispatch templates, a sequential UC→ED simulation with feedforwards, and a JuMP capacity-expansion formulation — all unit-tested.",
    artifact: "src/operations · src/expansion · test/",
  },
  {
    icon: <GitPullRequest className="h-5 w-5" />,
    title: "Open-source engineering",
    requirement: "Version control · CI/CD · code review",
    demonstrated:
      "GitHub Actions for tests, docs and format checks; issue/PR templates, CODEOWNERS, a semantic changelog and contribution guidelines.",
    artifact: ".github/workflows · CONTRIBUTING.md",
  },
  {
    icon: <BookOpen className="h-5 w-5" />,
    title: "Documentation & training",
    requirement: "Built for teams to learn from",
    demonstrated:
      "A Documenter.jl site organized by the Diátaxis framework plus a multi-module training curriculum with hands-on exercises.",
    artifact: "docs/ · training/curriculum.md",
  },
  {
    icon: <LineChart className="h-5 w-5" />,
    title: "Planning & operations analytics",
    requirement: "Operations · power flow · expansion",
    demonstrated:
      "Three coupled studies — production cost, network power flow, and long-term expansion — with analytics surfaced in this interactive studio.",
    artifact: "results/ · web/ (this studio)",
  },
];

export function CapabilitiesSection() {
  return (
    <Section
      id="capabilities"
      eyebrow="Engineering"
      title="Built to professional, production-grade standards"
      description="Every capability below is backed by a concrete, inspectable artifact in the repository — typed Julia on the Sienna stack, tested optimization models, continuous integration, and documentation built for teams."
    >
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {CAPABILITIES.map((c, i) => (
          <Reveal key={c.title} delay={i * 0.05}>
            <Card className="card-pad group h-full transition-colors hover:border-brand/20">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-brand/10 text-brand-glow">
                {c.icon}
              </div>
              <h3 className="mt-4 font-semibold text-white">{c.title}</h3>
              <p className="mt-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                {c.requirement}
              </p>
              <p className="mt-3 text-sm leading-relaxed text-slate-400">{c.demonstrated}</p>
              <code className="mt-4 block truncate rounded-lg border border-white/5 bg-ink-950/60 px-3 py-2 font-mono text-[11px] text-brand-glow">
                {c.artifact}
              </code>
            </Card>
          </Reveal>
        ))}
      </div>
    </Section>
  );
}
