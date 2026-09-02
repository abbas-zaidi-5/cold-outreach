import { useState, useEffect } from 'react'
import SetupView from './components/SetupView'
import ProgressView from './components/ProgressView'
import ReviewView from './components/ReviewView'
import DoneView from './components/DoneView'
import HistoryView from './components/HistoryView'
import { api } from './api/client'

export default function App() {
  const [view, setView] = useState('loading')
  const [runId, setRunId] = useState(null)
  const [emails, setEmails] = useState([])

  useEffect(() => {
    api.getState().then(state => {
      if (state && Array.isArray(state.emails) && state.emails.length > 0) {
        setEmails(state.emails)
        setRunId(state.run_id)
        setView('review')
      } else {
        setView('setup')
      }
    })
  }, [])

  const handleNewRun = async () => {
    await api.clearState()
    setEmails([])
    setRunId(null)
    setView('setup')
  }

  if (view === 'loading') {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-2 border-blue-600 border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Nav */}
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between shrink-0">
        <h1 className="text-lg font-semibold text-gray-900">Cold Outreach</h1>
        {view === 'history' ? (
          <button
            onClick={() => setView(emails.length > 0 ? 'review' : 'setup')}
            className="text-sm text-gray-600 hover:text-gray-900 transition-colors"
          >
            ← Back
          </button>
        ) : (
          <button
            onClick={() => setView('history')}
            className="text-sm text-gray-600 hover:text-gray-900 transition-colors"
          >
            History
          </button>
        )}
      </header>

      {/* Content */}
      <div className="flex-1 flex flex-col min-h-0">
        {view === 'setup' && (
          <SetupView
            onRunStarted={(id) => { setRunId(id); setView('progress') }}
          />
        )}
        {view === 'progress' && (
          <ProgressView
            runId={runId}
            onComplete={(newEmails) => { setEmails(newEmails); setView('review') }}
          />
        )}
        {view === 'review' && (
          <ReviewView
            emails={emails}
            setEmails={setEmails}
            onSent={() => setView('done')}
            onNewRun={handleNewRun}
            onHistory={() => setView('history')}
          />
        )}
        {view === 'done' && (
          <DoneView
            emails={emails}
            onNewRun={handleNewRun}
            onHistory={() => setView('history')}
          />
        )}
        {view === 'history' && (
          <HistoryView
            onBack={() => setView(emails.length > 0 ? 'review' : 'setup')}
          />
        )}
      </div>
    </div>
  )
}
