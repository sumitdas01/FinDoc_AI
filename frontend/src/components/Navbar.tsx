import React from 'react';
import { ShieldCheck, BarChart3, Layers, CircleDot } from 'lucide-react';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
  health: any;
}

export const Navbar: React.FC<NavbarProps> = ({ currentTab, setCurrentTab, health }) => {
  return (
    <header style={{
      background: 'var(--bg-surface)',
      borderBottom: '1px solid var(--border-subtle)',
      padding: '0 28px',
      height: '56px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      position: 'sticky',
      top: 0,
      zIndex: 100
    }}>
      {/* Brand & Identity */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '24px' }}>
        <div 
          onClick={() => setCurrentTab('dashboard')} 
          style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}
        >
          <div style={{
            width: '28px',
            height: '28px',
            borderRadius: '6px',
            background: 'var(--bg-subtle)',
            border: '1px solid var(--border-active)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--text-primary)'
          }}>
            <ShieldCheck size={16} />
          </div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '6px' }}>
            <span style={{ fontSize: '15px', fontWeight: 600, letterSpacing: '-0.02em', color: 'var(--text-primary)' }}>
              FinDoc
            </span>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 500 }}>
              Audit Intelligence
            </span>
          </div>
        </div>

        {/* Primary Views */}
        <nav style={{ display: 'flex', gap: '2px' }}>
          <button
            onClick={() => setCurrentTab('dashboard')}
            style={{
              padding: '6px 12px',
              borderRadius: '5px',
              fontSize: '13px',
              fontWeight: 500,
              background: currentTab === 'dashboard' ? 'var(--bg-subtle)' : 'transparent',
              color: currentTab === 'dashboard' ? 'var(--text-primary)' : 'var(--text-secondary)',
              border: currentTab === 'dashboard' ? '1px solid var(--border-subtle)' : '1px solid transparent',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.15s ease'
            }}
          >
            <Layers size={14} />
            Cases
          </button>
          <button
            onClick={() => setCurrentTab('benchmark')}
            style={{
              padding: '6px 12px',
              borderRadius: '5px',
              fontSize: '13px',
              fontWeight: 500,
              background: currentTab === 'benchmark' ? 'var(--bg-subtle)' : 'transparent',
              color: currentTab === 'benchmark' ? 'var(--text-primary)' : 'var(--text-secondary)',
              border: currentTab === 'benchmark' ? '1px solid var(--border-subtle)' : '1px solid transparent',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.15s ease'
            }}
          >
            <BarChart3 size={14} />
            Classifier Benchmark
          </button>
        </nav>
      </div>

      {/* Right Status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div className="badge badge-neutral" style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
          <CircleDot size={10} color={health?.status === 'online' ? '#10b981' : '#6b7280'} />
          <span>{health?.status === 'online' ? 'Engine Online' : 'Connecting...'}</span>
        </div>
        <div className="badge badge-neutral" style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
          <span>Provider:</span>
          <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>
            {health?.ai_providers?.default_classifier || 'mock-jev'}
          </span>
        </div>
      </div>
    </header>
  );
};
