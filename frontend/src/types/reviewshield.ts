export interface ShapContribution {
  word: string;
  contribution: number;
}

export interface ReviewPredictResult {
  prediction: "Genuine" | "Deceptive";
  confidence: number;
  ai_probability: number;
  author_type: "AI-Prompted" | "Human-Written";
  language: string;
  original_review: string;
  translated_review: string;
  translation_applied: boolean;
  probabilities: {
    genuine: number;
    deceptive: number;
  };
}

export interface ReviewExplainResult extends ReviewPredictResult {
  explanations: {
    towards_deceptive: ShapContribution[];
    towards_genuine: ShapContribution[];
  };
}

export interface ScanHistoryItem {
  id: number;
  product_name: string;
  product_url: string;
  total_reviews: number;
  genuine: number;
  deceptive: number;
  recommendation: string;
  scanned_at: string;
}

export interface StoredReviewItem {
  id: number;
  scan_id: number;
  review_text: string;
  reviewer_name: string;
  reviewer_id: string;
  review_date: string;
  prediction: string;
  confidence: number;
}

export interface ScanDetailResult {
  product: ScanHistoryItem;
  reviews: StoredReviewItem[];
}

export interface PhishLensCompactSummary {
  verdict: string | null;
  risk_score: number | null;
  fusion_mode: string | null;
  tranco_rank: number | null;
  brand_spoof_detected: boolean | null;
  engines: Array<{
    name: string;
    category: string;
    status: string;
    detail: string;
  }>;
}

export interface PageIntelligenceResult {
  current_price: string;
  phishing: {
    status: string;
    risk_level: "Safe" | "Low" | "Caution" | "Phishing Risk";
    risk_score: number;
    domain: string;
    reasons: string[];
    phishlens?: PhishLensCompactSummary | null;
  };
  recommendations: Array<{
    store: string;
    domain: string;
    url: string;
    tag: string;
  }>;
  insights: {
    displayed_rating: number | null;
    adjusted_rating: number;
    genuine_ratio_pct: number;
    pros: string[];
    cons: string[];
    burst_detected: boolean;
    burst_note: string;
  };
}

export interface CollusionNode {
  id: string;
  label: string;
  type: "product" | "reviewer";
  suspicious: boolean;
  degree: number;
  x: number;
  y: number;
}

export interface CollusionEdge {
  source: string;
  target: string;
  prediction: string;
  review_date: string;
  snippet: string;
}

export interface BridgeReviewer {
  reviewer_key: string;
  reviewer_name: string;
  product_count: number;
  products: string[];
}

export interface CollusionGraphResult {
  nodes: CollusionNode[];
  edges: CollusionEdge[];
  bridge_reviewers: BridgeReviewer[];
  similarity_links: number;
  total_products: number;
  total_reviewers: number;
}

export interface ReviewModelDiagnostics {
  architecture: string;
  dataset: string;
  metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number;
  };
  confusion_matrix: {
    true_genuine: number;
    false_deceptive: number;
    false_genuine: number;
    true_deceptive: number;
  };
  top_deceptive_features: Array<{ feature: string; weight: number }>;
  top_genuine_features: Array<{ feature: string; weight: number }>;
}
