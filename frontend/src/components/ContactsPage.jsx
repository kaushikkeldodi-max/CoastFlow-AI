import React, { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, Building2, ChevronRight, Mail, MessageSquare, Phone, Search, Send, ShieldAlert, Users, X } from 'lucide-react'

const severityStyles = {
  critical: 'border-rose-800/70 bg-rose-950/30 text-rose-300',
  high: 'border-orange-800/70 bg-orange-950/30 text-orange-300',
  medium: 'border-amber-800/70 bg-amber-950/30 text-amber-300',
  low: 'border-slate-700 bg-slate-900 text-slate-300',
}

export default function ContactsPage({ onClose }) {
  const [contacts, setContacts] = useState([])
  const [alerts, setAlerts] = useState([])
  const [role, setRole] = useState('all')
  const [organization, setOrganization] = useState('all')
  const [search, setSearch] = useState('')
  const [selectedAlert, setSelectedAlert] = useState(null)
  const [thread, setThread] = useState(null)
  const [selectedContact, setSelectedContact] = useState('')
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)

  useEffect(() => {
    Promise.all([
      fetch('/api/contacts').then((response) => response.ok ? response.json() : []),
      fetch('/api/alerts').then((response) => response.ok ? response.json() : []),
    ]).then(([contactData, alertData]) => {
      setContacts(Array.isArray(contactData) ? contactData : [])
      setAlerts(Array.isArray(alertData) ? alertData.slice(0, 20) : [])
    }).catch(() => {})
  }, [])

  const roles = useMemo(() => [...new Set(contacts.map((contact) => contact.role))].sort(), [contacts])
  const organizations = useMemo(() => [...new Set(contacts.map((contact) => contact.organization))].sort(), [contacts])
  const filteredContacts = contacts.filter((contact) => {
    const matchesRole = role === 'all' || contact.role === role
    const matchesOrganization = organization === 'all' || contact.organization === organization
    const query = search.trim().toLowerCase()
    return matchesRole && matchesOrganization && (!query || [contact.name, contact.role, contact.organization].join(' ').toLowerCase().includes(query))
  })

  const openThread = async (alert) => {
    setSelectedAlert(alert)
    setThread(null)
    try {
      const response = await fetch(`/api/alerts/${alert.id}/thread`)
      if (response.ok) {
        const payload = await response.json()
        setThread(payload)
        setSelectedContact(payload.contacts?.[0]?.id || '')
      }
    } catch (_) {}
  }

  const postMessage = async (event) => {
    event.preventDefault()
    if (!draft.trim() || !selectedAlert || !selectedContact || sending) return
    setSending(true)
    try {
      const response = await fetch(`/api/alerts/${selectedAlert.id}/thread/messages`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contact_id: selectedContact, message_text: draft.trim() }),
      })
      if (!response.ok) throw new Error('Could not post update')
      const message = await response.json()
      setThread((current) => ({ ...current, messages: [...(current?.messages || []), message] }))
      setDraft('')
    } catch (_) {
      // Keep the thread usable when the connection drops; the service worker will retain the directory and alerts.
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="contacts-surface absolute inset-0 z-[980] overflow-hidden bg-slate-950" style={{ backgroundColor: '#020617', opacity: 1 }}>
      <div className="flex h-full flex-col">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4 sm:px-7">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-cyan-500/15 p-2 text-cyan-300"><Users className="h-5 w-5" /></div>
            <div><h2 className="text-lg font-semibold text-white">Contacts &amp; Coordination</h2><p className="text-xs text-slate-400">Operational directory and alert response threads</p></div>
          </div>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close contacts"><X className="h-5 w-5" /></button>
        </div>

        <div className="grid min-h-0 flex-1 grid-cols-1 overflow-y-auto lg:grid-cols-[minmax(0,1fr)_24rem]">
          <div className="min-w-0 border-r border-slate-800 p-5 sm:p-7">
            <div className="mb-5 flex flex-wrap items-center gap-2">
              <div className="relative min-w-[13rem] flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search contacts..." className="w-full rounded-lg border border-slate-700 bg-slate-900 py-2 pl-9 pr-3 text-xs text-white outline-none focus:border-cyan-400" /></div>
              <select value={role} onChange={(event) => setRole(event.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"><option value="all">All roles</option>{roles.map((item) => <option key={item}>{item}</option>)}</select>
              <select value={organization} onChange={(event) => setOrganization(event.target.value)} className="max-w-[13rem] rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200"><option value="all">All organizations</option>{organizations.map((item) => <option key={item}>{item}</option>)}</select>
            </div>
            <div className="mb-3 flex items-center justify-between"><p className="text-xs uppercase tracking-wider text-slate-500">Directory</p><span className="text-xs text-slate-500">{filteredContacts.length} contacts</span></div>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              {filteredContacts.map((contact) => <ContactCard key={contact.id} contact={contact} />)}
              {filteredContacts.length === 0 && <div className="col-span-full rounded-xl border border-dashed border-slate-800 p-8 text-center text-xs text-slate-500">No contacts match these filters.</div>}
            </div>
          </div>

          <aside className="flex min-h-[20rem] min-w-0 flex-col bg-slate-950" style={{ backgroundColor: '#020617', opacity: 1 }}>
            {!selectedAlert ? <>
              <div className="border-b border-slate-800 p-5"><p className="text-xs uppercase tracking-wider text-slate-500">Coordination inbox</p><h3 className="mt-1 text-sm font-semibold text-white">Latest alerts</h3><p className="mt-1 text-xs text-slate-400">Select an alert to open its message thread.</p></div>
              <div className="flex-1 overflow-y-auto divide-y divide-slate-800/70">{alerts.map((alert) => <button key={alert.id} type="button" onClick={() => openThread(alert)} className="flex w-full items-center gap-3 p-4 text-left hover:bg-slate-900"><div className={`rounded-lg border p-2 ${severityStyles[alert.severity] || severityStyles.low}`}><ShieldAlert className="h-4 w-4" /></div><div className="min-w-0 flex-1"><div className="truncate text-xs font-semibold text-white">{alert.type || 'Risk alert'}</div><div className="mt-1 line-clamp-2 text-[11px] text-slate-400">{alert.description || alert.reason}</div></div><ChevronRight className="h-4 w-4 text-slate-600" /></button>)}{alerts.length === 0 && <p className="p-5 text-xs text-slate-500">No active alerts available.</p>}</div>
            </> : <ThreadPanel alert={selectedAlert} thread={thread} selectedContact={selectedContact} setSelectedContact={setSelectedContact} draft={draft} setDraft={setDraft} sending={sending} onBack={() => setSelectedAlert(null)} onSubmit={postMessage} />}
          </aside>
        </div>
      </div>
    </section>
  )
}

function ContactCard({ contact }) {
  return <article className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"><div className="flex items-start gap-3"><div className="rounded-full bg-slate-800 px-2.5 py-2 text-xs font-semibold text-cyan-300">{contact.name.split(' ').map((part) => part[0]).slice(0, 2).join('')}</div><div className="min-w-0"><h3 className="truncate text-sm font-semibold text-white">{contact.name}</h3><p className="mt-0.5 text-[11px] text-cyan-300">{contact.role}</p></div></div><div className="mt-4 space-y-2 text-[11px] text-slate-400"><p className="flex gap-2"><Building2 className="h-3.5 w-3.5 text-slate-500" />{contact.organization}</p><p className="flex gap-2"><Phone className="h-3.5 w-3.5 text-slate-500" />{contact.phone}</p><p className="flex gap-2 truncate"><Mail className="h-3.5 w-3.5 flex-shrink-0 text-slate-500" />{contact.email}</p></div></article>
}

function ThreadPanel({ alert, thread, selectedContact, setSelectedContact, draft, setDraft, sending, onBack, onSubmit }) {
  return <><div className="flex items-center gap-2 border-b border-slate-800 p-4"><button type="button" onClick={onBack} className="text-slate-400 hover:text-white" aria-label="Back to alerts"><ArrowLeft className="h-4 w-4" /></button><div className="min-w-0"><p className="truncate text-sm font-semibold text-white">{alert.type || 'Alert thread'}</p><p className="text-[11px] text-slate-400">{alert.severity} severity · linked coordination thread</p></div></div><div className="border-b border-slate-800 bg-slate-900/40 p-4">{thread?.role_tags?.length > 0 && <div className="mb-3"><p className="mb-2 text-[10px] uppercase tracking-wider text-orange-300">Auto-tagged roles</p><div className="flex flex-wrap gap-1.5">{thread.role_tags.map((tag) => <span key={tag} className="rounded-full bg-orange-950/60 px-2 py-1 text-[10px] text-orange-200">@{tag}</span>)}</div></div>}<p className="text-xs leading-relaxed text-slate-300">{alert.description || alert.reason}</p></div><div className="flex-1 space-y-3 overflow-y-auto p-4">{thread?.messages?.length ? thread.messages.map((message) => <div key={message.id} className="rounded-lg border border-slate-800 bg-slate-900/70 p-3"><div className="flex items-center justify-between gap-2"><span className="text-[11px] font-semibold text-cyan-300">{message.contact?.name}</span><span className="text-[10px] text-slate-500">{message.contact?.role}</span></div><p className="mt-2 text-xs leading-relaxed text-slate-300">{message.message_text}</p></div>) : <div className="rounded-lg border border-dashed border-slate-800 p-4 text-xs text-slate-500">No updates yet. Post the first operational update.</div>}</div><form onSubmit={onSubmit} className="space-y-2 border-t border-slate-800 p-3"><select value={selectedContact} onChange={(event) => setSelectedContact(event.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-2 text-xs text-slate-200"><option value="">Post as...</option>{thread?.contacts?.map((contact) => <option key={contact.id} value={contact.id}>{contact.name} · {contact.role}</option>)}</select><div className="flex gap-2"><input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Share an operational update..." className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white outline-none focus:border-cyan-400" /><button type="submit" disabled={sending || !selectedContact} className="rounded-lg bg-cyan-500 px-3 text-slate-950 disabled:opacity-50" aria-label="Post update"><Send className="h-4 w-4" /></button></div></form></>
}
