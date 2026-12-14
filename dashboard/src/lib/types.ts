// Hand-written to match results/schema.json (schema_version 1.0) and the GRPO curves file.

export const SYSTEM_IDS = [
  "grpo_small",
  "sft_small",
  "agent_small_mcp",
  "grpo_small_int4",
  "grpo_small_fp16_serving",
  "base_small",
  "base_large",
] as const;
export type SystemId = (typeof SYSTEM_IDS)[number];

export const ERROR_TYPES = [
  "wrong_extraction",
  "wrong_formula_or_rule",
  "arithmetic_slip",
  "format_failure",
  "refused_or_no_answer",
] as const;
export type ErrorType = (typeof ERROR_TYPES)[number];

export interface GroupMetric {
  n: number;
  accuracy: number;
}

export interface Metrics {
  n: number;
  accuracy: number;
  format_valid_rate: number;
  by_category: Record<string, GroupMetric>;
  by_difficulty: Record<string, GroupMetric>;
  avg_output_tokens: number;
  latency_p50_s: number;
  latency_p95_s: number;
  wall_time_s?: number;
  throughput_qps?: number;
  cost_per_1k_usd: number;
  avg_tool_calls?: number;
  error_taxonomy: Record<string, number>;
  /** Bootstrap 95% CI for accuracy: [low, high]. */
  accuracy_ci95?: [number, number];
  ci_method?: string;
}

export interface ToolCall {
  name: string;
  arguments: Record<string, unknown>;
  result: string;
}

export interface Prediction {
  id: string;
  output: string;
  pred: number | null;
  correct: boolean;
  format_valid: boolean;
  error_type: string | null;
  output_tokens: number;
  latency_s: number;
  tool_calls?: ToolCall[];
}

export interface ResultsDoc {
  schema_version: "1.0";
  system: SystemId;
  is_smoke: boolean;
  label: string;
  model: string;
  adapter?: string | null;
  backend?: string;
  created_at: string;
  hardware: string;
  split: string;
  config?: Record<string, unknown>;
  pricing_assumption?: string;
  metrics: Metrics;
  predictions: Prediction[];
}

export interface CurveStep {
  step: number;
  reward: number;
  reward_std?: number;
  [key: string]: number | undefined;
}

export interface CurveProbe {
  step: number;
  val_accuracy: number;
  format_rate: number;
  answer_entropy: number;
  constant_answer_frac: number;
  samples: { id: string; completion: string; pred: number | null; gold: number; correct: boolean }[];
}

export interface CurvesDoc {
  schema_version: "1.0";
  system: "grpo_small";
  is_smoke: boolean;
  label: string;
  created_at: string;
  steps: CurveStep[];
  probes: CurveProbe[];
}

export interface Item {
  id: string;
  category: string;
  difficulty: "easy" | "med" | "hard";
  question: string;
  context: string;
  gold_answer: number;
  unit: string;
  tolerance: number;
  rule_version: string;
  source_url: string;
  template: string;
  solution?: string[];
  /** Worked solution generated from the template's own computation. */
  steps?: { text: string; value: number }[];
  split?: string;
}

export interface Manifest {
  results: string[];
  smoke: string[];
  dataset: string[];
}

/** What the dashboard shows for each system: a real run wins over a smoke run. */
export interface DashboardData {
  systems: Partial<Record<SystemId, ResultsDoc>>;
  curves: CurvesDoc | null;
  items: Item[];
}
