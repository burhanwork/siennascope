import type { ReactNode } from "react";
import { Reveal } from "./ui";

export function Section({
  id,
  eyebrow,
  title,
  description,
  children,
}: {
  id: string;
  eyebrow: string;
  title: string;
  description?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="scroll-mt-20 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <Reveal>
          <div className="mb-10 max-w-3xl">
            <p className="eyebrow">{eyebrow}</p>
            <h2 className="section-title mt-2">{title}</h2>
            {description && (
              <p className="mt-3 text-pretty leading-relaxed text-slate-400">{description}</p>
            )}
          </div>
        </Reveal>
        {children}
      </div>
    </section>
  );
}
