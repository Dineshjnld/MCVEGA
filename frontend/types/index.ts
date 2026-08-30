export type Section = "dashboard" | "live" | "attacks" | "generate" | "simulate" | "defense" | "agentic" | "evaluate" | "intelligence";

export type Dashboard = {
  product: string;
  title: string;
  tagline: string;
  threat_level: string;
  attacks_generated: number;
  attacks_detected: number;
  fidelity_score: number | null;
  detection_f1: number;
  false_positive_rate: number;
  adaptation_gain: number | null;
  active_simulations: number;
  digital_twin: Record<string, number | string>;
  last_campaign: Campaign | null;
  data_label: string;
  evaluation: Evaluation;
  llm?: {
    enabled: boolean;
    demo_mode: boolean;
    generation: { provider: string; model: string; configured: boolean; mode: string; last_error?: string | null };
    evaluation: { provider: string; model: string; configured: boolean; mode: string; last_error?: string | null };
    independent_roles: boolean;
    cost_control: string;
  };
};

export type Campaign = {
  campaign_id: string;
  title: string;
  status: string;
  timeline: { step: number; label: string; status: string; evidence: Record<string, unknown> }[];
  evolution: { version: string; detection_rate: number; label: string }[];
  evaluation: Evaluation;
  initial_scenario?: any;
  mutated_scenario?: any;
};

export type EvaluationMetrics = { precision: number; recall: number; f1: number; roc_auc: number | null; pr_auc: number | null; false_positive_rate: number; false_negative_rate: number; confusion_matrix: number[][] };
export type Evaluation = {
  dataset_size: number;
  test_size?: number;
  baseline_rule: EvaluationMetrics;
  standard_ml: EvaluationMetrics;
  mcvega_adaptive: EvaluationMetrics;
  attacks?: Record<string, number>;
  fidelity?: { overall: number | null; scenarios: number; method: string };
  model: { name: string; feature_count: number; version: string; feature_importance?: { feature: string; importance: number }[] };
  data_label: string;
};
