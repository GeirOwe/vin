import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_BASE, authHeaders, errorMessage } from '../hooks/useApi'
import { type LabelExtractionResult } from './LabelScanInput'
import { type BarcodeLookupResult } from './BarcodeScanInput'
import { compressImage, readCodeFromImage } from '../lib/scanImage'

type CellarMatch = {
  id: number
  name: string
  quantity: number
}

type MatchRequest = {
  varenummer?: string
  name?: string
  producer?: string
  vintage?: number
}

function digitsOnly(value: string): string {
  return value.replace(/\D/g, '')
}

export default function TakeOutView() {
  const navigate = useNavigate()
  const cameraRef = useRef<HTMLInputElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [taking, setTaking] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [matches, setMatches] = useState<CellarMatch[]>([])
  const [chosen, setChosen] = useState<CellarMatch | null>(null)

  const matchCellar = async (body: MatchRequest): Promise<CellarMatch[]> => {
    const res = await fetch(`${API_BASE}/api/wines/match-cellar`, {
      method: 'POST',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(body),
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) throw new Error(errorMessage(data, res.status))
    return Array.isArray(data?.matches) ? data.matches : []
  }

  const lookupBarcode = async (code: string): Promise<BarcodeLookupResult | null> => {
    const res = await fetch(`${API_BASE}/api/wines/lookup-barcode`, {
      method: 'POST',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ code }),
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) return null
    return data as BarcodeLookupResult
  }

  const extractLabel = async (file: File): Promise<LabelExtractionResult> => {
    const compressed = await compressImage(file)
    const formData = new FormData()
    formData.append('image', compressed, 'label.jpg')
    const res = await fetch(`${API_BASE}/api/wines/extract-from-label`, {
      method: 'POST',
      headers: authHeaders(),
      body: formData,
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) throw new Error(errorMessage(data, res.status))
    return data as LabelExtractionResult
  }

  const identify = async (file: File) => {
    setLoading(true)
    setError(null)
    setMatches([])
    setChosen(null)
    try {
      let found: CellarMatch[] = []
      let barcode: string | null = null
      try {
        barcode = await readCodeFromImage(file)
      } catch {
        barcode = null
      }

      if (barcode) {
        const codeDigits = digitsOnly(barcode)
        if (codeDigits) {
          found = await matchCellar({ varenummer: codeDigits })
        }
        if (found.length === 0) {
          const lookedUp = await lookupBarcode(barcode)
          if (lookedUp) {
            found = await matchCellar({
              varenummer: lookedUp.varenummer || undefined,
              name: lookedUp.name || undefined,
              producer: lookedUp.producer || undefined,
              vintage: lookedUp.vintage ?? undefined,
            })
          }
        }
      }

      if (found.length === 0) {
        const extracted = await extractLabel(file)
        found = await matchCellar({
          name: extracted.name || undefined,
          producer: extracted.producer || undefined,
          vintage: extracted.vintage ?? undefined,
        })
      }

      if (found.length === 0) {
        setError('Fant ikke vinen i samlingen.')
        return
      }
      setMatches(found)
      if (found.length === 1) setChosen(found[0])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Kunne ikke lese bildet')
    } finally {
      setLoading(false)
    }
  }

  const onFileChosen = (file: File | null) => {
    setError(null)
    setMatches([])
    setChosen(null)
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    if (!file) {
      setPreviewUrl(null)
      return
    }
    if (!file.type.startsWith('image/')) {
      setError('Velg en bildefil')
      setPreviewUrl(null)
      return
    }
    setPreviewUrl(URL.createObjectURL(file))
    void identify(file)
  }

  const takeOut = async () => {
    if (!chosen || chosen.quantity <= 0) return
    setTaking(true)
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/api/wines/${chosen.id}/consume`, {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({}),
      })
      const data = await res.json().catch(() => null)
      if (!res.ok) throw new Error(errorMessage(data, res.status))
      const nextQty = typeof data?.wine?.quantity === 'number' ? data.wine.quantity : chosen.quantity - 1
      const next = { ...chosen, quantity: nextQty }
      setChosen(next)
      setMatches((rows) => rows.map((row) => (row.id === next.id ? next : row)))
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Kunne ikke ta ut flasken')
    } finally {
      setTaking(false)
    }
  }

  return (
    <div className="section">
      <div className="section__head">
        <h1>Ta ut</h1>
        <p>Ta bilde av etiketten eller strekkoden.</p>
      </div>

      {!chosen && matches.length <= 1 && (
        <>
          <div className="flex flex-wrap gap-2" style={{ marginBottom: '1rem' }}>
            <button
              type="button"
              disabled={loading}
              onClick={() => cameraRef.current?.click()}
              className="btn btn--primary"
            >
              Ta bilde
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => fileRef.current?.click()}
              className="btn btn--ghost"
            >
              Last opp bilde
            </button>
          </div>

          <input
            ref={cameraRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={(e) => {
              onFileChosen(e.target.files?.[0] ?? null)
              e.target.value = ''
            }}
          />
          <input
            ref={fileRef}
            type="file"
            accept="image/jpeg,image/png,image/webp,image/*"
            className="hidden"
            aria-label="Last opp bilde av etikett eller strekkode"
            onChange={(e) => {
              onFileChosen(e.target.files?.[0] ?? null)
              e.target.value = ''
            }}
          />

          {previewUrl && (
            <div className="max-w-sm" style={{ marginBottom: '1rem' }}>
              <img
                src={previewUrl}
                alt="Forhåndsvisning av flasken"
                className="max-h-64 object-contain"
                style={{ border: '1px solid var(--line)', borderRadius: '2px', background: 'var(--surface)' }}
              />
            </div>
          )}
          {loading && <div className="empty-state">Leser bildet…</div>}
        </>
      )}

      {matches.length > 1 && !chosen && (
        <div className="band">
          <div className="section__head">
            <h2>Velg vin</h2>
          </div>
          <ul className="entity-list">
            {matches.map((wine) => (
              <li key={wine.id}>
                <button type="button" className="entity-row" onClick={() => setChosen(wine)}>
                  <div className="entity-row__main">
                    <span className="entity-row__name">{wine.name}</span>
                  </div>
                  <div className="entity-row__stats">
                    <span>{wine.quantity} flasker</span>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {chosen && (
        <div className="band">
          <h2 className="page-title" style={{ fontSize: '1.75rem' }}>{chosen.name}</h2>
          <p className="wine-field__value" style={{ marginTop: '0.75rem' }}>
            Antall: {chosen.quantity}
          </p>
          <div className="flex flex-wrap gap-2" style={{ marginTop: '1.25rem' }}>
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => void takeOut()}
              disabled={taking || chosen.quantity <= 0}
            >
              {taking ? 'Tar ut…' : 'Ta ut'}
            </button>
            <button type="button" className="btn btn--ghost" onClick={() => navigate('/')}>
              Ferdig
            </button>
          </div>
        </div>
      )}

      {error && <div className="mt-2 text-sm" style={{ color: 'var(--danger)' }}>{error}</div>}
    </div>
  )
}
