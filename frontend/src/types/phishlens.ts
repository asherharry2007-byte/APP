export interface RiskSignal {
  modality: string;
  severity: "high" | "medium" | "low";
  detail: string;
}

export interface EngineVerdict {
  name: string;
  category: string;
  status: "clean" | "suspicious" | "malicious" | "unrated";
  detail: string;
}

export interface DetectionSummary {
  flagged_malicious: number;
  flagged_suspicious: number;
  flagged_total: number;
  clean_count: number;
  total_engines: number;
}

export interface ScreenshotAnalysis {
  screenshot_valid: boolean;
  ocr_text: string;
  ocr_body_text?: string;
  ocr_lines?: string[];
  copyright_text?: string;
  address_bar_urls: string[];
  body_urls: string[];
  qr_urls: string[];
  urgency_hits: string[];
  credential_hits: string[];
  banking_ui_detected: boolean;
  has_copyright_footer: boolean;
  layout_metrics: {
    resolution?: string;
    edge_density?: number;
    whitespace_ratio?: number;
    dark_ratio?: number;
    text_coverage?: number;
    text_blocks?: number;
    has_top_header_or_bar?: boolean;
    has_footer_content?: boolean;
  };
  ui_risk_score: number;
  reasons: string[];
}

export interface ScanResult {
  verdict: "LEGITIMATE" | "SUSPICIOUS" | "PHISHING" | "NEEDS_URL";
  risk_score: number;
  risk_probability: number;
  fusion_mode: "full_multimodal" | "url_fallback" | "dom_only" | "screenshot_only";
  auto_url_source?: string | null;
  active_modalities: string[];
  detection_summary?: DetectionSummary;
  engines?: EngineVerdict[];
  modality_scores: {
    heuristic_baseline: number | null;
    url_model: number | null;
    dom_model: number | null;
    multimodal_joint: number | null;
    screenshot_ui: number | null;
  };
  brand_analysis: {
    claimed_organization: string | null;
    official_domains?: string[];
    resolution_source?: string | null;
    tranco_rank?: number | null;
    brand_verified_official: boolean;
    brand_spoof_detected: boolean;
  };
  screenshot_analysis: ScreenshotAnalysis | null;
  visual_diff?: {
    live_capture_available?: boolean;
    visual_similarity?: number | null;
    phash_distance?: number | null;
    color_similarity?: number | null;
    text_overlap?: number | null;
    mismatch_detected?: boolean;
    mismatch_reason?: string | null;
  } | null;
  live_fetch: {
    dom_available: boolean;
    final_url: string | null;
    status_code: number | null;
    redirect_count: number;
    redirect_chain: string[];
    dns_ips?: string[];
    page_title: string | null;
    error: string | null;
    rdap?: {
      rdap_available: boolean;
      registration_date?: string | null;
      domain_age_days?: number | null;
      registrar?: string | null;
    };
    tls: {
      tls_available: boolean;
      tls_valid: boolean;
      issuer?: string | null;
      subject_cn?: string | null;
      days_remaining?: number | null;
      san_count?: number;
      protocol?: string | null;
      error?: string | null;
    };
  };
  explanations: {
    risk_signals: RiskSignal[];
    safety_signals: string[];
  };
  features: {
    url: Record<string, number> | null;
    dom: Record<string, number> | null;
  };
}

export interface MetricEntry {
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  roc_auc: number;
  fpr: number;
  confusion_matrix: {
    tn: number;
    fp: number;
    fn: number;
    tp: number;
  };
}

export interface BenchmarkReport {
  generated_at: string;
  training_seconds: number;
  datasets: {
    track_a_multi_source: {
      sources: string[];
      total_unique_urls: number;
      train_size: number;
      test_size: number;
      split_strategy: string;
    };
    track_b_phiusiil_ablation: {
      source: string;
      total_rows: number;
      train_size: number;
      test_size: number;
      excluded_leakage_columns: string[];
      split_strategy: string;
    };
    live_openphish: {
      source: string;
      unseen_urls_tested: number;
      phishlens_url_recall: number;
      heuristic_recall: number;
    };
    real_deep_legitimate_check: {
      urls_tested: number;
      false_positive_rate: number;
      per_url_probs: Array<{ url: string; phish_prob: number }>;
    };
  };
  track_a_results: Record<string, MetricEntry>;
  track_b_results: Record<string, MetricEntry>;
  top_multimodal_features: Array<{ feature: string; importance: number }>;
}

export interface SampleCases {
  legitimate: Array<{ label: string; url: string }>;
  phishing_openphish: Array<{ label: string; url: string }>;
}
