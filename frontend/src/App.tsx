import { useState } from 'react'
import Dashboard from './components/Dashboard'
import HealthDashboard from './components/HealthDashboard'
import { ErrorBoundary } from './components/ErrorBoundary'

function App() {
  const [view, setView] = useState<'ops' | 'health'>('ops')

  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-slate-900 flex flex-col">
        <div className="flex justify-center p-4 bg-slate-900/50 backdrop-blur-sm border-b border-white/10 relative z-50">
          <div className="bg-slate-800 rounded-lg p-1 inline-flex">
            <button
              onClick={() => setView('ops')}
              className={`px-6 py-2 rounded-md text-sm font-medium transition-colors ${view === 'ops' ? 'bg-slate-700 text-white shadow' : 'text-slate-400 hover:text-white'}`}
            >
              Operations
            </button>
            <button
              onClick={() => setView('health')}
              className={`px-6 py-2 rounded-md text-sm font-medium transition-colors ${view === 'health' ? 'bg-slate-700 text-emerald-400 shadow' : 'text-slate-400 hover:text-emerald-400'}`}
            >
              System Health
            </button>
          </div>
        </div>
        <div className="flex-1 overflow-auto">
          {view === 'ops' ? <Dashboard /> : <HealthDashboard />}
        </div>
      </div>
    </ErrorBoundary>
  )
}

export default App
