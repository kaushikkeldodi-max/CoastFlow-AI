import React, { useEffect, useRef, useState } from 'react'
import { AlertTriangle, Camera, CheckCircle2, FileImage, Loader2, PackageCheck, Plus, ShieldCheck, Upload, X } from 'lucide-react'

const emptyForm = { type: '', description: '', quantity: 1, unit: 'units', weight: '', container_id: '', seal_number: '', high_value: false }

async function readApiResponse(response) {
  const raw = await response.text()
  let payload = null
  try {
    payload = raw ? JSON.parse(raw) : null
  } catch {
    throw new Error(`Cargo service returned an invalid response (HTTP ${response.status})`)
  }
  if (!response.ok) {
    throw new Error(payload?.detail || payload?.message || `Cargo service unavailable (HTTP ${response.status})`)
  }
  return payload
}

export default function CargoEvidencePage({ vessels, onClose }) {
  const [selectedMmsi, setSelectedMmsi] = useState(vessels[0]?.mmsi || '')
  const [cargo, setCargo] = useState([])
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [showForm, setShowForm] = useState(false)
  const [uploadingId, setUploadingId] = useState(null)

  const selectedVessel = vessels.find((vessel) => vessel.mmsi === selectedMmsi)

  const loadCargo = async () => {
    if (!selectedMmsi) return
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`/api/vessels/${selectedMmsi}/cargo`)
      const payload = await readApiResponse(response)
      setCargo(payload.cargo || [])
    } catch (loadError) {
      setError(loadError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadCargo() }, [selectedMmsi])

  const updateForm = (key, value) => setForm((current) => ({ ...current, [key]: value }))

  const addCargo = async (event) => {
    event.preventDefault()
    if (!selectedMmsi || !form.type.trim() || !form.weight) return
    setSaving(true)
    setError(null)
    try {
      const response = await fetch(`/api/vessels/${selectedMmsi}/cargo`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, type: form.type.trim(), description: form.description.trim() || null, quantity: Number(form.quantity), weight: Number(form.weight), container_id: form.container_id.trim() || null, seal_number: form.seal_number.trim() || null }),
      })
      const payload = await readApiResponse(response)
      setCargo((current) => [...current, payload])
      setForm(emptyForm)
      setShowForm(false)
    } catch (saveError) {
      setError(saveError.message)
    } finally {
      setSaving(false)
    }
  }

  const uploadEvidence = async (cargoId, file) => {
    if (!file) return
    setUploadingId(cargoId)
    setError(null)
    try {
      const body = new FormData()
      body.append('image', file)
      const response = await fetch(`/api/cargo/${cargoId}/evidence`, { method: 'POST', body })
      const payload = await readApiResponse(response)
      setCargo((current) => current.map((item) => item.id === cargoId ? { ...item, images: [...(item.images || []), payload] } : item))
    } catch (uploadError) {
      setError(uploadError.message)
    } finally {
      setUploadingId(null)
    }
  }

  return (
    <section className="cargo-surface fixed inset-0 z-[2000] overflow-hidden bg-slate-950" style={{ backgroundColor: '#020617', opacity: 1 }}>
      <div className="flex h-full flex-col">
        <header className="flex items-center justify-between border-b border-slate-800 px-5 py-4 sm:px-7">
          <div className="flex items-center gap-3"><div className="rounded-xl bg-emerald-500/15 p-2 text-emerald-300"><PackageCheck className="h-5 w-5" /></div><div><h2 className="text-lg font-semibold text-white">Cargo Evidence</h2><p className="text-xs text-slate-400">Pre-loading inventory and photo record</p></div></div>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-white" aria-label="Close cargo evidence"><X className="h-5 w-5" /></button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto p-5 sm:p-7">
          <div className="mx-auto max-w-6xl">
            <div className="mb-5 flex flex-wrap items-end justify-between gap-3"><label className="block min-w-[16rem] flex-1 text-[10px] font-semibold uppercase tracking-wide text-slate-500">Vessel<select value={selectedMmsi} onChange={(event) => setSelectedMmsi(event.target.value)} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2.5 text-sm font-normal text-white outline-none focus:border-emerald-400"><option value="">Select a tracked vessel</option>{vessels.map((vessel) => <option key={vessel.mmsi} value={vessel.mmsi}>{vessel.name} · {vessel.mmsi}</option>)}</select></label><button type="button" disabled={!selectedMmsi} onClick={() => setShowForm((current) => !current)} className="inline-flex items-center gap-2 rounded-lg bg-emerald-400 px-3 py-2.5 text-xs font-bold text-slate-950 disabled:opacity-50"><Plus className="h-4 w-4" /> Add cargo item</button></div>
            {!selectedMmsi && <div className="rounded-xl border border-dashed border-slate-700 p-10 text-center text-sm text-slate-400">No live vessels are available to attach cargo evidence to.</div>}
            {selectedVessel && <div className="mb-5 flex flex-wrap items-center gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4"><div><div className="text-sm font-semibold text-white">{selectedVessel.name}</div><div className="text-xs text-slate-500">MMSI {selectedVessel.mmsi} · Destination {selectedVessel.destination_port || 'Not reported'}</div></div><div className="ml-auto flex items-center gap-2 text-xs text-emerald-300"><ShieldCheck className="h-4 w-4" /> Evidence record active</div></div>}
            {showForm && <form onSubmit={addCargo} className="mb-5 rounded-xl border border-emerald-900/60 bg-emerald-950/15 p-4"><div className="mb-3 text-xs font-semibold text-white">New inventory item</div><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Field label="Item type *" value={form.type} onChange={(value) => updateForm('type', value)} placeholder="e.g. Medical supplies" /><Field label="Description" value={form.description} onChange={(value) => updateForm('description', value)} placeholder="Contents and handling notes" /><Field label="Quantity *" type="number" value={form.quantity} onChange={(value) => updateForm('quantity', value)} /><Field label="Unit" value={form.unit} onChange={(value) => updateForm('unit', value)} placeholder="cartons" /><Field label="Weight (kg) *" type="number" value={form.weight} onChange={(value) => updateForm('weight', value)} /><Field label="Container / pallet ID" value={form.container_id} onChange={(value) => updateForm('container_id', value)} /><Field label="Seal number" value={form.seal_number} onChange={(value) => updateForm('seal_number', value)} /><label className="flex items-center gap-2 self-end pb-2 text-xs text-amber-200"><input type="checkbox" checked={form.high_value} onChange={(event) => updateForm('high_value', event.target.checked)} /> High-value / do not omit</label></div><div className="mt-4 flex justify-end gap-2"><button type="button" onClick={() => setShowForm(false)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancel</button><button type="submit" disabled={saving || !form.type || !form.weight} className="inline-flex items-center gap-2 rounded-lg bg-emerald-400 px-3 py-2 text-xs font-bold text-slate-950 disabled:opacity-50">{saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />} Save inventory item</button></div></form>}
            {error && <div className="mb-5 flex items-start gap-2 rounded-lg border border-rose-900/60 bg-rose-950/20 p-3 text-xs text-rose-300"><AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0" />{error}</div>}
            {loading ? <div className="flex items-center justify-center gap-2 p-10 text-xs text-slate-400"><Loader2 className="h-4 w-4 animate-spin" /> Loading cargo record...</div> : <div className="grid gap-4 md:grid-cols-2">{cargo.map((item) => <CargoCard key={item.id} item={item} uploading={uploadingId === item.id} onUpload={(file) => uploadEvidence(item.id, file)} />)}{selectedMmsi && cargo.length === 0 && <div className="col-span-full rounded-xl border border-dashed border-slate-800 p-10 text-center"><FileImage className="mx-auto h-8 w-8 text-slate-600" /><p className="mt-3 text-sm text-slate-400">No cargo items recorded for this vessel.</p><p className="mt-1 text-xs text-slate-600">Add the manifest contents before loading begins.</p></div>}</div>}
          </div>
        </div>
      </div>
    </section>
  )
}

function Field({ label, value, onChange, type = 'text', placeholder }) { return <label className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500">{label}<input type={type} min={type === 'number' ? '1' : undefined} value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-normal text-white outline-none placeholder:text-slate-600 focus:border-emerald-400" /></label> }

function CargoCard({ item, uploading, onUpload }) {
  const fileInputRef = useRef(null)
  return <article className={`rounded-xl border bg-slate-900/60 p-4 ${item.high_value ? 'border-amber-800/70' : 'border-slate-800'}`}><div className="flex items-start justify-between gap-3"><div><div className="flex items-center gap-2 text-sm font-semibold text-white">{item.type}{item.high_value && <span className="rounded-full bg-amber-950/70 px-2 py-0.5 text-[10px] text-amber-300">HIGH VALUE</span>}</div><p className="mt-1 text-xs text-slate-400">{item.description || 'No description provided'}</p></div><CheckCircle2 className="h-4 w-4 flex-shrink-0 text-emerald-400" /></div><div className="mt-4 grid grid-cols-2 gap-2 text-xs"><Info label="Quantity" value={`${item.quantity} ${item.unit}`} /><Info label="Weight" value={`${item.weight} kg`} /><Info label="Container / pallet" value={item.container_id || 'Not recorded'} /><Info label="Seal" value={item.seal_number || 'Not recorded'} /></div><div className="mt-4 flex flex-wrap items-center gap-2">{item.images?.map((image) => <a key={image.id} href={image.url} target="_blank" rel="noreferrer" className="group relative h-16 w-16 overflow-hidden rounded-lg border border-slate-700 bg-slate-950"><img src={image.url} alt={image.filename} className="h-full w-full object-cover transition group-hover:scale-105" /></a>)}<input ref={fileInputRef} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(event) => { onUpload(event.target.files?.[0]); event.target.value = '' }} /><button type="button" onClick={() => fileInputRef.current?.click()} className="inline-flex items-center gap-1.5 rounded-lg border border-dashed border-slate-700 px-3 py-2 text-[11px] text-slate-400 hover:border-emerald-500 hover:text-emerald-300" aria-label="Upload cargo evidence">{uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Camera className="h-3.5 w-3.5" />} {uploading ? 'Uploading...' : 'Add photo'}</button></div></article>
}

function Info({ label, value }) { return <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2"><div className="text-[10px] uppercase tracking-wide text-slate-600">{label}</div><div className="mt-1 truncate text-slate-300">{value}</div></div> }
