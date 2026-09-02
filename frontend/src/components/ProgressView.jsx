import { useEffect, useRef, useState } from 'react'
import { api } from '../api/client'

const STEPS = [
  { key: 'resume', label: 'Resume loaded' },
  { key: 'contacts', label: 'Contacts fetched' },
  { key: 'research', label: 'Companies researched' },
  { key: 'emails', label: 'Emails generated' },
]

function Spinner() {
  return (
    <div className="animate-spin rounded-full h-5 w-5 border-2 border-blue-600 border-t-transparent shrink-0" />
  )
}

function StepIcon({ status }) {
  if (status === 'done' || status === 'skipped') {
    return <span className="text-green-500 text-lg leading-none shrink-0">✓</span>
  }
  if (status === 'running') return <Spinner />
  if (status === 'error') return <span className="text-red-500 text-lg leading-none shrink-0">✗</span>
  return <span className="text-gray-300 text-lg leading-none shrink-0">○</span>
}

export default function ProgressView({ runId, onComplete }) {
  const esRef = useRef(null)
  const completedRef = useRef(false)
  const [stepStates, setStepStates] = useState({
    resume: { status: 'done', message: 'Loaded from upload' },
    contacts: { status: 'waiting' },
    research: { status: 'waiting' },
    emails: { status: 'waiting' },
  })
  const [error, setError] = useState('')

  const updateStep = (key, patch) => {
    setStepStates(prev => ({ ...prev, [key]: { ...prev[key], ...patch } }))
  }

  // Call onComplete exactly once, fetching fresh email list from the API
  const finishOnce = () => {
    if (completedRef.current) return
    completedRef.current = true
    api.getEmails()
      .then(emails => setTimeout(() => onComplete(emails), 600))
      .catch(() => setTimeout(() => onComplete([]), 600))
  }

  useEffect(() => {
    if (!runId) return

    // Polling fallback: if SSE doesn't deliver complete, poll state every 2s
    const pollId = setInterval(() => {
      api.getState().then(s => {
        if (s?.status === 'complete') {
          setStepStates(prev => ({
            ...prev,
            contacts: { ...prev.contacts, status: 'done' },
            research: { ...prev.research, status: prev.research.status === 'waiting' ? 'skipped' : 'done' },
            emails: { ...prev.emails, status: 'done' },
          }))
          finishOnce()
        }
      }).catch(() => {})
    }, 2000)

    const es = api.streamRun(runId)
    esRef.current = es

    es.onmessage = (e) => {
      let event
      try { event = JSON.parse(e.data) } catch { return }

      if (event.done) { es.close(); return }

      const { step, status, done, total, message } = event

      if (step === 'contacts') {
        updateStep('contacts', { status, message, done, total })
      } else if (step === 'research') {
        updateStep('research', { status, message, done, total })
      } else if (step === 'emails') {
        updateStep('emails', { status, message, done, total })
      } else if (step === 'complete') {
        setStepStates(prev => ({
          ...prev,
          contacts: { ...prev.contacts, status: 'done' },
          research: { ...prev.research, status: prev.research.status === 'waiting' ? 'skipped' : 'done' },
          emails: { ...prev.emails, status: 'done', message },
        }))
        es.close()
        finishOnce()
      } else if (step === 'error') {
        setError(message || 'An error occurred')
        es.close()
      }
    }

    es.onerror = () => {
      es.close()
      // Don't show an error — the polling fallback will detect completion.
      // If SSE reconnected and got 404, this fires but the run may already be complete.
    }

    return () => {
      es.close()
      clearInterval(pollId)
    }
  }, [runId])

  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="bg-white border border-gray-200 rounded-xl p-8 w-full max-w-lg space-y-6">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Running pipeline…</h2>
          <p className="text-sm text-gray-500 mt-1">This may take a minute. All results are cached for free replays.</p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="space-y-4">
          {STEPS.map(step => {
            const state = stepStates[step.key] || { status: 'waiting' }
            const showProgress = (step.key === 'research' || step.key === 'emails') &&
              state.status === 'running' && state.total > 0

            return (
              <div key={step.key} className="flex items-start gap-3">
                <div className="mt-0.5">
                  <StepIcon status={state.status} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className={`text-sm font-medium ${
                      state.status === 'waiting' ? 'text-gray-400' :
                      state.status === 'error' ? 'text-red-600' : 'text-gray-900'
                    }`}>
                      {step.label}
                    </span>
                    {state.message && (
                      <span className="text-xs text-gray-500 shrink-0">{state.message}</span>
                    )}
                  </div>
                  {showProgress && (
                    <div className="mt-1.5">
                      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-blue-500 rounded-full transition-all duration-300"
                          style={{ width: `${Math.round((state.done / state.total) * 100)}%` }}
                        />
                      </div>
                      <span className="text-xs text-gray-400 mt-0.5 block">
                        {state.done} / {state.total}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
