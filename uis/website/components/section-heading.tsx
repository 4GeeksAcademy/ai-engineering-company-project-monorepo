import type { ReactNode } from "react";

interface SectionHeadingProps {
  eyebrow: ReactNode;
  title: ReactNode;
  intro: ReactNode;
  className?: string;
}

export function SectionHeading({ eyebrow, title, intro, className = "" }: SectionHeadingProps) {
  return (
    <div className={`section-heading ${className}`.trim()}>
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h2>{title}</h2>
      </div>
      <p>{intro}</p>
    </div>
  );
}
