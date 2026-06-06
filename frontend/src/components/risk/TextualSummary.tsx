import * as React from "react";

export function TextualSummary({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-lg border bg-muted/40 p-4 text-sm leading-relaxed text-foreground/90">
      <p>{children}</p>
    </div>
  );
}
