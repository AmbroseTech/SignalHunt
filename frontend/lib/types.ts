export interface UserProfile {
  username: string | null;
  bio: string;
  company: string;
  website: string;
  is_public: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  profile: UserProfile;
}

export interface ScoreDimension {
  score: number;
  weight: number;
  contribution: number;
  rationale: string;
}

export interface OpportunityScore {
  status: string;
  total_score: number | null;
  explanation: string;
  insufficient_data_reason: string | null;
  dimensions: Record<string, ScoreDimension>;
  weights: Record<string, number>;
}

export interface ProblemSummary {
  id: string;
  slug: string;
  title: string;
  description: string;
  industry: { id: string; slug: string; name: string } | null;
  category: { id: string; slug: string; name: string } | null;
  affected_segment: string;
  main_frustration: string;
  existing_workaround: string;
  mentioned_alternatives: string[];
  sentiment: string;
  severity_score: number;
  frequency_count: number;
  growth_rate: number;
  evidence_quality: number;
  confidence_score: number;
  willingness_to_pay_signal: string;
  competition_level: string;
  ai_analysis_status: string;
  is_sample_data: boolean;
  first_observed_at: string;
  last_observed_at: string;
  opportunity_score: OpportunityScore | null;
}

export interface EvidenceRecord {
  id?: string;
  source_name: string;
  source_url: string;
  excerpt: string;
  sentiment?: string;
  is_feature_request?: boolean;
  has_wtp_signal?: boolean;
  observed_at: string;
}

export interface OpportunityAnalysis {
  executive_summary: string;
  why_it_matters: string;
  who_experiences_it: string;
  inadequacy_of_existing?: string;
  current_workarounds?: string;
  potential_products: string[];
  smallest_viable_solution: string;
  differentiation?: string;
  monetization_hypotheses?: string[];
  validation_strategy: string[];
  risks: string[];
  generation_method?: string;
  model_name?: string | null;
  epistemic_notice: string;
}
