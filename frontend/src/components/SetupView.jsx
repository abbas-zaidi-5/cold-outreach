import { useState, useRef } from 'react'
import { api } from '../api/client'

const EMPLOYEE_RANGES = [
  { label: '1–10', value: '1_10' },
  { label: '11–50', value: '11_50' },
  { label: '51–200', value: '51_200' },
  { label: '201–500', value: '201_500' },
  { label: '501–1000', value: '501_1000' },
  { label: '1001–5000', value: '1001_5000' },
]

function TagInput({ tags, onChange, placeholder }) {
  const [input, setInput] = useState('')

  const addTag = (val) => {
    const trimmed = val.trim()
    if (trimmed && !tags.includes(trimmed)) {
      onChange([...tags, trimmed])
    }
    setInput('')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault()
      addTag(input)
    } else if (e.key === 'Backspace' && !input && tags.length > 0) {
      onChange(tags.slice(0, -1))
    }
  }

  return (
    <div className="flex flex-wrap gap-1.5 p-2 border border-gray-300 rounded-lg bg-white min-h-[42px] focus-within:ring-2 focus-within:ring-blue-500 focus-within:border-blue-500">
      {tags.map(tag => (
        <span key={tag} className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-sm">
          {tag}
          <button
            type="button"
            onClick={() => onChange(tags.filter(t => t !== tag))}
            className="hover:text-blue-900 leading-none"
          >×</button>
        </span>
      ))}
      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        onBlur={() => input && addTag(input)}
        placeholder={tags.length === 0 ? placeholder : ''}
        className="flex-1 min-w-[120px] outline-none text-sm bg-transparent"
      />
    </div>
  )
}

export default function SetupView({ onRunStarted }) {
  const fileInputRef = useRef(null)
  const [dragOver, setDragOver] = useState(false)
  const [uploadState, setUploadState] = useState('idle') // idle|uploading|uploaded|error
  const [uploadInfo, setUploadInfo] = useState(null)
  const [uploadError, setUploadError] = useState('')
  const [running, setRunning] = useState(false)
  const [runError, setRunError] = useState('')

  // Config
  const [useFixture, setUseFixture] = useState(false)
  const [maxPages, setMaxPages] = useState(1)
  const [maxCompanies, setMaxCompanies] = useState(0)
  const [locations, setLocations] = useState(['United States'])
  const [employeeRanges, setEmployeeRanges] = useState(['51_200', '201_500'])
  const [industries, setIndustries] = useState([])
  const [doResearch, setDoResearch] = useState(true)
  const [scrapeHomepage, setScrapeHomepage] = useState(true)

  const uploadFile = async (file) => {
    if (!file) return
    setUploadState('uploading')
    setUploadError('')
    try {
      const data = await api.uploadResume(file)
      setUploadInfo(data)
      setUploadState('uploaded')
    } catch (err) {
      setUploadError(err.message)
      setUploadState('error')
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) uploadFile(file)
  }

  const handleFileChange = (e) => {
    const file = e.target.files[0]
    if (file) uploadFile(file)
  }

  const handleRun = async () => {
    setRunning(true)
    setRunError('')
    try {
      const runConfig = {
        use_fixture: useFixture,
        skip_research: !doResearch,
        scrape_homepage: scrapeHomepage,
        max_pages: maxPages,
        max_companies: maxCompanies,
        locations,
        employee_ranges: employeeRanges,
        industries,
        titles: [],
      }
      const data = await api.startRun(runConfig)
      onRunStarted(data.run_id)
    } catch (err) {
      setRunError(err.message)
      setRunning(false)
    }
  }

  const toggleRange = (value) => {
    setEmployeeRanges(prev =>
      prev.includes(value) ? prev.filter(v => v !== value) : [...prev, value]
    )
  }

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="max-w-2xl mx-auto px-6 py-8 space-y-6">

        {/* Resume upload */}
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide mb-4">Resume</h2>
          <div
            onDragOver={e => { e.preventDefault(); setDragOver(true) }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
              dragOver ? 'border-blue-400 bg-blue-50' :
              uploadState === 'uploaded' ? 'border-green-400 bg-green-50' :
              'border-gray-300 hover:border-gray-400 bg-gray-50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.txt"
              className="hidden"
              onChange={handleFileChange}
            />
            {uploadState === 'idle' || uploadState === 'error' ? (
              <>
                <div className="text-3xl mb-2">📄</div>
                <p className="text-sm font-medium text-gray-700">Drag & drop your resume here</p>
                <p className="text-xs text-gray-500 mt-1">or click to browse — PDF or .txt</p>
              </>
            ) : uploadState === 'uploading' ? (
              <div className="flex items-center justify-center gap-2 text-sm text-gray-600">
                <div className="animate-spin rounded-full h-4 w-4 border-2 border-blue-600 border-t-transparent" />
                Uploading…
              </div>
            ) : (
              <div className="flex items-center justify-center gap-2 text-sm text-green-700">
                <span className="text-lg">✓</span>
                <span className="font-medium">{uploadInfo?.filename}</span>
                <span className="text-green-600">· {uploadInfo?.chars?.toLocaleString()} chars</span>
              </div>
            )}
          </div>
          {uploadError && <p className="mt-2 text-sm text-red-600">{uploadError}</p>}
          {uploadState === 'uploaded' && (
            <p className="mt-2 text-xs text-gray-500">
              Click the box above to replace with a different file.
            </p>
          )}
        </div>

        {/* Data source */}
        <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-4">
          <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Data source</h2>

          <div className="space-y-2">
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="radio"
                name="source"
                checked={useFixture}
                onChange={() => setUseFixture(true)}
                className="mt-0.5"
              />
              <div>
                <span className="text-sm font-medium text-gray-800">Fixture data</span>
                <p className="text-xs text-gray-500">10 sample contacts · 4 companies · no Apollo credits</p>
              </div>
            </label>
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="radio"
                name="source"
                checked={!useFixture}
                onChange={() => setUseFixture(false)}
                className="mt-0.5"
              />
              <div>
                <span className="text-sm font-medium text-gray-800">Fetch from Apollo</span>
                <p className="text-xs text-gray-500">Live search with your API key</p>
              </div>
            </label>
          </div>

          {!useFixture && (
            <div className="space-y-4 pt-2 border-t border-gray-100">
              <div className="flex items-end gap-6">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Pages to fetch</label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={maxPages}
                      onChange={e => setMaxPages(Math.max(1, Math.min(10, Number(e.target.value))))}
                      className="w-20 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-xs text-gray-500">× 100 contacts</span>
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Max companies</label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min={0}
                      max={500}
                      value={maxCompanies}
                      onChange={e => setMaxCompanies(Math.max(0, Number(e.target.value)))}
                      className="w-20 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <span className="text-xs text-gray-500">{maxCompanies === 0 ? 'no limit' : 'companies'}</span>
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Locations</label>
                <TagInput tags={locations} onChange={setLocations} placeholder="Add location, press Enter" />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-600 mb-2">Employee size</label>
                <div className="flex flex-wrap gap-2">
                  {EMPLOYEE_RANGES.map(r => (
                    <label key={r.value} className="flex items-center gap-1.5 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={employeeRanges.includes(r.value)}
                        onChange={() => toggleRange(r.value)}
                        className="rounded"
                      />
                      <span className="text-sm text-gray-700">{r.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Industries <span className="font-normal text-gray-400">(optional)</span></label>
                <TagInput tags={industries} onChange={setIndustries} placeholder="e.g. software, saas, logistics" />
              </div>
            </div>
          )}
        </div>

        {/* Options */}
        <div className="bg-white border border-gray-200 rounded-xl p-6 space-y-3">
          <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wide">Options</h2>
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={doResearch}
              onChange={e => setDoResearch(e.target.checked)}
              className="rounded"
            />
            <div>
              <span className="text-sm font-medium text-gray-800">Research each company with AI</span>
              <p className="text-xs text-gray-500">Generates a company summary and email hook (uses OpenAI)</p>
            </div>
          </label>
          {doResearch && (
            <label className="flex items-center gap-3 cursor-pointer pl-7">
              <input
                type="checkbox"
                checked={scrapeHomepage}
                onChange={e => setScrapeHomepage(e.target.checked)}
                className="rounded"
              />
              <div>
                <span className="text-sm font-medium text-gray-800">Scrape company homepages</span>
                <p className="text-xs text-gray-500">Fetches homepage content for richer context</p>
              </div>
            </label>
          )}
        </div>

        {/* Run button */}
        {runError && (
          <p className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-2">{runError}</p>
        )}
        <button
          onClick={handleRun}
          disabled={uploadState !== 'uploaded' || running}
          className="w-full py-3 px-6 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium rounded-lg transition-colors flex items-center justify-center gap-2"
        >
          {running ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent" />
              Starting…
            </>
          ) : (
            'Run Pipeline →'
          )}
        </button>
        {uploadState !== 'uploaded' && (
          <p className="text-center text-xs text-gray-400">Upload your resume to enable the run button</p>
        )}
      </div>
    </div>
  )
}
