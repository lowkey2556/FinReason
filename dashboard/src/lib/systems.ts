import { ERROR_TYPES, SYSTEM_IDS, type ErrorType, type SystemId } from "./types";

export const SYSTEM_META: Record<SystemId, { label: string; blurb: string; color: string }> = {
  base_small: { label: "base_small", blurb: "Qwen2.5-1.5B-Instruct, no tuning", color: "var(--series-1)" },
  base_large: { label: "base_large", blurb: "Qwen2.5-7B-Instruct, 4-bit", color: "var(--series-2)" },
  sft_small: { label: "sft_small", blurb: "1.5B + LoRA SFT", color: "var(--series-3)" },
  grpo_small: { label: "grpo_small", blurb: "1.5B + SFT + GRPO", color: "var(--series-4)" },
  agent_small_mcp: {
    label: "agent_small_mcp",
    blurb: "1.5B + MCP calculator tools",
    color: "var(--series-5)",
  },
  grpo_small_int4: { label: "grpo_small_int4", blurb: "GRPO model, 4-bit serving", color: "var(--series-6)" },
  grpo_small_fp16_serving: {
    label: "grpo_small_fp16",
    blurb: "GRPO model, fp16 serving",
    color: "var(--series-7)",
  },
};

export const ERROR_META: Record<ErrorType, { label: string; color: string }> = {
  wrong_extraction: { label: "Wrong extraction", color: "var(--err-1)" },
  wrong_formula_or_rule: { label: "Wrong formula / rule", color: "var(--err-2)" },
  arithmetic_slip: { label: "Arithmetic slip", color: "var(--err-3)" },
  format_failure: { label: "Format failure", color: "var(--err-4)" },
  refused_or_no_answer: { label: "Refused / no answer", color: "var(--err-5)" },
};

export const CATEGORY_LABELS: Record<string, string> = {
  gst_computation: "GST computation",
  tds: "TDS",
  income_tax: "Income tax",
  interest_emi: "Interest / EMI",
  depreciation: "Depreciation",
  ratio_analysis: "Ratio analysis",
  ind_as: "Ind AS",
  gstr_reconciliation: "GSTR reconciliation",
};

export { ERROR_TYPES, SYSTEM_IDS };
