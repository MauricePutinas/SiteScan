export interface AuditCreated {
  id: string;
  slug: string;
  status: string;
  cached: boolean;
}

export interface AuditStatus {
  id: string;
  slug: string;
  status: string;
  stage_message: string;
  progress: number;
  error: string | null;
}

export interface Check {
  key: string;
  label_de: string;
  passed: boolean;
  severity: "high" | "medium" | "low";
  impact_points: number;
  category: "performance" | "mobile" | "conversion" | "trust";
  evidence: string | null;
  fix_hint: string | null;
  overlay_box: { x: number; y: number; w: number; h: number } | null;
}

export interface LossLine {
  key: string;
  label: string;
  value: string;
  source: string | null;
}

export interface Loss {
  eur_low: number;
  eur_mid: number;
  eur_high: number;
  currency: string;
  benchmark_version: string;
  visitors_month: number;
  avg_order_value: number;
  current_cvr: number;
  achievable_cvr: number;
  uplift_cvr: number;
  band_pct: number;
  breakdown: LossLine[];
  disclaimer: string;
}

export interface Report {
  id: string;
  slug: string;
  input_url: string;
  normalized_url: string;
  domain: string;
  status: string;
  scoring_version: string;
  created_at: string;
  total_score: number;
  grade: string;
  subscores: Record<string, number>;
  checks: Check[];
  psi_available: boolean;
  screenshot_url: string | null;
  screenshot_width: number;
  screenshot_height: number;
  loss: Loss;
  headline: string;
  share_url: string;
}

export interface Methodik {
  version: string;
  assumptions: Record<string, number>;
  sources: {
    key: string;
    claim: string;
    source: string;
    url: string;
    retrieved: string;
  }[];
}
