import React, { useState, useEffect } from 'react';
import { fetchBenchmarkData, runBenchmark } from '../services/api';
import { RefreshCw, BarChart2, ShieldCheck, Zap, Info } from 'lucide-react';

export const EvaluationDashboard: React.FC = () => {
  const [benchmark, setBenchmark] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [activeStrategy, setActiveStrategy] = useState<'jev' | 'rules_baseline' | 'llm_baseline'>('jev');

  const loadBenchmark = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await fetchBenchmarkData();
      setBenchmark(data);
    } catch (err: any) {
      setErrorMsg(err.message || 'Unable to load benchmark results.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadBenchmark();
  }, []);

  const handleRunSuite = async () => {
    setRunning(true);
    setErrorMsg(null);
    try {
      const fresh = await runBenchmark();
      setBenchmark(fresh);
    } catch (err: any) {
      setErrorMsg(err.message || 'Benchmark execution failed.');
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return (
      <div style={{ padding: '60px', textAlign: 'center', color: 'var(--text-secondary)' }}>
        Loading evaluation benchmark data...
      </div>
    );
  }

  const { comparison_summary = [], strategies = {}, dataset_size = 0 } = benchmark || {};
  const currentStrategyData = strategies[activeStrategy];

  return (
    <div style={{ padding: '32px 36px', maxWidth: '1360px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '28px' }}>
        <div>
          <h1 style={{ fontSize: '20px', fontWeight: 600, letterSpacing: '-0.02em', color: 'var(--text-primary)', marginBottom: '4px' }}>
            Classifier Evaluation & Benchmark
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
            Empirical comparison of Jev System One vs Generative LLM Structured Output vs Deterministic Rules across {dataset_size} balanced financial documents.
          </p>
        </div>
        <button className="btn-primary" onClick={handleRunSuite} disabled={running}>
          <RefreshCw size={14} className={running ? 'animate-spin' : ''} />
          {running ? 'Running Suite...' : 'Run Benchmark'}
        </button>
      </div>

      {/* Model Comparison Cards */}
      {errorMsg && (
        <div style={{
          padding: '10px 14px',
          marginBottom: '20px',
          borderRadius: '6px',
          background: 'rgba(244, 63, 94, 0.1)',
          border: '1px solid rgba(244, 63, 94, 0.25)',
          color: '#fda4af',
          fontSize: '13px'
        }}>
          {errorMsg}
        </div>
      )}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '28px' }}>
        {comparison_summary.map((item: any) => {
          const isJev = item.strategy.toLowerCase().includes('jev');
          return (
            <div 
              key={item.strategy} 
              className="card"
              style={{
                borderColor: isJev ? 'var(--border-active)' : 'var(--border-subtle)',
                background: isJev ? 'var(--bg-subtle)' : 'var(--bg-surface)'
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  {item.strategy}
                </span>
                {isJev && <span className="badge badge-emerald">Primary Model</span>}
              </div>

              <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '16px' }}>
                <span style={{ fontSize: '28px', fontWeight: 700, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}>
                  {item.accuracy}
                </span>
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>overall accuracy</span>
              </div>

              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '8px',
                paddingTop: '12px',
                borderTop: '1px solid var(--border-subtle)'
              }}>
                <div>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>Macro F1</span>
                  <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>{item.macro_f1}</span>
                </div>
                <div>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>P95 Latency</span>
                  <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>{item.p95_latency}</span>
                </div>
                <div>
                  <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '2px' }}>Cost / Doc</span>
                  <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>{item.cost_per_doc}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Per-Class Performance Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: '28px' }}>
        <div style={{
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-subtle)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--bg-surface)'
        }}>
          <div>
            <h2 style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-primary)', marginBottom: '2px' }}>
              Category Breakdown & Precision-Recall Matrix
            </h2>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Inspecting performance across individual financial document classes
            </div>
          </div>

          <div className="tab-container">
            <button
              className={`tab-btn ${activeStrategy === 'jev' ? 'active' : ''}`}
              onClick={() => setActiveStrategy('jev')}
            >
              Jev System One
            </button>
            <button
              className={`tab-btn ${activeStrategy === 'rules_baseline' ? 'active' : ''}`}
              onClick={() => setActiveStrategy('rules_baseline')}
            >
              Rules Baseline
            </button>
            <button
              className={`tab-btn ${activeStrategy === 'llm_baseline' ? 'active' : ''}`}
              onClick={() => setActiveStrategy('llm_baseline')}
            >
              LLM Baseline
            </button>
          </div>
        </div>

        {currentStrategyData?.per_class_metrics ? (
          <table>
            <thead>
              <tr>
                <th>Document Classification Category</th>
                <th style={{ width: '140px' }}>Precision</th>
                <th style={{ width: '140px' }}>Recall</th>
                <th style={{ width: '140px' }}>F1 Score</th>
                <th style={{ width: '140px' }}>Test Samples</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(currentStrategyData.per_class_metrics).map(([cat, m]: [string, any]) => (
                <tr key={cat}>
                  <td style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{cat}</td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>{(m.precision * 100).toFixed(1)}%</td>
                  <td style={{ fontFamily: 'var(--font-mono)' }}>{(m.recall * 100).toFixed(1)}%</td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: m.f1 >= 0.8 ? '#6ee7b7' : 'inherit' }}>
                    {m.f1.toFixed(3)}
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{m.support} docs</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
            No category metrics recorded for this strategy.
          </div>
        )}
      </div>

      {/* Architectural Explanations */}
      <div className="card" style={{ background: 'var(--bg-subtle)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
          <Info size={16} color="var(--accent-blue)" />
          <h3 style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-primary)' }}>
            Why Jev Outperforms Autoregressive LLMs on Document Classification
          </h3>
        </div>
        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
          Standard LLMs decode sequentially (generating tokens one-by-one). In classification, this introduces high latency (300-900ms), schema validation drift, and token pricing overhead. Jev's <code>Choice</code> primitive executes a single forward-pass decision scoring over candidate labels, providing direct probability distributions in &lt;30ms with deterministic taxonomy enforcement and zero markdown formatting errors.
        </p>
      </div>
    </div>
  );
};
