import React, { useEffect, useState } from 'react'
import { ArrowLeft, Bell, Loader2, RefreshCw, Send, X } from 'lucide-react'

export default function AlertPanel({ alerts, alertsLoading = false, alertsError = null, onRetry, onClose }) {
  const [selectedAlert, setSelectedAlert] = useState(null)
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (selectedAlert) {
      setMessages([])
      setQuestion('')
      setError(null)
    }
  }, [selectedAlert?.id])

  const explainAlert = async (prompt) => {
    if (!selectedAlert || loading) return
    const userMessage = prompt.trim() || 'Explain why this alert was triggered and what the operator should consider doing.'
    const nextMessages = [...messages, { role: 'user', content: userMessage }]
    setMessages(nextMessages)
    setQuestion('')
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`/api/alerts/${selectedAlert.id}/explain`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: userMessage, messages }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`)
      setMessages([...nextMessages, { role: 'assistant', content: payload.message }])
    } catch (err) {
      setMessages(messages)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (selectedAlert) {
      explainAlert('Explain why this alert was triggered and what the operator should consider doing.')
    }
  }, [selectedAlert?.id])

  return (
    <aside className="absolute top-16 right-4 z-[950] flex h-[calc(100vh-5rem)] w-[min(94vw,28rem)] flex-col overflow-hidden rounded-xl border border-slate-800/90 bg-slate-950/95 shadow-2xl backdrop-blur-md">
      <div className="flex items-center justify-between border-b border-slate-800/80 px-4 py-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          {selectedAlert && <button type="button" onClick={() => setSelectedAlert(null)} className="text-slate-400 hover:text-white" aria-label="Back to alerts"><ArrowLeft className="h-4 w-4" /></button>}
          <Bell className="h-4 w-4 text-rose-300" />
          {selectedAlert ? 'Explain this alert' : 'Active alerts'}
        </div>
        <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close alerts"><X className="h-4 w-4" /></button>
      </div>

      {!selectedAlert ? (
        <div className="flex-1 overflow-y-auto divide-y divide-slate-800/70">
          {alertsLoading && <div className="flex items-center justify-center gap-2 p-5 text-xs text-slate-400"><Loader2 className="h-4 w-4 animate-spin" /> Loading alerts...</div>}
          {alertsError && <div className="m-4 rounded-lg border border-amber-900/60 bg-amber-950/20 p-3 text-xs text-amber-300"><div>{alertsError}</div>{onRetry && <button type="button" onClick={onRetry} className="mt-2 inline-flex items-center gap-1.5 rounded border border-amber-700/60 px-2 py-1 text-[10px] hover:bg-amber-900/30"><RefreshCw className="h-3 w-3" /> Retry</button>}</div>}
          {!alertsLoading && alerts.length === 0 && <div className="p-5 text-center text-xs text-slate-400">No unresolved alerts{alertsError ? ' available right now' : ''}.</div>}
          {alerts.map((alert) => (
            <button key={alert.id} type="button" onClick={() => setSelectedAlert(alert)} className="w-full px-4 py-3 text-left transition hover:bg-slate-900/80">
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs font-semibold text-white">{alert.type || 'Risk alert'}</span>
                <span className={`rounded px-1.5 py-0.5 text-[10px] uppercase ${alert.severity === 'critical' ? 'bg-rose-950 text-rose-300' : 'bg-amber-950 text-amber-300'}`}>{alert.severity || 'high'}</span>
              </div>
              <div className="mt-1 line-clamp-2 text-[11px] text-slate-400">{alert.description || alert.reason || 'Risk threshold crossed for a vessel.'}</div>
              {alert.vessel?.name && <div className="mt-1 text-[10px] text-cyan-300">{alert.vessel.name}</div>}
            </button>
          ))}
        </div>
      ) : (
        <>
          <div className="border-b border-slate-800/70 bg-slate-900/40 px-4 py-3 text-[11px] text-slate-300">
            <div className="font-semibold text-white">{selectedAlert.vessel?.name || 'Vessel risk alert'}</div>
            <div className="mt-1">{selectedAlert.description || selectedAlert.reason || 'Risk threshold crossed.'}</div>
          </div>
          <div className="flex-1 space-y-3 overflow-y-auto p-4">
            {messages.length === 0 && <div className="rounded-lg border border-cyan-900/60 bg-cyan-950/20 p-3 text-xs text-slate-300">Ask for a plain-language explanation of the risk factors and operational considerations.</div>}
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`rounded-lg p-3 text-xs leading-relaxed ${message.role === 'user' ? 'ml-8 bg-slate-800 text-slate-200' : 'mr-4 border border-slate-800 bg-slate-900/70 text-slate-300'}`}>
                <div className="mb-1 text-[10px] uppercase tracking-wide text-slate-500">{message.role === 'user' ? 'You' : 'CoastFlow AI'}</div>
                <div className="whitespace-pre-wrap">{message.content}</div>
              </div>
            ))}
            {loading && <div className="flex items-center gap-2 text-xs text-slate-400"><Loader2 className="h-3.5 w-3.5 animate-spin" /> Analyzing alert context...</div>}
            {error && <div className="rounded-lg border border-rose-900/60 bg-rose-950/20 p-3 text-xs text-rose-300">{error}</div>}
          </div>
          <form onSubmit={(event) => { event.preventDefault(); explainAlert(question) }} className="flex gap-2 border-t border-slate-800/80 p-3">
            <input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask about this alert..." className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white outline-none focus:border-cyan-400" />
            <button type="submit" disabled={loading} className="rounded-lg bg-cyan-500 px-3 text-slate-950 hover:bg-cyan-400 disabled:opacity-50" aria-label="Send question"><Send className="h-4 w-4" /></button>
          </form>
        </>
      )}
    </aside>
  )
}
