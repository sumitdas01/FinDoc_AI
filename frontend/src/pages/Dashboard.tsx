import React, { useState } from 'react';
import { CaseResponse } from '../types';
import { createCase } from '../services/api';
import { Plus, ArrowRight, FolderPlus, FileText, CheckCircle2, AlertTriangle, Layers } from 'lucide-react';

interface DashboardProps {
  cases: CaseResponse[];
  onSelectCase: (caseId: string) => void;
  onRefreshCases: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ cases, onSelectCase, onRefreshCases }) => {
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [searchFilter, setSearchFilter] = useState('');

  const totalDiscrepancies = cases.reduce((acc, c) => acc + (c.total_discrepancy_amount || 0), 0);
  const totalDocuments = cases.reduce((acc, c) => acc + (c.document_count || 0), 0);
  const openCasesCount = cases.filter(c => c.status === 'OPEN' || c.status === 'UNDER_INVESTIGATION').length;
  const openFindingsCount = cases.reduce((acc, c) => acc + (c.open_findings_count || 0), 0);

  const filteredCases = cases.filter(c => 
    c.title.toLowerCase().includes(searchFilter.toLowerCase()) ||
    c.case_number.toLowerCase().includes(searchFilter.toLowerCase()) ||
    (c.description && c.description.toLowerCase().includes(searchFilter.toLowerCase()))
  );

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setIsSubmitting(true);
    setFormError(null);
    try {
      await createCase({ title: newTitle, description: newDesc });
      setNewTitle('');
      setNewDesc('');
      setShowCreateModal(false);
      onRefreshCases();
    } catch (err: any) {
      setFormError(err.message || 'Unable to create case.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={{ padding: '32px 36px', maxWidth: '1360px', margin: '0 auto' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '28px' }}>
        <div>
          <h1 style={{ fontSize: '20px', fontWeight: 600, letterSpacing: '-0.02em', color: 'var(--text-primary)', marginBottom: '4px' }}>
            Audit & Reconciliation Cases
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
            Automated accounts payable audit, cross-document verification, and contractual rate card reconciliation.
          </p>
        </div>
        <button className="btn-primary" onClick={() => setShowCreateModal(true)}>
          <Plus size={14} />
          New Case
        </button>
      </div>

      {/* KPI Stat Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '28px' }}>
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <span style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Active Audits</span>
            <Layers size={14} color="var(--text-muted)" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            {cases.length}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            {openCasesCount} pending review
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <span style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Ingested Documents</span>
            <FileText size={14} color="var(--text-muted)" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            {totalDocuments}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            Invoices, POs & Agreements
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <span style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Total Variance Identified</span>
            <AlertTriangle size={14} color="var(--accent-rose)" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 600, color: totalDiscrepancies > 0 ? '#fda4af' : 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            ₹{totalDiscrepancies.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            Pure Decimal calculation
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <span style={{ fontSize: '12px', fontWeight: 500, color: 'var(--text-secondary)' }}>Open Discrepancy Findings</span>
            <CheckCircle2 size={14} color="var(--accent-emerald)" />
          </div>
          <div style={{ fontSize: '24px', fontWeight: 600, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
            {openFindingsCount}
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
            Across 10 deterministic rules
          </div>
        </div>
      </div>

      {/* Main Table Card */}
      <div className="card" style={{ padding: '0', overflow: 'hidden' }}>
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-subtle)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--bg-surface)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)' }}>Audit Cases</span>
            <span className="badge badge-neutral">{filteredCases.length}</span>
          </div>
          <div style={{ width: '280px' }}>
            <input
              type="text"
              placeholder="Filter cases by title, ID or supplier..."
              className="form-input"
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              style={{ fontSize: '12px', padding: '6px 10px' }}
            />
          </div>
        </div>

        {filteredCases.length === 0 ? (
          <div style={{ padding: '48px 24px', textAlign: 'center', color: 'var(--text-muted)' }}>
            <FolderPlus size={32} style={{ margin: '0 auto 12px auto', opacity: 0.4 }} />
            <div style={{ fontSize: '14px', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: '4px' }}>
              No audit cases found
            </div>
            <div style={{ fontSize: '12px' }}>
              Click <strong>New Case</strong> above or seed demo data to populate audit cases.
            </div>
          </div>
        ) : (
          <table>
            <thead>
              <tr>
                <th style={{ width: '130px' }}>Case Ref</th>
                <th>Title & Audit Scope</th>
                <th style={{ width: '120px' }}>Status</th>
                <th style={{ width: '100px' }}>Files</th>
                <th style={{ width: '150px' }}>Discrepancy</th>
                <th style={{ width: '120px' }}>Created</th>
                <th style={{ width: '100px', textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredCases.map((c) => (
                <tr 
                  key={c.id} 
                  onClick={() => onSelectCase(c.id)}
                  style={{ cursor: 'pointer' }}
                >
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 500, fontSize: '12px', color: 'var(--text-secondary)' }}>
                    {c.case_number}
                  </td>
                  <td>
                    <div style={{ fontWeight: 500, color: 'var(--text-primary)', marginBottom: '2px' }}>{c.title}</div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', maxWidth: '480px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {c.description || 'No description provided'}
                    </div>
                  </td>
                  <td>
                    <span className={`badge ${
                      c.status === 'RECONCILED' ? 'badge-emerald' : 
                      c.status === 'UNDER_INVESTIGATION' ? 'badge-amber' : 
                      c.status === 'DISCREPANCY_DETECTED' ? 'badge-rose' : 'badge-neutral'
                    }`}>
                      {c.status.replace(/_/g, ' ')}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>
                    {c.document_count} {c.document_count === 1 ? 'doc' : 'docs'}
                  </td>
                  <td style={{ fontWeight: 500, color: (c.total_discrepancy_amount || 0) > 0 ? '#fda4af' : 'var(--text-muted)' }}>
                    {(c.total_discrepancy_amount || 0) > 0 
                      ? `₹${(c.total_discrepancy_amount || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}` 
                      : '₹0.00'}
                  </td>
                  <td style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
                    {new Date(c.created_at).toLocaleDateString()}
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <span 
                      style={{ 
                        fontSize: '12px', 
                        color: 'var(--text-secondary)',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        padding: '4px 8px',
                        borderRadius: '4px',
                        background: 'var(--bg-subtle)'
                      }}
                    >
                      Open <ArrowRight size={12} />
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Clean Minimal Modal */}
      {showCreateModal && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0, 0, 0, 0.7)',
          backdropFilter: 'blur(2px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '16px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '480px', padding: '24px' }}>
            <h2 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '4px' }}>
              Create Audit Case
            </h2>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '20px' }}>
              Initiate a multi-document financial investigation for accounts payable review.
            </p>

            <form onSubmit={handleCreateCase}>
              {formError && (
                <div style={{
                  padding: '8px 12px',
                  marginBottom: '14px',
                  borderRadius: '6px',
                  background: 'rgba(244, 63, 94, 0.1)',
                  border: '1px solid rgba(244, 63, 94, 0.25)',
                  color: '#fda4af',
                  fontSize: '12px'
                }}>
                  {formError}
                </div>
              )}
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: '6px', color: 'var(--text-secondary)' }}>
                  Case Title
                </label>
                <input
                  type="text"
                  placeholder="e.g. Supplier Q3 Invoicing Reconciliation"
                  className="form-input"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  required
                />
              </div>

              <div style={{ marginBottom: '24px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 500, marginBottom: '6px', color: 'var(--text-secondary)' }}>
                  Scope & Objective
                </label>
                <textarea
                  rows={3}
                  placeholder="Cross-reference Purchase Order pricing with supplier invoice line items and master contract rate card..."
                  className="form-input"
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  style={{ resize: 'none' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setShowCreateModal(false)}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Creating...' : 'Create Case'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
