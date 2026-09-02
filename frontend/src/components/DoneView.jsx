import { api } from '../api/client'

export default function DoneView({ emails, onNewRun, onHistory }) {
  const sent = emails.filter(e => e.status === 'sent').length
  const approved = emails.filter(e => e.status === 'approved').length
  const skipped = emails.filter(e => e.status === 'skipped').length

  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="bg-white border border-gray-200 rounded-xl p-10 w-full max-w-md text-center space-y-5">
        <div className="flex justify-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
            <span className="text-3xl text-green-600">✓</span>
          </div>
        </div>

        <div>
          <h2 className="text-2xl font-semibold text-gray-900">Done</h2>
          <p className="text-sm text-gray-500 mt-1">
            {sent > 0
              ? `${sent} email${sent !== 1 ? 's' : ''} sent via SendGrid`
              : approved > 0
              ? `${approved} email${approved !== 1 ? 's' : ''} approved but not yet sent`
              : 'No emails were approved'}
          </p>
        </div>

        <div className="flex justify-center gap-6 text-sm">
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600">{sent}</div>
            <div className="text-xs text-gray-500 mt-0.5">Sent</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">{approved}</div>
            <div className="text-xs text-gray-500 mt-0.5">Approved</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-400">{skipped}</div>
            <div className="text-xs text-gray-500 mt-0.5">Skipped</div>
          </div>
        </div>

        {approved > 0 && sent === 0 && (
          <p className="text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
            {approved} email{approved !== 1 ? 's' : ''} approved but not sent — export them below or configure SendGrid to send.
          </p>
        )}

        <div className="space-y-2 pt-2">
          <button
            onClick={() => api.exportEmails()}
            className="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors"
          >
            Export JSON
          </button>
          <button
            onClick={onHistory}
            className="w-full py-2.5 px-4 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-medium rounded-lg transition-colors"
          >
            View History
          </button>
          <button
            onClick={onNewRun}
            className="w-full py-2.5 px-4 text-gray-500 hover:text-gray-700 text-sm transition-colors"
          >
            Start New Run
          </button>
        </div>
      </div>
    </div>
  )
}
