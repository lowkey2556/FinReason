import { useId, useState } from "react";
import { GLOSSARY } from "../glossary";

/** Dotted-underline term with a tooltip on hover, focus or tap. */
export function Term({ k, children }: { k: string; children?: React.ReactNode }) {
  const g = GLOSSARY[k];
  const id = useId();
  const [open, setOpen] = useState(false);
  if (!g) return <>{children}</>;
  return (
    <span className="relative inline-block">
      <button
        type="button"
        aria-describedby={open ? id : undefined}
        className="cursor-help underline decoration-muted decoration-dotted underline-offset-4"
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onClick={() => setOpen((o) => !o)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      >
        {children ?? g.term}
      </button>
      {open && (
        <span
          id={id}
          role="tooltip"
          className="absolute top-full left-0 z-50 mt-1 block w-72 max-w-[80vw] rounded-[var(--radius-sm)] border border-line bg-card px-3 py-2 text-left text-xs leading-5 font-normal text-ink shadow-lg"
        >
          <span className="block font-medium">
            {g.term}
            {g.long && <span className="font-normal text-muted"> · {g.long}</span>}
          </span>
          {g.plain}
          {g.example && <span className="mt-1 block text-muted">e.g. {g.example}</span>}
        </span>
      )}
    </span>
  );
}
