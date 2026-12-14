import * as SelectPrimitive from "@radix-ui/react-select";
import { Check, ChevronDown } from "lucide-react";

export interface Option {
  value: string;
  label: string;
}

/** shadcn-style select built on Radix (keyboard and screen-reader accessible). */
export function Select({
  value,
  onChange,
  options,
  label,
}: {
  value: string;
  onChange: (v: string) => void;
  options: Option[];
  label: string;
}) {
  return (
    <SelectPrimitive.Root value={value} onValueChange={onChange}>
      <SelectPrimitive.Trigger
        aria-label={label}
        className="inline-flex h-8 min-w-[9rem] items-center justify-between gap-2 rounded-[var(--radius-sm)] border border-line bg-card px-3 text-[13px] text-ink hover:bg-sunken"
      >
        <span className="text-muted">{label}:</span>
        <SelectPrimitive.Value />
        <ChevronDown aria-hidden className="h-4 w-4 text-muted" />
      </SelectPrimitive.Trigger>
      <SelectPrimitive.Portal>
        <SelectPrimitive.Content
          position="popper"
          sideOffset={4}
          className="z-50 max-h-72 min-w-[10rem] overflow-hidden rounded-[var(--radius-md)] border border-line bg-card p-1 text-[13px] text-ink shadow-lg"
        >
          <SelectPrimitive.Viewport>
            {options.map((o) => (
              <SelectPrimitive.Item
                key={o.value}
                value={o.value}
                className="relative flex cursor-pointer select-none items-center rounded-[var(--radius-sm)] py-1.5 pr-8 pl-2 outline-none data-[highlighted]:bg-sunken"
              >
                <SelectPrimitive.ItemText>{o.label}</SelectPrimitive.ItemText>
                <SelectPrimitive.ItemIndicator className="absolute right-2">
                  <Check aria-hidden className="h-4 w-4" />
                </SelectPrimitive.ItemIndicator>
              </SelectPrimitive.Item>
            ))}
          </SelectPrimitive.Viewport>
        </SelectPrimitive.Content>
      </SelectPrimitive.Portal>
    </SelectPrimitive.Root>
  );
}
