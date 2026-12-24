import { useEffect, useRef, useState } from 'react'
import { deleteTemplate, getTemplate, listTemplates, saveTemplate } from '../api'
import { nameClash } from '../lib/templateName'

export default function TemplateManager({ elements, onLoad }) {
  const [items, setItems] = useState([])
  const [name, setName] = useState('')
  const [err, setErr] = useState(null)
  const [loaded, setLoaded] = useState(null)
  const [saving, setSaving] = useState(false)
  const savingRef = useRef(false)

  const refresh = () =>
    listTemplates()
      .then((d) => setItems(d.templates || []))
      .catch(() => setErr('Could not load templates.'))

  useEffect(() => {
    refresh()
  }, [])

  // Removing every block is the only way the canvas gets cleared.
  useEffect(() => {
    if (elements.length === 0) setLoaded(null)
  }, [elements.length])

  const save = async () => {
    const trimmed = name.trim()
    if (!trimmed) return
    if (savingRef.current) return
    const clash = nameClash(items, trimmed, loaded)
    if (clash && !window.confirm(`Replace "${trimmed}"?`)) return
    savingRef.current = true
    setSaving(true)
    setErr(null)
    try {
      const id = clash ? clash.id : loaded && trimmed === loaded.name ? loaded.id : null
      const saved = id
        ? await saveTemplate({ id, name: trimmed, elements })
        : await saveTemplate({ name: trimmed, elements })
      setLoaded({ id: saved.id, name: saved.name })
      refresh()
    } catch {
      setErr('Save failed.')
    } finally {
      savingRef.current = false
      setSaving(false)
    }
  }

  const load = async (id) => {
    if (elements.length > 0 && !window.confirm('Replace the current design? Unsaved changes will be lost.')) return
    setErr(null)
    try {
      const t = await getTemplate(id)
      onLoad(t.elements || [])
      setLoaded({ id: t.id, name: t.name || '' })
      setName(t.name || '')
    } catch (e) {
      setErr(e?.response?.data?.detail || 'Load failed.')
    }
  }

  const del = async (id, name) => {
    if (!window.confirm(`Delete "${name}"?`)) return
    setErr(null)
    try {
      await deleteTemplate(id)
      if (loaded?.id === id) setLoaded(null)
      refresh()
    } catch (e) {
      setErr(e?.response?.data?.detail || 'Delete failed.')
    }
  }

  return (
    <div className="space-y-2">
      <div className="space-y-2">
        <input
          className="w-full rounded-lg bg-gray-800 border border-gray-700 px-2 py-1 text-sm text-gray-100 focus:border-[#0047AB] outline-none"
          placeholder="Template name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && save()}
        />
        <button
          onClick={save}
          disabled={saving}
          className="w-full rounded-xl bg-[#0047AB] hover:bg-[#0a57c4] px-3 py-1.5 text-sm text-white disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Save
        </button>
      </div>

      {err && <p className="text-xs text-red-400">{err}</p>}

      <ul className="space-y-1 max-h-48 overflow-auto">
        {items.length === 0 && <li className="text-xs text-gray-500">No saved templates yet.</li>}
        {items.map((t) => (
          <li key={t.id} className="flex items-center gap-2 rounded-lg bg-gray-800 px-2 py-1 text-sm">
            <button onClick={() => load(t.id)} className="flex-1 text-left hover:text-[#FF4F00] truncate">
              {t.name || '(unnamed)'}
            </button>
            <button onClick={() => del(t.id, t.name || '(unnamed)')} className="text-gray-500 hover:text-red-400" title="Delete">
              ✕
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
