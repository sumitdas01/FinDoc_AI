import React, { useState, useEffect } from 'react';
import { CaseResponse, DocumentResponse, FindingResponse } from '../types';
import {
  fetchCase,
  fetchCaseDocuments,
  uploadDocument,
  extractCase,
  fetchExtractedData,
  reconcileCase,
  fetchCaseFindings,
  indexCaseDocuments,
  queryCaseDocuments,
  triggerInvestigation,
  fetchCaseReport,
  getReportPdfUrl,
  fetchReviewTasks,
  submitReviewDecision,
  fetchPolicyEvaluation
} from '../services/api';
import {
  ArrowLeft,
  Scale,
  FileSpreadsheet,
  Search,
  ShieldCheck,
  RefreshCw,
  Download,
  Upload,
  AlertTriangle,
  CheckCircle2,
  FileText,
  Check,
  X,
  AlertCircle,
  Database
} from 'lucide-react';

interface CaseWorkspaceProps {
  caseId: string;
  onBack: () => void;
}

type TabType = 'reconciliation' | 'documents' | 'evidence' | 'governance';

interface NoticeBanner {
  type: 'success' | 'error';
  text: string;
}

export const CaseWorkspace: React.FC<CaseWorkspaceProps> = ({ caseId, onBack }) => {
  const [activeTab, setActiveTab] = useState<TabType>('reconciliation');
  const [caseData, setCaseData] = useState<CaseResponse | null>(null);
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [findings, setFindings] = useState<FindingResponse[]>([]);
  const [extractedData, setExtractedData] = useState<any>(null);
  const [report, setReport] = useState<any>(null);
  const [reviewTasks, setReviewTasks] = useState<any[]>([]);
  const [policyData, setPolicyData] = useState<any>(null);

  // UI states
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState('mock-jev');
  const [notice, setNotice] = useState<NoticeBanner | null>(null);

  // RAG state
  const [searchQuery, setSearchQuery] = useState('');
  const [ragResult, setRagResult] = useState<any>(null);
  const [ragSearching, setRagSearching] = useState(false);
  const [indexing, setIndexing] = useState(false);

  // Review state
  const [rationale, setRationale] = useState('');

  const loadAllCaseData = async () => {
    setLoading(true);
    try {
      const [c, docs, fList, ext, rep, rTasks, pol] = await Promise.all([
        fetchCase(caseId),
        fetchCaseDocuments(caseId).catch(() => []),
        fetchCaseFindings(caseId).catch(() => []),
        fetchExtractedData(caseId).catch(() => null),
        fetchCaseReport(caseId).catch(() => null),
        fetchReviewTasks(caseId).catch(() => []),
        fetchPolicyEvaluation(caseId).catch(() => null)
      ]);
      setCaseData(c);
      setDocuments(docs);
      setFindings(fList);
      setExtractedData(ext);
      setReport(rep);
      setReviewTasks(rTasks);
      setPolicyData(pol);
    } catch (err: any) {
      setNotice({ type: 'error', text: `Failed to load case data: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllCaseData();
  }, [caseId]);

  // Actions
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];
    setUploading(true);
    setNotice(null);
    try {
      const res = await uploadDocument(caseId, file, selectedProvider);
      setNotice({ type: 'success', text: res.message || `Uploaded ${file.name} successfully.` });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Upload error: ${err.message}` });
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleRunReconciliation = async () => {
    setActionLoading('reconcile');
    setNotice(null);
    try {
      const res = await reconcileCase(caseId);
      setNotice({
        type: 'success',
        text: `Reconciliation complete: ${res.total_findings} finding(s) recorded across 10 audit rules.`
      });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Reconciliation error: ${err.message}` });
    } finally {
      setActionLoading(null);
    }
  };

  const handleRunExtraction = async () => {
    setActionLoading('extract');
    setNotice(null);
    try {
      const res = await extractCase(caseId);
      setNotice({
        type: 'success',
        text: `Structured extraction complete: processed ${res.processed_documents} document(s).`
      });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Extraction error: ${err.message}` });
    } finally {
      setActionLoading(null);
    }
  };

  const handleRunInvestigation = async () => {
    setActionLoading('investigate');
    setNotice(null);
    try {
      const res = await triggerInvestigation(caseId);
      setNotice({
        type: 'success',
        text: `LangGraph dossier generated (${res.steps_executed} workflow nodes executed, risk level: ${res.policy_risk_level}).`
      });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Investigation error: ${err.message}` });
    } finally {
      setActionLoading(null);
    }
  };

  const handleRunFullAudit = async () => {
    setActionLoading('fullAudit');
    setNotice(null);
    try {
      await extractCase(caseId);
      await reconcileCase(caseId);
      await indexCaseDocuments(caseId).catch(() => {});
      const invRes = await triggerInvestigation(caseId);
      setNotice({
        type: 'success',
        text: `End-to-end audit finished: ${invRes.findings_count} finding(s), ${invRes.citations_count} RAG citation(s), Risk=${invRes.policy_risk_level}.`
      });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Audit pipeline error: ${err.message}` });
    } finally {
      setActionLoading(null);
    }
  };

  const handleIndexDocuments = async () => {
    setIndexing(true);
    setNotice(null);
    try {
      const res = await indexCaseDocuments(caseId);
      setNotice({
        type: 'success',
        text: `Indexed ${res.indexed_documents} document(s) (${res.total_chunks_indexed} structure-aware chunks) into ChromaDB.`
      });
    } catch (err: any) {
      setNotice({ type: 'error', text: `Indexing failed: ${err.message}` });
    } finally {
      setIndexing(false);
    }
  };

  const handleRagSearch = async (queryText: string) => {
    if (!queryText.trim()) return;
    setRagSearching(true);
    setNotice(null);
    try {
      const res = await queryCaseDocuments(caseId, queryText.trim());
      setRagResult(res);
    } catch (err: any) {
      setNotice({ type: 'error', text: `RAG search failed: ${err.message}` });
    } finally {
      setRagSearching(false);
    }
  };

  const handleReviewDecision = async (taskId: string, decision: 'APPROVE' | 'REJECT' | 'ESCALATE') => {
    const finalRationale = rationale.trim() || (
      decision === 'APPROVE'
        ? 'Verified variance with supplier. Initiating Debit Note correction for billed excess.'
        : decision === 'REJECT'
        ? 'Rejected invoice due to unapproved rate escalation.'
        : 'Escalated to Head of Finance for formal vendor contract review.'
    );

    setActionLoading('decision');
    setNotice(null);
    try {
      await submitReviewDecision(caseId, taskId, decision, finalRationale);
      setRationale('');
      setNotice({ type: 'success', text: `Controller decision (${decision}) recorded to audit log.` });
      await loadAllCaseData();
    } catch (err: any) {
      setNotice({ type: 'error', text: `Decision submission failed: ${err.message}` });
    } finally {
      setActionLoading(null);
    }
  };

  if (loading && !caseData) {
    return (
      <div style={{ padding: '60px', textAlign: 'center', color: 'var(--text-secondary)' }}>
        Loading case workspace...
      </div>
    );
  }

  const totalDiscrepancy = findings.reduce((acc, f) => acc + (parseFloat(f.discrepancy_amount as any) || 0), 0);
  const hasDiscrepancy = totalDiscrepancy > 0;
  const isActionRunning = actionLoading !== null;
  const pendingTasks = reviewTasks.filter((t) => t.status === 'PENDING');

  const invoices = extractedData?.invoices || [];
  const purchaseOrders = extractedData?.purchase_orders || [];
  const contracts = extractedData?.contracts || [];
  const creditNotes = extractedData?.credit_notes || [];
  const provenanceFields = extractedData?.provenance_fields || [];

  return (
    <div style={{ padding: '24px 36px 60px 36px', maxWidth: '1360px', margin: '0 auto' }}>
      {/* Top Breadcrumb & Actions Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={onBack}
            className="btn-secondary"
            style={{ padding: '5px 10px', fontSize: '12px' }}
          >
            <ArrowLeft size={13} />
            Cases
          </button>
          <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>/</span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>
            {caseData?.case_number}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {report && (
            <a
              href={getReportPdfUrl(caseId)}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-secondary"
              style={{ textDecoration: 'none' }}
            >
              <Download size={13} />
              Export PDF Dossier
            </a>
          )}
          <button
            className="btn-primary"
            onClick={handleRunFullAudit}
            disabled={isActionRunning || documents.length === 0}
          >
            <RefreshCw size={13} className={actionLoading === 'fullAudit' ? 'animate-spin' : ''} />
            {actionLoading === 'fullAudit' ? 'Running End-to-End Audit...' : 'Run Full Audit'}
          </button>
        </div>
      </div>

      {/* Dismissible Inline Status Banner */}
      {notice && (
        <div style={{
          padding: '10px 14px',
          marginBottom: '18px',
          borderRadius: '6px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: '13px',
          background: notice.type === 'error' ? 'rgba(244, 63, 94, 0.1)' : 'rgba(16, 185, 129, 0.1)',
          border: `1px solid ${notice.type === 'error' ? 'rgba(244, 63, 94, 0.3)' : 'rgba(16, 185, 129, 0.3)'}`,
          color: notice.type === 'error' ? '#fda4af' : '#6ee7b7'
        }}>
          <span>{notice.text}</span>
          <button
            onClick={() => setNotice(null)}
            style={{ background: 'transparent', color: 'inherit', padding: '2px' }}
            aria-label="Dismiss message"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {/* Case Identity Header Card */}
      <div className="card" style={{ marginBottom: '24px', padding: '20px 24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
              <h1 style={{ fontSize: '18px', fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
                {caseData?.title}
              </h1>
              <span className={`badge ${
                caseData?.status === 'RECONCILED' ? 'badge-emerald' :
                hasDiscrepancy ? 'badge-rose' : 'badge-amber'
              }`}>
                {caseData?.status.replace(/_/g, ' ')}
              </span>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '13px', maxWidth: '800px', lineHeight: 1.5 }}>
              {caseData?.description || 'No description provided.'}
            </p>
          </div>

          <div style={{ textAlign: 'right' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>Lead Investigator</span>
            <span style={{ fontSize: '13px', fontWeight: 500, color: 'var(--text-primary)' }}>{caseData?.created_by}</span>
          </div>
        </div>

        {/* 4 Sleek KPI Metric Badges */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '12px',
          marginTop: '20px',
          paddingTop: '16px',
          borderTop: '1px solid var(--border-subtle)'
        }}>
          <div>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>
              Calculated Pre-Tax Variance
            </span>
            <span style={{ fontSize: '18px', fontWeight: 600, color: hasDiscrepancy ? '#fda4af' : 'var(--text-primary)' }}>
              ₹{totalDiscrepancy.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
            </span>
          </div>

          <div>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>
              Ingested Documents
            </span>
            <span style={{ fontSize: '18px', fontWeight: 600, color: 'var(--text-primary)' }}>
              {documents.length} {documents.length === 1 ? 'File' : 'Files'}
            </span>
          </div>

          <div>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>
              Reconciliation Rules
            </span>
            <span style={{ fontSize: '18px', fontWeight: 600, color: 'var(--text-primary)' }}>
              10 Evaluated ({findings.length} Flagged)
            </span>
          </div>

          <div>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>
              Governance Policy Gate
            </span>
            <span style={{ fontSize: '13px', fontWeight: 500, color: policyData?.approvalRequired ? '#fcd34d' : '#6ee7b7' }}>
              {policyData?.approvalRequired
                ? `Review Required (${policyData.requiredRole || 'CONTROLLER'})`
                : 'Auto-Approve Eligible'}
            </span>
          </div>
        </div>
      </div>

      {/* Segmented Workspace Tabs */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div className="tab-container">
          <button
            className={`tab-btn ${activeTab === 'reconciliation' ? 'active' : ''}`}
            onClick={() => setActiveTab('reconciliation')}
          >
            <Scale size={13} />
            Reconciliation & Ledger
            {findings.length > 0 && (
              <span className="badge badge-rose" style={{ padding: '1px 5px', fontSize: '10px' }}>
                {findings.length}
              </span>
            )}
          </button>
          <button
            className={`tab-btn ${activeTab === 'documents' ? 'active' : ''}`}
            onClick={() => setActiveTab('documents')}
          >
            <FileSpreadsheet size={13} />
            Documents & Extraction
            <span className="badge badge-neutral" style={{ padding: '1px 5px', fontSize: '10px' }}>
              {documents.length}
            </span>
          </button>
          <button
            className={`tab-btn ${activeTab === 'evidence' ? 'active' : ''}`}
            onClick={() => setActiveTab('evidence')}
          >
            <Search size={13} />
            Contract Evidence (RAG)
          </button>
          <button
            className={`tab-btn ${activeTab === 'governance' ? 'active' : ''}`}
            onClick={() => setActiveTab('governance')}
          >
            <ShieldCheck size={13} />
            Dossier & Sign-Off
            {pendingTasks.length > 0 && (
              <span className="badge badge-amber" style={{ padding: '1px 5px', fontSize: '10px' }}>
                {pendingTasks.length} Pending
              </span>
            )}
          </button>
        </div>
      </div>

      {/* TAB 1: RECONCILIATION & AUDIT LEDGER */}
      {activeTab === 'reconciliation' && (
        <div>
          {hasDiscrepancy ? (
            <div className="card" style={{
              marginBottom: '20px',
              borderColor: 'rgba(244, 63, 94, 0.3)',
              background: 'rgba(244, 63, 94, 0.04)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: '16px'
            }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <AlertTriangle size={15} color="#fda4af" />
                  <span style={{ fontSize: '13px', fontWeight: 600, color: '#fda4af' }}>
                    Billing Discrepancy Identified: ₹{totalDiscrepancy.toLocaleString('en-IN', { minimumFractionDigits: 2 })} Pre-Tax Impact
                  </span>
                </div>
                <p style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  Verified line-item rates against authorized purchase orders and contractual rate cards using Python's exact <code>Decimal</code> module. Zero LLM math involved.
                </p>
              </div>
              <button
                className="btn-secondary"
                onClick={handleRunReconciliation}
                disabled={isActionRunning}
              >
                <RefreshCw size={12} className={actionLoading === 'reconcile' ? 'animate-spin' : ''} />
                Re-Run Reconciler
              </button>
            </div>
          ) : (
            <div className="card" style={{
              marginBottom: '20px',
              borderColor: 'rgba(16, 185, 129, 0.3)',
              background: 'rgba(16, 185, 129, 0.04)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle2 size={15} color="#6ee7b7" />
                <span style={{ fontSize: '13px', fontWeight: 500, color: '#6ee7b7' }}>
                  {findings.length === 0
                    ? 'No reconciliation discrepancies recorded. Click Run Full Audit or Re-Run Reconciler to verify.'
                    : 'All deterministic monetary checks passed with zero variance.'}
                </span>
              </div>
              <button
                className="btn-secondary"
                onClick={handleRunReconciliation}
                disabled={isActionRunning}
              >
                <RefreshCw size={12} className={actionLoading === 'reconcile' ? 'animate-spin' : ''} />
                Re-Run Reconciler
              </button>
            </div>
          )}

          {/* Audit Findings Table */}
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{
              padding: '14px 20px',
              borderBottom: '1px solid var(--border-subtle)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: 'var(--bg-surface)'
            }}>
              <div>
                <h2 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  Deterministic Rule Findings
                </h2>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  Evaluated against PO, Master Agreement, and arithmetic ledger rules
                </span>
              </div>
            </div>

            {findings.length === 0 ? (
              <div style={{ padding: '36px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '13px' }}>
                No findings recorded yet. Click <strong>Run Full Audit</strong> to extract entities, run all 10 deterministic rules, and generate the investigation dossier.
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th style={{ width: '160px' }}>Rule Code</th>
                    <th style={{ width: '100px' }}>Severity</th>
                    <th>Rule Name & Deterministic Explanation</th>
                    <th style={{ width: '130px' }}>Expected</th>
                    <th style={{ width: '130px' }}>Observed</th>
                    <th style={{ width: '130px', textAlign: 'right' }}>Variance</th>
                  </tr>
                </thead>
                <tbody>
                  {findings.map((f) => (
                    <tr key={f.id}>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--text-secondary)' }}>
                        {f.rule_code}
                      </td>
                      <td>
                        <span className={`badge ${
                          f.severity === 'CRITICAL' || f.severity === 'HIGH' ? 'badge-rose' :
                          f.severity === 'MEDIUM' ? 'badge-amber' : 'badge-neutral'
                        }`}>
                          {f.severity}
                        </span>
                      </td>
                      <td>
                        <div style={{ fontWeight: 500, color: 'var(--text-primary)', marginBottom: '3px' }}>
                          {f.rule_name}
                        </div>
                        <div style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: 1.4 }}>
                          {f.calculation_explanation}
                        </div>
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--text-secondary)' }}>
                        {f.expected_value || '—'}
                      </td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '12px', color: 'var(--text-primary)', fontWeight: 500 }}>
                        {f.observed_value || '—'}
                      </td>
                      <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)', fontWeight: 600, color: f.discrepancy_amount > 0 ? '#fda4af' : 'var(--text-primary)' }}>
                        {f.discrepancy_amount > 0 ? `+₹${parseFloat(f.discrepancy_amount as any).toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : '₹0.00'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: DOCUMENTS & EXTRACTION */}
      {activeTab === 'documents' && (
        <div>
          {/* Upload Dropzone & Ingested Files */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '20px', marginBottom: '24px' }}>
            <div className="card">
              <h2 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '6px' }}>
                Ingest Financial Document
              </h2>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '16px' }}>
                PDF, PNG, JPG, or TXT invoices, purchase orders, or contracts. SHA-256 deduplicated.
              </p>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', marginBottom: '6px', color: 'var(--text-muted)' }}>
                  Classification Engine
                </label>
                <select
                  value={selectedProvider}
                  onChange={(e) => setSelectedProvider(e.target.value)}
                  className="form-input"
                  style={{ fontSize: '12px' }}
                >
                  <option value="mock-jev">Jev System One (Simulated Choice)</option>
                  <option value="rules">Deterministic Rules Baseline</option>
                  <option value="llm">LLM Structured Output Baseline</option>
                  <option value="jev">Production Jev API (BeatAPI Key)</option>
                </select>
              </div>

              {/* Relative container keeps file input strictly inside the dropzone */}
              <div style={{
                position: 'relative',
                border: '1px dashed var(--border-active)',
                borderRadius: '6px',
                padding: '24px 16px',
                textAlign: 'center',
                background: 'var(--bg-subtle)',
                cursor: 'pointer'
              }}>
                <Upload size={20} style={{ margin: '0 auto 8px auto', color: 'var(--text-muted)' }} />
                <div style={{ fontSize: '13px', fontWeight: 500, color: 'var(--text-primary)', marginBottom: '2px' }}>
                  {uploading ? 'Processing & Classifying...' : 'Select Document to Upload'}
                </div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  Max 25MB • PDF, PNG, JPG, TXT
                </div>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt"
                  onChange={handleFileUpload}
                  disabled={uploading}
                  style={{
                    position: 'absolute',
                    top: 0, left: 0, width: '100%', height: '100%',
                    opacity: 0,
                    cursor: 'pointer'
                  }}
                />
              </div>
            </div>

            {/* Ingested Files List */}
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <div style={{
                padding: '12px 16px',
                borderBottom: '1px solid var(--border-subtle)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <span style={{ fontSize: '13px', fontWeight: 600 }}>Ingested Files ({documents.length})</span>
                <button
                  className="btn-secondary"
                  onClick={handleRunExtraction}
                  disabled={isActionRunning || documents.length === 0}
                  style={{ padding: '4px 10px', fontSize: '11px' }}
                >
                  <RefreshCw size={11} className={actionLoading === 'extract' ? 'animate-spin' : ''} />
                  Extract Entities
                </button>
              </div>

              {documents.length === 0 ? (
                <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                  No documents uploaded for this case yet.
                </div>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Filename</th>
                      <th>Classified Category</th>
                      <th>Adapter</th>
                      <th>Pages</th>
                      <th>SHA-256</th>
                      <th style={{ textAlign: 'right' }}>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {documents.map((d) => (
                      <tr key={d.id}>
                        <td>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                            <FileText size={13} color="var(--text-muted)" />
                            <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{d.filename}</span>
                          </div>
                        </td>
                        <td>
                          <span className="badge badge-blue">
                            {d.latest_classification?.category || 'Unclassified'}
                          </span>
                        </td>
                        <td style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                          {d.latest_classification?.provider || '—'}
                          {d.latest_classification && (
                            <span style={{ color: 'var(--text-muted)', marginLeft: '4px' }}>
                              ({(d.latest_classification.confidence * 100).toFixed(0)}%)
                            </span>
                          )}
                        </td>
                        <td style={{ color: 'var(--text-secondary)' }}>{d.page_count}</td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--text-muted)' }}>
                          {d.file_hash_sha256 ? `${d.file_hash_sha256.slice(0, 10)}...` : '—'}
                        </td>
                        <td style={{ textAlign: 'right' }}>
                          <span className="badge badge-emerald">
                            {d.ingestion_status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>

          {/* Extracted Structured Entities */}
          <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: '20px' }}>
            <div style={{
              padding: '14px 20px',
              borderBottom: '1px solid var(--border-subtle)',
              background: 'var(--bg-surface)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}>
              <div>
                <h2 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  Structured Extraction Ledger (Exact Decimal)
                </h2>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  Normalized Invoices, Purchase Orders, Master Contracts, and Credit Notes
                </span>
              </div>
              <span className="badge badge-neutral">
                {provenanceFields.length} Provenance Records
              </span>
            </div>

            {invoices.length === 0 && purchaseOrders.length === 0 && contracts.length === 0 && creditNotes.length === 0 ? (
              <div style={{ padding: '36px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                No structured financial entities extracted yet. Click <strong>Extract Entities</strong> above.
              </div>
            ) : (
              <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
                {/* Invoices */}
                {invoices.map((inv: any) => (
                  <div key={inv.id}>
                    <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px' }}>
                      Supplier Invoice
                    </div>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(4, 1fr)',
                      gap: '12px',
                      padding: '14px',
                      background: 'var(--bg-subtle)',
                      borderRadius: '6px',
                      marginBottom: '12px'
                    }}>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>INVOICE NUMBER</span>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--text-primary)' }}>{inv.invoice_number}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>SUPPLIER NAME</span>
                        <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{inv.supplier_name}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>PO REFERENCE</span>
                        <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>{inv.po_reference || 'N/A'}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>TOTAL PAYABLE</span>
                        <span style={{ fontSize: '15px', fontWeight: 600, color: '#6ee7b7' }}>
                          ₹{inv.total_payable.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                        </span>
                      </div>
                    </div>

                    <table>
                      <thead>
                        <tr>
                          <th>Item Description</th>
                          <th>Invoiced Qty</th>
                          <th>Invoiced Unit Price</th>
                          <th style={{ textAlign: 'right' }}>Line Total</th>
                        </tr>
                      </thead>
                      <tbody>
                        {inv.line_items.map((li: any, idx: number) => (
                          <tr key={idx}>
                            <td style={{ fontWeight: 500 }}>{li.description}</td>
                            <td>{li.quantity}</td>
                            <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: '#fcd34d' }}>
                              ₹{li.unit_price.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                            </td>
                            <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)' }}>
                              ₹{li.line_total.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ))}

                {/* Purchase Orders */}
                {purchaseOrders.map((po: any) => (
                  <div key={po.id}>
                    <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px' }}>
                      Purchase Order Baseline
                    </div>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(4, 1fr)',
                      gap: '12px',
                      padding: '14px',
                      background: 'var(--bg-subtle)',
                      borderRadius: '6px',
                      marginBottom: '12px'
                    }}>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>PO NUMBER</span>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--text-primary)' }}>{po.po_number}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>SUPPLIER</span>
                        <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{po.supplier_name}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>DELIVERY TERMS</span>
                        <span style={{ color: 'var(--text-secondary)' }}>{po.delivery_terms || 'Standard'}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>AUTHORIZED TOTAL</span>
                        <span style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-primary)' }}>
                          ₹{po.total_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                        </span>
                      </div>
                    </div>

                    {po.line_items && po.line_items.length > 0 && (
                      <table>
                        <thead>
                          <tr>
                            <th>Authorized Item Description</th>
                            <th>Authorized Qty</th>
                            <th>Authorized Unit Price</th>
                            <th style={{ textAlign: 'right' }}>Authorized Line Total</th>
                          </tr>
                        </thead>
                        <tbody>
                          {po.line_items.map((li: any, idx: number) => (
                            <tr key={idx}>
                              <td style={{ fontWeight: 500 }}>{li.description}</td>
                              <td>{li.quantity}</td>
                              <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: '#6ee7b7' }}>
                                ₹{Number(li.unit_price).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                              </td>
                              <td style={{ textAlign: 'right', fontFamily: 'var(--font-mono)' }}>
                                ₹{Number(li.total).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    )}
                  </div>
                ))}

                {/* Master Contracts */}
                {contracts.map((cnt: any) => (
                  <div key={cnt.id}>
                    <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '8px' }}>
                      Master Contract & Agreed Rate Card
                    </div>
                    <div style={{
                      display: 'grid',
                      gridTemplateColumns: 'repeat(3, 1fr)',
                      gap: '12px',
                      padding: '14px',
                      background: 'var(--bg-subtle)',
                      borderRadius: '6px'
                    }}>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>CONTRACT ID</span>
                        <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--text-primary)' }}>{cnt.contract_number}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>PAYMENT TERMS</span>
                        <span style={{ color: 'var(--text-secondary)' }}>{cnt.payment_terms || 'Standard'}</span>
                      </div>
                      <div>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>CONTRACTED RATES</span>
                        <span style={{ fontFamily: 'var(--font-mono)', color: '#6ee7b7' }}>
                          {Object.entries(cnt.agreed_pricing || {}).length > 0
                            ? Object.entries(cnt.agreed_pricing).map(([k, v]: [string, any]) => `${k}: ₹${Number(v).toLocaleString('en-IN')}`).join(', ')
                            : 'See full clause text'}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}

                {/* Credit Notes */}
                {creditNotes.map((cn: any) => (
                  <div key={cn.id} style={{
                    padding: '12px 14px',
                    background: 'var(--bg-subtle)',
                    borderRadius: '6px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}>
                    <div>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>CREDIT NOTE</span>
                      <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{cn.credit_note_number}</span>
                      <span style={{ fontSize: '12px', color: 'var(--text-secondary)', marginLeft: '12px' }}>Ref Invoice: {cn.invoice_reference}</span>
                    </div>
                    <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: '#93c5fd' }}>
                      ₹{cn.amount_credited.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Provenance Fields Table */}
          {provenanceFields.length > 0 && (
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <div style={{ padding: '12px 20px', borderBottom: '1px solid var(--border-subtle)' }}>
                <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  Field-Level Provenance Trail
                </h3>
              </div>
              <table>
                <thead>
                  <tr>
                    <th>Field</th>
                    <th>Extracted Value</th>
                    <th>Page</th>
                    <th>Status</th>
                    <th>Supporting Source Excerpt</th>
                  </tr>
                </thead>
                <tbody>
                  {provenanceFields.slice(0, 12).map((pf: any) => (
                    <tr key={pf.id}>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--text-secondary)' }}>
                        {pf.field_name}
                      </td>
                      <td style={{ fontWeight: 500 }}>{pf.field_value}</td>
                      <td style={{ color: 'var(--text-muted)' }}>Pg {pf.page_number}</td>
                      <td>
                        <span className={`badge ${pf.validation_status === 'VALID' ? 'badge-emerald' : 'badge-amber'}`}>
                          {pf.validation_status}
                        </span>
                      </td>
                      <td style={{ fontSize: '12px', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                        {pf.supporting_text || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: SEMANTIC EVIDENCE (RAG) */}
      {activeTab === 'evidence' && (
        <div>
          {/* Query Bar */}
          <div className="card" style={{ marginBottom: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
              <div>
                <h2 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '4px' }}>
                  Semantic Evidence Retrieval
                </h2>
                <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  Query contractual clauses and order terms indexed in ChromaDB with strict tenant and case isolation.
                </p>
              </div>
              <button
                className="btn-secondary"
                onClick={handleIndexDocuments}
                disabled={indexing || documents.length === 0}
                style={{ fontSize: '12px' }}
              >
                <Database size={12} />
                {indexing ? 'Indexing...' : 'Re-Index Case Chunks'}
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleRagSearch(searchQuery);
              }}
              style={{ display: 'flex', gap: '8px', marginBottom: '14px' }}
            >
              <input
                type="text"
                placeholder="Ask a question (e.g. What unit price did the supplier contract specify?)..."
                className="form-input"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              <button
                type="submit"
                className="btn-primary"
                disabled={ragSearching || !searchQuery.trim()}
              >
                <Search size={13} />
                {ragSearching ? 'Searching...' : 'Search'}
              </button>
            </form>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Suggested queries:</span>
              {[
                'What unit price did the supplier contract specify?',
                'Does the invoice agree with the purchase order?',
                'Which clause defines the payment terms?'
              ].map((q, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => {
                    setSearchQuery(q);
                    handleRagSearch(q);
                  }}
                  style={{
                    padding: '3px 8px',
                    borderRadius: '4px',
                    fontSize: '11px',
                    color: 'var(--text-secondary)',
                    background: 'var(--bg-subtle)',
                    border: '1px solid var(--border-subtle)',
                    cursor: 'pointer'
                  }}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>

          {/* RAG Results Display */}
          {ragResult && (
            <div className="card" style={{ marginBottom: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  Grounded Evidence Response
                </span>
                <span className={`badge ${ragResult.has_evidence ? 'badge-emerald' : 'badge-amber'}`}>
                  {ragResult.has_evidence ? 'Grounded In Case Documents' : 'No Direct Evidence Found'}
                </span>
              </div>

              <div style={{
                padding: '14px',
                background: 'var(--bg-subtle)',
                borderRadius: '6px',
                fontSize: '13px',
                lineHeight: 1.6,
                color: 'var(--text-primary)',
                marginBottom: '16px'
              }}>
                {ragResult.answer}
              </div>

              {ragResult.citations && ragResult.citations.length > 0 && (
                <div>
                  <h3 style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '8px' }}>
                    Document Citations & Source Excerpts
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {ragResult.citations.map((c: any, idx: number) => (
                      <div
                        key={idx}
                        style={{
                          padding: '10px 14px',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '6px',
                          background: 'var(--bg-surface)'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                          <span style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                            Page {c.page_number} • {c.clause_reference || c.clause || 'Standard Terms'}
                          </span>
                          <span className="badge badge-neutral" style={{ fontSize: '10px' }}>
                            Similarity: {((c.relevance_score || 0) * 100).toFixed(1)}%
                          </span>
                        </div>
                        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', fontStyle: 'italic', margin: 0 }}>
                          "{c.excerpt}"
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 4: DOSSIER REPORT & CONTROLLER SIGN-OFF */}
      {activeTab === 'governance' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.7fr 1.3fr', gap: '20px' }}>
          {/* Left: Executive Investigation Dossier */}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <div>
                <h2 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>
                  Investigation Dossier & Report
                </h2>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  Synthesized by bounded 7-node LangGraph StateGraph
                </span>
              </div>
              <button
                className="btn-secondary"
                onClick={handleRunInvestigation}
                disabled={isActionRunning || documents.length === 0}
                style={{ padding: '4px 10px', fontSize: '11px' }}
              >
                <RefreshCw size={11} className={actionLoading === 'investigate' ? 'animate-spin' : ''} />
                Re-Generate Report
              </button>
            </div>

            {report ? (
              <div>
                <div style={{
                  padding: '12px 14px',
                  background: 'var(--bg-subtle)',
                  borderRadius: '6px',
                  borderLeft: `3px solid ${hasDiscrepancy ? 'var(--accent-rose)' : 'var(--accent-emerald)'}`,
                  marginBottom: '16px'
                }}>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '2px' }}>
                    Executive Summary
                  </div>
                  <div style={{ fontSize: '13px', lineHeight: 1.5, color: 'var(--text-primary)', whiteSpace: 'pre-line' }}>
                    {report.executive_summary || report.report_data?.executive_summary || 'Audit completed.'}
                  </div>
                </div>

                <div style={{
                  maxHeight: '420px',
                  overflowY: 'auto',
                  fontSize: '12px',
                  lineHeight: 1.6,
                  color: 'var(--text-secondary)',
                  whiteSpace: 'pre-line',
                  padding: '12px',
                  background: 'var(--bg-page)',
                  borderRadius: '6px',
                  border: '1px solid var(--border-subtle)',
                  fontFamily: 'var(--font-mono)'
                }}>
                  {report.report_data?.markdown || 'Audit report markdown ready.'}
                </div>
              </div>
            ) : (
              <div style={{ padding: '36px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                No investigation report generated yet. Click <strong>Run Full Audit</strong> or <strong>Re-Generate Report</strong>.
              </div>
            )}
          </div>

          {/* Right: Controller Review Queue & Policy */}
          <div className="card">
            <h2 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '6px' }}>
              Controller Review & Sign-Off
            </h2>
            <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '14px' }}>
              Delegation-of-authority policy gates enforced before external payment release.
            </p>

            {/* Policy Badge */}
            {policyData && (
              <div style={{
                padding: '10px 12px',
                borderRadius: '6px',
                background: 'var(--bg-subtle)',
                border: '1px solid var(--border-subtle)',
                marginBottom: '16px'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {policyData.service_origin || 'Policy Engine'}
                  </span>
                  <span className="badge badge-purple">{policyData.requiredRole || 'FINANCIAL_CONTROLLER'}</span>
                </div>
                <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  {policyData.policyNotes?.[0] || 'Variance exceeds auto-approval ceiling; manual sign-off required.'}
                </div>
              </div>
            )}

            {/* Review Tasks List & Decision Controls */}
            {reviewTasks.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', marginBottom: '6px', color: 'var(--text-muted)' }}>
                    Controller Audit Note / Rationale
                  </label>
                  <textarea
                    rows={2}
                    placeholder="Enter rationale (e.g. Verified with supplier; issuing Debit Note for billed excess)..."
                    className="form-input"
                    value={rationale}
                    onChange={(e) => setRationale(e.target.value)}
                    style={{ fontSize: '12px', resize: 'none' }}
                  />
                </div>

                {reviewTasks.map((task, index) => (
                  <div
                    key={task.id}
                    style={{
                      padding: '12px',
                      borderRadius: '6px',
                      border: '1px solid var(--border-subtle)',
                      background: 'var(--bg-subtle)'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-primary)' }}>
                        Review Task #{index + 1}
                      </span>
                      <span className={`badge ${
                        task.status === 'APPROVED' ? 'badge-emerald' :
                        task.status === 'REJECTED' ? 'badge-rose' :
                        task.status === 'ESCALATED' ? 'badge-purple' : 'badge-amber'
                      }`}>
                        {task.status}
                      </span>
                    </div>

                    {task.decision_rationale && (
                      <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '10px', fontStyle: 'italic' }}>
                        "{task.decision_rationale}"
                      </div>
                    )}

                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                      <button
                        className="btn-success"
                        style={{ padding: '5px 10px', fontSize: '11px', flex: 1, justifyContent: 'center' }}
                        onClick={() => handleReviewDecision(task.id, 'APPROVE')}
                        disabled={isActionRunning}
                      >
                        <Check size={12} />
                        Approve
                      </button>
                      <button
                        className="btn-danger"
                        style={{ padding: '5px 10px', fontSize: '11px', flex: 1, justifyContent: 'center' }}
                        onClick={() => handleReviewDecision(task.id, 'REJECT')}
                        disabled={isActionRunning}
                      >
                        <X size={12} />
                        Reject
                      </button>
                      <button
                        className="btn-secondary"
                        style={{ padding: '5px 10px', fontSize: '11px', flex: 1, justifyContent: 'center' }}
                        onClick={() => handleReviewDecision(task.id, 'ESCALATE')}
                        disabled={isActionRunning}
                      >
                        <AlertCircle size={12} />
                        Escalate
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px' }}>
                No active review tasks pending. Run Full Audit to evaluate policy gates.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
