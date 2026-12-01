export interface ClassificationResult {
  category: string;
  confidence: number;
  provider: string;
  model_version: string;
  latency_ms: number;
  cost_usd: number;
  probabilities: Record<string, number>;
  is_mock: boolean;
  details: Record<string, any>;
}

export interface DocumentResponse {
  id: string;
  case_id: string;
  tenant_id: string;
  filename: string;
  file_hash_sha256: string;
  mime_type: string;
  file_size_bytes: number;
  page_count: number;
  ingestion_status: string;
  failure_reason?: string;
  created_at: string;
  latest_classification?: ClassificationResult;
}

export interface CaseResponse {
  id: string;
  tenant_id: string;
  case_number: string;
  title: string;
  description?: string;
  status: string;
  created_by: string;
  created_at: string;
  updated_at: string;
  document_count: number;
  open_findings_count: number;
  total_discrepancy_amount: number;
}

export interface FindingResponse {
  id: string;
  case_id: string;
  rule_code: string;
  rule_name: string;
  rule_version: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'OPEN' | 'UNDER_REVIEW' | 'CONFIRMED' | 'DISMISSED' | 'RESOLVED';
  expected_value?: string;
  observed_value?: string;
  discrepancy_amount: number;
  currency: string;
  calculation_explanation: string;
  human_notes?: string;
  created_at: string;
}
