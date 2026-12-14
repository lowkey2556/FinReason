import { ERROR_TYPES, SYSTEM_IDS, type ErrorType, type SystemId } from "./types";

export interface SystemMeta {
  /** Plain-language name shown first. */
  name: string;
  /** Short name for tight spaces (heatmap headers, chart labels). */
  short: string;
  /** Code name, shown as small secondary text. */
  code: string;
  /** One-line technical description. */
  blurb: string;
  /** Model size, for the KPI card. */
  size: string;
  /** Base models are drawn dashed, trained models solid. */
  kind: "base" | "trained";
  color: string;
}

// Qwen2.5-7B has 7.6B parameters and Qwen2.5-1.5B has 1.5B: about 5x.
export const SYSTEM_META: Record<SystemId, SystemMeta> = {
  grpo_small: {
    name: "Small model, trained by trial and reward",
    short: "Trial & reward",
    code: "grpo_small",
    blurb: "Qwen2.5-1.5B-Instruct + LoRA SFT + GRPO",
    size: "1.5B parameters",
    kind: "trained",
    color: "var(--series-1)",
  },
  sft_small: {
    name: "Small model, taught with examples",
    short: "Taught w/ examples",
    code: "sft_small",
    blurb: "Qwen2.5-1.5B-Instruct + LoRA SFT",
    size: "1.5B parameters",
    kind: "trained",
    color: "var(--series-2)",
  },
  agent_small_mcp: {
    name: "Small model + calculator tool",
    short: "+ Calculator",
    code: "agent_small_mcp",
    blurb: "Qwen2.5-1.5B-Instruct calling an MCP calculator",
    size: "1.5B parameters + tool",
    kind: "base",
    color: "var(--series-3)",
  },
  grpo_small_int4: {
    name: "Trained model, compressed",
    short: "Compressed",
    code: "grpo_small_int4",
    blurb: "grpo_small served with 4-bit weights",
    size: "1.5B parameters, 4-bit",
    kind: "trained",
    color: "var(--series-4)",
  },
  grpo_small_fp16_serving: {
    name: "Trained model, full precision",
    short: "Full precision",
    code: "grpo_small_fp16",
    blurb: "grpo_small served with 16-bit weights",
    size: "1.5B parameters, 16-bit",
    kind: "trained",
    color: "var(--series-5)",
  },
  base_small: {
    name: "Small model (untrained)",
    short: "Small, untrained",
    code: "base_small",
    blurb: "Qwen2.5-1.5B-Instruct, no tuning",
    size: "1.5B parameters",
    kind: "base",
    color: "var(--series-6)",
  },
  base_large: {
    name: "Large model (5× bigger)",
    short: "Large (5×)",
    code: "base_large",
    blurb: "Qwen2.5-7B-Instruct, 4-bit",
    size: "7.6B parameters, 4-bit",
    kind: "base",
    color: "var(--series-7)",
  },
};

export type ErrorGroup = "Reasoning mistakes" | "Output problems";

/** Stack and legend order: reasoning mistakes (terracotta), then output problems (grey-green). */
export const ERROR_ORDER: readonly ErrorType[] = ERROR_TYPES;
export const ERROR_GROUPS: readonly ErrorGroup[] = ["Reasoning mistakes", "Output problems"];

export const ERROR_META: Record<
  ErrorType,
  { label: string; plain: string; group: ErrorGroup; color: string }
> = {
  wrong_extraction: {
    label: "Copied a number",
    plain: "Gave back a number from the question instead of calculating.",
    group: "Reasoning mistakes",
    color: "var(--err-1)",
  },
  wrong_formula_or_rule: {
    label: "Wrong formula or rule",
    plain: "Used the wrong formula, tax rate or threshold.",
    group: "Reasoning mistakes",
    color: "var(--err-2)",
  },
  arithmetic_slip: {
    label: "Arithmetic slip",
    plain: "Right method, small calculation mistake (within 2%, or off by a factor of 10).",
    group: "Reasoning mistakes",
    color: "var(--err-3)",
  },
  format_failure: {
    label: "Format failure",
    plain: "Worked on it but never wrote the final 'ANSWER: number' line.",
    group: "Output problems",
    color: "var(--err-4)",
  },
  refused_or_no_answer: {
    label: "Refused or no answer",
    plain: "Refused, or gave no number at all.",
    group: "Output problems",
    color: "var(--err-5)",
  },
};

export const CATEGORY_META: Record<string, { label: string; plain: string }> = {
  gst_computation: {
    label: "GST",
    plain:
      "Goods and Services Tax on a sale: how much tax, and how it splits between the state and the centre.",
  },
  tds: {
    label: "TDS",
    plain: "Tax a payer must hold back from a payment (rent, fees, commission) and pay to the government.",
  },
  income_tax: {
    label: "Income tax",
    plain: "Tax on a salary under India's old and new tax regimes, including rebates and the 4% cess.",
  },
  interest_emi: {
    label: "Loans & interest",
    plain: "Monthly loan payments (EMI), total interest paid, compound interest and savings plans.",
  },
  depreciation: {
    label: "Depreciation",
    plain: "How much value an asset such as a van or a machine loses each year, by accounting and tax rules.",
  },
  ratio_analysis: {
    label: "Financial ratios",
    plain: "Health checks read from a company's accounts, such as current ratio or return on equity.",
  },
  ind_as: {
    label: "Accounting standards",
    plain: "Indian accounting standards (Ind AS) for leases, revenue, inventory and loans.",
  },
  gstr_reconciliation: {
    label: "GST return checks",
    plain:
      "Matching GST returns against the books to find credit at risk, shortfalls and late-payment interest.",
  },
};

/** Kept for older call sites: category id -> short label. */
export const CATEGORY_LABELS: Record<string, string> = Object.fromEntries(
  Object.entries(CATEGORY_META).map(([k, v]) => [k, v.label]),
);

export { ERROR_TYPES, SYSTEM_IDS };
