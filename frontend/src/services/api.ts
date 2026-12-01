import { CaseResponse, DocumentResponse, ClassificationResult } from '../types';
const rawEnvBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
const normalizedBase =
  rawEnvBase && !rawEnvBase.startsWith('http://') && !rawEnvBase.startsWith('https://') && !rawEnvBase.startsWith('/')
    ? `https://${rawEnvBase}`
    : rawEnvBase;
const API_BASE = `${normalizedBase}/api/v1`;

export async function fetchHealth(): Promise<any> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.statusText}`);
  return res.json();
}

export async function fetchCases(): Promise<CaseResponse[]> {
  const res = await fetch(`${API_BASE}/cases`);
  if (!res.ok) throw new Error(`Failed to load cases: ${res.statusText}`);
  return res.json();
}

export async function fetchCase(caseId: string): Promise<CaseResponse> {
  const res = await fetch(`${API_BASE}/cases/${caseId}`);
  if (!res.ok) throw new Error(`Failed to load case: ${res.statusText}`);
  return res.json();
}

export async function createCase(data: { title: string; description: string; tenant_id?: string }): Promise<CaseResponse> {
  const res = await fetch(`${API_BASE}/cases`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      tenant_id: data.tenant_id || 'default-tenant-1',
      title: data.title,
      description: data.description,
      created_by: 'lead_analyst@findoc.local'
    })
  });
  if (!res.ok) throw new Error(`Failed to create case: ${res.statusText}`);
  return res.json();
}

export async function fetchCaseDocuments(caseId: string): Promise<DocumentResponse[]> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/documents`);
  if (!res.ok) throw new Error(`Failed to load documents: ${res.statusText}`);
  return res.json();
}

export async function uploadDocument(caseId: string, file: File, provider: string = 'mock-jev'): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  
  const res = await fetch(`${API_BASE}/cases/${caseId}/documents?classifier_provider=${provider}`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Upload failed');
  }
  return res.json();
}

export async function classifyCase(caseId: string, provider: string): Promise<ClassificationResult[]> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/classify?provider=${provider}`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Classification failed: ${res.statusText}`);
  return res.json();
}

export async function extractCase(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/extract`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Extraction failed: ${res.statusText}`);
  return res.json();
}

export async function fetchExtractedData(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/extracted`);
  if (!res.ok) throw new Error(`Failed to load extracted data: ${res.statusText}`);
  return res.json();
}

export async function fetchBenchmarkData(): Promise<any> {
  const res = await fetch(`${API_BASE}/evaluations/latest`);
  if (!res.ok) throw new Error(`Failed to load benchmark: ${res.statusText}`);
  return res.json();
}

export async function runBenchmark(): Promise<any> {
  const res = await fetch(`${API_BASE}/evaluations/run`);
  if (!res.ok) throw new Error(`Failed to run benchmark: ${res.statusText}`);
  return res.json();
}

export async function reconcileCase(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/reconcile`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Reconciliation failed: ${res.statusText}`);
  return res.json();
}

export async function fetchCaseFindings(caseId: string): Promise<any[]> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/findings`);
  if (!res.ok) throw new Error(`Failed to load findings: ${res.statusText}`);
  return res.json();
}

export async function indexCaseDocuments(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/index`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Indexing failed: ${res.statusText}`);
  return res.json();
}

export async function queryCaseDocuments(caseId: string, query: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query })
  });
  if (!res.ok) throw new Error(`Query failed: ${res.statusText}`);
  return res.json();
}

export async function triggerInvestigation(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/investigate`, {
    method: 'POST'
  });
  if (!res.ok) throw new Error(`Investigation failed: ${res.statusText}`);
  return res.json();
}

export async function fetchCaseReport(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/report`);
  if (!res.ok) throw new Error(`Failed to load report: ${res.statusText}`);
  return res.json();
}

export function getReportPdfUrl(caseId: string): string {
  return `${API_BASE}/cases/${caseId}/report/pdf`;
}

export async function fetchReviewTasks(caseId: string): Promise<any[]> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/review-tasks`);
  if (!res.ok) throw new Error(`Failed to load review tasks: ${res.statusText}`);
  return res.json();
}

export async function submitReviewDecision(caseId: string, taskId: string, decision: string, rationale: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/review-tasks/${taskId}/decision`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, rationale })
  });
  if (!res.ok) throw new Error(`Failed to submit review: ${res.statusText}`);
  return res.json();
}

export async function fetchPolicyEvaluation(caseId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/cases/${caseId}/policy/evaluate`);
  if (!res.ok) throw new Error(`Policy evaluation failed: ${res.statusText}`);
  return res.json();
}

