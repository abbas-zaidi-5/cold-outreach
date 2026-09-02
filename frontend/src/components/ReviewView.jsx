import { useState, useEffect, useRef } from 'react'
import { api } from '../api/client'

const ROLE_BADGE = {
  CEO:     'bg-purple-100 text-purple-700',
  CTO:     'bg-blue-100 text-blue-700',
  HR:      'bg-green-100 text-green-700',
  General: 'bg-gray-100 text-gray-600',
}

function RoleBadge({ role }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${ROLE_BADGE[role] || ROLE_BADGE.General}`}>
      {role}
    </span>
  )
}

function StatusIcon({ status }) {
  if (status === 'approved' || status === 'sent') return <span className="text-green-500 font-bold">✓</span>
  if (status === 'skipped') return <span className="text-red-400">✗</span>
  return <span className="text-blue-400">●</span>
}

function EmailDetail({ email, onUpdate, onApprove, onSkip, onUnskip }) {
  const [subject, setSubject] = useState(email.subject)
  const [body, setBody] = useState(email.body)
  const [saveStatus, setSaveStatus] = useState('saved') // saved|saving
  const [hookOpen, setHookOpen] = useState(true)
  const textareaRef = useRef(null)

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px'
    }
  }, [body])

  // Debounced auto-save
  useEffect(() => {
    if (subject === email.subject && body === email.body) return
    setSaveStatus('saving')
    const timer = setTimeout(async () => {
      try {
        const updated = await api.updateEmail(email.id, { subject, body })
        onUpdate(updated)
      } finally {
        setSaveStatus('saved')
      }
    }, 800)
    return () => clearTimeout(timer)
  }, [subject, body])

  const location = [email.city, email.state_loc, email.country].filter(Boolean).join(', ')

  return (
    <div className="p-6 space-y-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="text-xl font-semibold text-gray-900">{email.full_name}</h2>
            <RoleBadge role={email.role_type} />
          </div>
          <p className="text-sm text-gray-500 mt-1">
            {[email.title, email.company_name, location].filter(Boolean).join(' · ')}
          </p>
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            {email.company_employee_count && (
              <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                ~{email.company_employee_count.toLocaleString()} employees
              </span>
            )}
            {email.company_industry && (
              <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                {email.company_industry}
              </span>
            )}
            {email.linkedin_url && (
              <a
                href={email.linkedin_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-blue-600 hover:underline"
              >
                LinkedIn ↗
              </a>
            )}
          </div>
        </div>
      </div>

      {/* Research hook */}
      {email.research_hook && (
        <div className="border border-gray-200 rounded-lg overflow-hidden">
          <button
            onClick={() => setHookOpen(o => !o)}
            className="w-full flex items-center justify-between px-4 py-2.5 bg-gray-50 text-left"
          >
            <span className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Company research</span>
            <span className="text-gray-400 text-sm">{hookOpen ? '▲' : '▼'}</span>
          </button>
          {hookOpen && (
            <p className="px-4 py-3 text-sm text-gray-600 italic bg-white">
              {email.research_hook}
            </p>
          )}
        </div>
      )}

      {/* Email editor */}
      <div className="border border-gray-200 rounded-lg overflow-hidden">
        <div className="flex items-center justify-between px-4 py-2 bg-gray-50 border-b border-gray-200">
          <span className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Email draft</span>
          <span className={`text-xs transition-colors ${saveStatus === 'saving' ? 'text-amber-500' : 'text-green-600'}`}>
            {saveStatus === 'saving' ? 'Saving…' : '✓ Saved'}
          </span>
        </div>
        <div className="p-4 space-y-3">
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Subject</label>
            <input
              value={subject}
              onChange={e => setSubject(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Body</label>
            <textarea
              ref={textareaRef}
              value={body}
              onChange={e => setBody(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none min-h-[200px] leading-relaxed"
            />
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-3 pt-1">
        {email.status === 'approved' || email.status === 'sent' ? (
          <>
            <span className="flex items-center gap-1.5 px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium">
              ✓ Approved
            </span>
            <button
              onClick={onSkip}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-sm font-medium transition-colors"
            >
              Skip
            </button>
          </>
        ) : email.status === 'skipped' ? (
          <>
            <span className="flex items-center gap-1.5 px-4 py-2 bg-gray-200 text-gray-600 rounded-lg text-sm font-medium">
              Skipped
            </span>
            <button
              onClick={onUnskip}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-sm font-medium transition-colors"
            >
              Undo
            </button>
            <button
              onClick={onApprove}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
            >
              Approve ✓
            </button>
          </>
        ) : (
          <>
            <button
              onClick={onSkip}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg text-sm font-medium transition-colors"
            >
              Skip
            </button>
            <button
              onClick={onApprove}
              className="px-5 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
            >
              Approve ✓
            </button>
          </>
        )}
        <span className="ml-auto text-xs text-gray-400">
          {email.email}
        </span>
      </div>
    </div>
  )
}

const FILTERS = ['All', 'CEO', 'CTO', 'HR', 'General']

export default function ReviewView({ emails, setEmails, onSent, onNewRun, onHistory }) {
  const [localEmails, setLocalEmails] = useState(emails)
  const [selectedId, setSelectedId] = useState(null)
  const [filter, setFilter] = useState('All')
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  // Sync parent
  useEffect(() => { setEmails(localEmails) }, [localEmails])

  // Select first email on load
  useEffect(() => {
    if (localEmails.length > 0 && !selectedId) {
      setSelectedId(localEmails[0].id)
    }
  }, [])

  const filtered = filter === 'All'
    ? localEmails
    : localEmails.filter(e => e.role_type === filter)

  const selectedEmail = localEmails.find(e => e.id === selectedId)

  const updateEmail = (updated) => {
    setLocalEmails(prev => prev.map(e => e.id === updated.id ? updated : e))
  }

  const advanceToNext = (currentId) => {
    const pending = filtered.filter(e => e.id !== currentId && e.status === 'pending')
    if (pending.length > 0) setSelectedId(pending[0].id)
  }

  const handleApprove = async (id) => {
    const updated = await api.approveEmail(id)
    updateEmail(updated)
    advanceToNext(id)
  }

  const handleSkip = async (id) => {
    const updated = await api.skipEmail(id)
    updateEmail(updated)
    advanceToNext(id)
  }

  const handleUnskip = async (id) => {
    const updated = await api.unskipEmail(id)
    updateEmail(updated)
  }

  const handleSend = async () => {
    const approvedCount = localEmails.filter(e => e.status === 'approved').length
    if (!window.confirm(`Send ${approvedCount} approved email${approvedCount !== 1 ? 's' : ''} via SendGrid?`)) return
    setSending(true)
    setSendError('')
    try {
      const data = await api.sendEmails()
      data.results.forEach(r => {
        if (r.sent) {
          setLocalEmails(prev => prev.map(e => e.id === r.id ? { ...e, status: 'sent' } : e))
        }
      })
      onSent()
    } catch (err) {
      setSendError(err.message)
    } finally {
      setSending(false)
    }
  }

  const approvedCount = localEmails.filter(e => e.status === 'approved' || e.status === 'sent').length
  const skippedCount = localEmails.filter(e => e.status === 'skipped').length
  const pendingCount = localEmails.filter(e => e.status === 'pending').length

  return (
    <div className="flex-1 flex min-h-0">
      {/* Left panel */}
      <div className="w-72 shrink-0 border-r border-gray-200 bg-white flex flex-col min-h-0">
        {/* Header */}
        <div className="px-4 pt-4 pb-2 shrink-0">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-gray-900">Emails</h2>
            <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
              {localEmails.length}
            </span>
          </div>
          {/* Filter tabs */}
          <div className="flex gap-1 flex-wrap">
            {FILTERS.map(f => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`px-2.5 py-1 text-xs rounded-md transition-colors ${
                  filter === f
                    ? 'bg-blue-600 text-white'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        {/* Contact list */}
        <div className="flex-1 overflow-y-auto">
          {filtered.length === 0 ? (
            <p className="text-xs text-gray-400 text-center py-8">No contacts for this filter</p>
          ) : (
            filtered.map(email => (
              <button
                key={email.id}
                onClick={() => setSelectedId(email.id)}
                className={`w-full text-left px-4 py-3 border-b border-gray-100 transition-colors ${
                  selectedId === email.id ? 'bg-blue-50' : 'hover:bg-gray-50'
                }`}
              >
                <div className="flex items-center gap-2">
                  <StatusIcon status={email.status} />
                  <span className="text-sm font-medium text-gray-900 truncate flex-1">
                    {email.full_name}
                  </span>
                  <RoleBadge role={email.role_type} />
                </div>
                <p className="text-xs text-gray-500 mt-0.5 pl-5 truncate">{email.company_name}</p>
              </button>
            ))
          )}
        </div>

        {/* Bottom bar */}
        <div className="shrink-0 border-t border-gray-200 p-3 space-y-2">
          <p className="text-xs text-gray-500 text-center">
            <span className="text-green-600 font-medium">{approvedCount} approved</span>
            {' · '}
            <span className="text-red-400">{skippedCount} skipped</span>
            {' · '}
            <span className="text-gray-400">{pendingCount} pending</span>
          </p>
          {sendError && (
            <p className="text-xs text-red-600 text-center">{sendError}</p>
          )}
          <button
            onClick={handleSend}
            disabled={approvedCount === 0 || sending}
            className="w-full py-2 px-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-200 disabled:text-gray-400 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
          >
            {sending ? 'Sending…' : `Send ${approvedCount} email${approvedCount !== 1 ? 's' : ''}`}
          </button>
          <div className="flex gap-2">
            <button
              onClick={() => api.exportEmails()}
              className="flex-1 py-1.5 text-xs text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Export JSON
            </button>
            <button
              onClick={onNewRun}
              className="flex-1 py-1.5 text-xs text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
            >
              New Run
            </button>
          </div>
        </div>
      </div>

      {/* Right panel */}
      <div className="flex-1 overflow-y-auto bg-gray-50">
        {selectedEmail ? (
          <EmailDetail
            key={selectedEmail.id}
            email={selectedEmail}
            onUpdate={updateEmail}
            onApprove={() => handleApprove(selectedEmail.id)}
            onSkip={() => handleSkip(selectedEmail.id)}
            onUnskip={() => handleUnskip(selectedEmail.id)}
          />
        ) : (
          <div className="h-full flex items-center justify-center">
            <p className="text-gray-400 text-sm">← Select an email to review</p>
          </div>
        )}
      </div>
    </div>
  )
}
