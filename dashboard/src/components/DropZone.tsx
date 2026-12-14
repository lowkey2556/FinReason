import { Upload } from "lucide-react";
import { useRef, useState } from "react";
import { cn } from "../lib/cn";

/** Accepts results or curves JSON files by drag-and-drop or file picker. */
export function DropZone({ onFiles }: { onFiles: (files: File[]) => void }) {
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const take = (list: FileList | null) => {
    const files = Array.from(list ?? []).filter((f) => f.name.endsWith(".json"));
    if (files.length) onFiles(files);
  };
  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setOver(false);
        take(e.dataTransfer.files);
      }}
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-lg)] border border-dashed px-5 py-4 transition-colors",
        over ? "border-brand bg-brand-tint" : "border-line bg-card",
      )}
    >
      <div className="flex items-center gap-3">
        <Upload aria-hidden className="h-5 w-5 text-muted" />
        <div>
          <p className="text-sm font-medium text-ink">Drop results JSON files here</p>
          <p className="text-[12px] text-muted">
            Any file matching results/schema.json, or grpo_curves.json. Real runs replace smoke runs for the
            same system.
          </p>
        </div>
      </div>
      <button
        type="button"
        onClick={() => input.current?.click()}
        className="h-8 rounded-[var(--radius-sm)] border border-line px-3 text-[13px] text-ink hover:bg-sunken"
      >
        Choose files
      </button>
      <input
        ref={input}
        type="file"
        accept="application/json,.json"
        multiple
        className="sr-only"
        aria-label="Choose results JSON files"
        onChange={(e) => take(e.target.files)}
      />
    </div>
  );
}
