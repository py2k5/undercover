import type { ReactNode } from "react";

export type Fact = [label: string, value: ReactNode];

/** A list of labels, each with its value. */
export function Facts({ facts }: Readonly<{ facts: Fact[] }>) {
  return (
    <dl className="facts">
      {facts.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
