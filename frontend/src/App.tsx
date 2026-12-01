import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { Dashboard } from './pages/Dashboard';
import { CaseWorkspace } from './pages/CaseWorkspace';
import { EvaluationDashboard } from './pages/EvaluationDashboard';
import { fetchHealth, fetchCases } from './services/api';
import { CaseResponse } from './types';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<'dashboard' | 'benchmark'>('dashboard');
  const [activeCaseId, setActiveCaseId] = useState<string | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [cases, setCases] = useState<CaseResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    try {
      const [h, c] = await Promise.all([
        fetchHealth().catch(() => ({ status: 'offline' })),
        fetchCases().catch(() => [])
      ]);
      setHealth(h);
      setCases(c);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-page)' }}>
      <Navbar
        currentTab={currentTab}
        setCurrentTab={(tab: string) => {
          setCurrentTab(tab as any);
          if (tab === 'dashboard') {
            setActiveCaseId(null);
          }
        }}
        health={health}
      />

      <main>
        {currentTab === 'benchmark' ? (
          <EvaluationDashboard />
        ) : activeCaseId ? (
          <CaseWorkspace
            caseId={activeCaseId}
            onBack={() => {
              setActiveCaseId(null);
              loadData();
            }}
          />
        ) : (
          <Dashboard
            cases={cases}
            onSelectCase={(id) => setActiveCaseId(id)}
            onRefreshCases={loadData}
          />
        )}
      </main>
    </div>
  );
};

export default App;
