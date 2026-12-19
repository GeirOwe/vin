import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Input } from './ui/input'
import { Wine } from '../types/wine'
import { useApi, API_BASE, authHeaders, errorMessage } from '../hooks/useApi'
import InventoryTrackingSystemView from './InventoryTrackingSystemView'
import { GrapeCompositionInput, type GrapeComposition } from './GrapeCompositionInput'
import { WineLabelLightbox, WineLabelThumb } from './WineLabelThumb'
import { vinmonopoletImageUrl } from '../lib/vinmonopolet'
import { TASTE_VERDICTS, formatTasteDice, tasteVerdictLabel, type TasteVerdict } from '../lib/taste'
import type { BarcodeLookupResult } from './BarcodeScanInput'

interface WineInformationDisplayProps {
  wine: Wine
  onQuantityUpdate?: (newQuantity: number) => void
  onWineUpdate?: () => void
  showInventoryTracking?: boolean
}

async function blobToBase64(blob: Blob): Promise<string> {
  const buffer = await blob.arrayBuffer()
  const bytes = new Uint8Array(buffer)
  let binary = ''
  for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i])
  return btoa(binary)
}

async function compressImage(file: File, maxEdge = 1600, quality = 0.85): Promise<Blob> {
  const bitmap = await createImageBitmap(file)
  const scale = Math.min(1, maxEdge / Math.max(bitmap.width, bitmap.height))
  const width = Math.max(1, Math.round(bitmap.width * scale))
  const height = Math.max(1, Math.round(bitmap.height * scale))
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('Kunne ikke behandle bildet')
  ctx.drawImage(bitmap, 0, 0, width, height)
  bitmap.close()
  const blob = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob((b) => resolve(b), 'image/jpeg', quality)
  )
  if (!blob) throw new Error('Kunne ikke komprimere bildet')
  return blob
}

export default function WineInformationDisplay({
  wine,
  onQuantityUpdate,
  onWineUpdate,
  showInventoryTracking = false,
}: WineInformationDisplayProps) {
  const navigate = useNavigate()
  const [isEditingOm, setIsEditingOm] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [lookupCode, setLookupCode] = useState(wine.varenummer || '')
  const [lookupBusy, setLookupBusy] = useState(false)
  const [lookupMessage, setLookupMessage] = useState<string | null>(null)
  const [lookupError, setLookupError] = useState<string | null>(null)
  const [pendingFood, setPendingFood] = useState<Array<{ code: string; name: string }> | null>(null)
  const [pendingVarenummer, setPendingVarenummer] = useState<string | null>(null)
  const [pendingGrapes, setPendingGrapes] = useState(false)

  const handleDelete = async () => {
    setDeleting(true)
    setDeleteError(null)
    try {
      const res = await fetch(`${API_BASE}/api/wines/${wine.id}`, {
        method: 'DELETE',
        headers: authHeaders(),
      })
      if (!res.ok) {
        const data = await res.json().catch(() => null)
        throw new Error(errorMessage(data, res.status))
      }
      navigate('/samling')
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Klarte ikke å slette vinen'
      setDeleteError(message)
      setDeleting(false)
    }
  }

  const clearPendingLookup = () => {
    setPendingFood(null)
    setPendingVarenummer(null)
    setPendingGrapes(false)
  }

  const applyLookup = (data: BarcodeLookupResult) => {
    if (data.name) setName(data.name)
    if (data.producer) setProducer(data.producer)
    if (data.vintage) setVintage(String(data.vintage))
    if (data.type) setType(data.type)
    if (data.country) setCountry(data.country)
    if (data.district) setDistrict(data.district)
    if (data.subdistrict) setSubdistrict(data.subdistrict)
    if (data.purchase_price != null) setPurchasePrice(String(data.purchase_price))
    const nextGrapes = (data.grape_composition || [])
      .filter((grape) => grape.grape_variety)
      .map((grape) => ({
        grape_variety: grape.grape_variety,
        percentage: Number(grape.percentage || 0),
      }))
    if (nextGrapes.length) {
      setGrapes(nextGrapes)
      setGrapeFormKey((key) => key + 1)
      setPendingGrapes(true)
    }
    if (data.varenummer) {
      setLookupCode(data.varenummer)
      setPendingVarenummer(data.varenummer)
    }
    setPendingFood(data.food_pairings?.length ? data.food_pairings : null)
    setIsEditingOm(true)
    const foods = (data.food_pairings || []).map((food) => food.name).join(', ')
    setLookupMessage(
      foods
        ? `Feltene er fylt fra Vinmonopolet. Passer til ${foods}. Se over og lagre.`
        : 'Feltene er fylt fra Vinmonopolet. Se over og lagre.'
    )
  }

  const fetchFromVinmonopolet = async () => {
    const value = lookupCode.trim()
    if (!value) {
      setLookupError('Skriv varenummeret eller strekkoden fra flasken.')
      setLookupMessage(null)
      return
    }
    setLookupBusy(true)
    setLookupError(null)
    setLookupMessage(null)
    try {
      const res = await fetch(`${API_BASE}/api/wines/lookup-barcode`, {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ code: value }),
      })
      const data = await res.json().catch(() => null)
      if (!res.ok) throw new Error(errorMessage(data, res.status))
      applyLookup(data as BarcodeLookupResult)
    } catch (err: unknown) {
      setLookupError(err instanceof Error ? err.message : 'Kunne ikke hente vinen')
    } finally {
      setLookupBusy(false)
    }
  }

  const [isEditingDruer, setIsEditingDruer] = useState(false)
  const [isEditingDrinkingWindow, setIsEditingDrinkingWindow] = useState(false)
  const [isEditingVurdering, setIsEditingVurdering] = useState(false)

  const [name, setName] = useState(wine.name)
  const [producer, setProducer] = useState(wine.producer || '')
  const [vintage, setVintage] = useState(wine.vintage?.toString() || '')
  const [type, setType] = useState(wine.type || '')
  const [country, setCountry] = useState(wine.country || '')
  const [district, setDistrict] = useState(wine.district || '')
  const [subdistrict, setSubdistrict] = useState(wine.subdistrict || '')
  const [purchasePrice, setPurchasePrice] = useState(wine.purchase_price?.toString() || '')
  const [labelImage, setLabelImage] = useState<Blob | null>(null)
  const [labelPreview, setLabelPreview] = useState<string | null>(null)
  const [labelThumbKey, setLabelThumbKey] = useState(0)

  const [drinkAfterDate, setDrinkAfterDate] = useState(wine.drink_after_date || '')
  const [drinkBeforeDate, setDrinkBeforeDate] = useState(wine.drink_before_date || '')

  const [tasteDice, setTasteDice] = useState<number | null>(wine.taste_dice ?? null)
  const [tasteVerdict, setTasteVerdict] = useState<TasteVerdict | ''>(
    (wine.taste_verdict as TasteVerdict) || ''
  )

  const [grapes, setGrapes] = useState<GrapeComposition[]>(
    (wine.grape_composition || []).map((g) => ({
      grape_variety: g.grape_variety,
      percentage: g.percentage,
    }))
  )
  const [grapeFormKey, setGrapeFormKey] = useState(0)

  const [isSaving, setIsSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [lightboxOpen, setLightboxOpen] = useState(false)

  const { patchJson } = useApi()

  useEffect(() => {
    setName(wine.name)
    setProducer(wine.producer || '')
    setVintage(wine.vintage?.toString() || '')
    setType(wine.type || '')
    setCountry(wine.country || '')
    setDistrict(wine.district || '')
    setSubdistrict(wine.subdistrict || '')
    setPurchasePrice(wine.purchase_price?.toString() || '')
    setDrinkAfterDate(wine.drink_after_date || '')
    setDrinkBeforeDate(wine.drink_before_date || '')
    setTasteDice(wine.taste_dice ?? null)
    setTasteVerdict((wine.taste_verdict as TasteVerdict) || '')
    setGrapes(
      (wine.grape_composition || []).map((g) => ({
        grape_variety: g.grape_variety,
        percentage: g.percentage,
      }))
    )
    setLookupCode(wine.varenummer || '')
    setLabelThumbKey((k) => k + 1)
  }, [wine])

  const formatPrice = (price: number | null | undefined): string => {
    if (price === null || price === undefined) return '—'
    return price.toFixed(2)
  }

  const formatDate = (date: string | null | undefined): string => {
    if (!date) return '—'
    try {
      return new Date(date).toLocaleDateString('nb-NO', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
    } catch {
      return String(date)
    }
  }

  const formatDrinkingWindow = (after?: string | null, before?: string | null): string => {
    if (!after && !before) return '—'
    return `${formatDate(after || undefined)} → ${formatDate(before || undefined)}`
  }

  const resetOmFields = () => {
    setName(wine.name)
    setProducer(wine.producer || '')
    setVintage(wine.vintage?.toString() || '')
    setType(wine.type || '')
    setCountry(wine.country || '')
    setDistrict(wine.district || '')
    setSubdistrict(wine.subdistrict || '')
    setPurchasePrice(wine.purchase_price?.toString() || '')
    setLabelImage(null)
    if (labelPreview) URL.revokeObjectURL(labelPreview)
    setLabelPreview(null)
    setSaveError(null)
    clearPendingLookup()
    setLookupMessage(null)
  }

  const handleSaveOm = async () => {
    setIsSaving(true)
    setSaveError(null)
    try {
      const updateData: any = {}
      if (name) updateData.name = name
      if (producer) updateData.producer = producer
      if (vintage) updateData.vintage = parseInt(vintage, 10)
      if (type) updateData.type = type
      updateData.country = country || null
      updateData.district = district || null
      updateData.subdistrict = subdistrict || null
      if (purchasePrice !== '') updateData.purchase_price = parseFloat(purchasePrice)
      if (pendingVarenummer) updateData.varenummer = pendingVarenummer
      if (pendingFood && pendingFood.length > 0) updateData.food_pairings = pendingFood
      if (pendingGrapes) {
        const cleaned = grapes
          .filter((grape) => grape.grape_variety.trim())
          .map((grape) => ({ grape_variety: grape.grape_variety.trim(), percentage: Number(grape.percentage) }))
        const total = cleaned.reduce((sum, grape) => sum + grape.percentage, 0)
        if (cleaned.length > 0 && Math.abs(total - 100) <= 0.5) updateData.grape_composition = cleaned
      }

      if (labelImage) {
        updateData.label_image_base64 = await blobToBase64(labelImage)
        updateData.label_image_content_type = labelImage.type || 'image/jpeg'
      }

      const result = await patchJson(`/api/wines/${wine.id}`, updateData)
      if (!result) {
        setSaveError('Kunne ikke lagre endringene')
        return
      }
      setIsEditingOm(false)
      clearPendingLookup()
      setLookupMessage(null)
      setLabelImage(null)
      if (labelPreview) URL.revokeObjectURL(labelPreview)
      setLabelPreview(null)
      onWineUpdate?.()
    } catch (error) {
      console.error('Failed to update wine:', error)
      setSaveError('Kunne ikke lagre endringene')
    } finally {
      setIsSaving(false)
    }
  }

  const handleSaveDruer = async () => {
    setIsSaving(true)
    setSaveError(null)
    try {
      const cleaned = grapes
        .filter((g) => g.grape_variety.trim())
        .map((g) => ({ grape_variety: g.grape_variety.trim(), percentage: Number(g.percentage) }))
      const result = await patchJson(`/api/wines/${wine.id}`, {
        grape_composition: cleaned,
      })
      if (!result) {
        setSaveError('Kunne ikke lagre druvene (prosent bør summere til 100)')
        return
      }
      setIsEditingDruer(false)
      onWineUpdate?.()
    } catch (error) {
      console.error('Failed to update grapes:', error)
      setSaveError('Kunne ikke lagre druvene')
    } finally {
      setIsSaving(false)
    }
  }

  const handleSaveDrinkingWindow = async () => {
    setIsSaving(true)
    setSaveError(null)
    try {
      const updateData: any = {}
      if (drinkAfterDate) updateData.drink_after_date = drinkAfterDate
      if (drinkBeforeDate) updateData.drink_before_date = drinkBeforeDate
      const result = await patchJson(`/api/wines/${wine.id}`, updateData)
      if (!result) {
        setSaveError('Kunne ikke lagre drikkevindu')
        return
      }
      setIsEditingDrinkingWindow(false)
      onWineUpdate?.()
    } catch (error) {
      console.error('Failed to update drinking window:', error)
      setSaveError('Kunne ikke lagre drikkevindu')
    } finally {
      setIsSaving(false)
    }
  }

  const handleSaveVurdering = async () => {
    setIsSaving(true)
    setSaveError(null)
    try {
      const result = await patchJson(`/api/wines/${wine.id}`, {
        taste_dice: tasteDice,
        taste_verdict: tasteVerdict || null,
      })
      if (!result) {
        setSaveError('Kunne ikke lagre vurderingen')
        return
      }
      setIsEditingVurdering(false)
      onWineUpdate?.()
    } catch (error) {
      console.error('Failed to update taste assessment:', error)
      setSaveError('Kunne ikke lagre vurderingen')
    } finally {
      setIsSaving(false)
    }
  }

  const onLabelFile = async (file: File | null) => {
    if (labelPreview) URL.revokeObjectURL(labelPreview)
    if (!file) {
      setLabelImage(null)
      setLabelPreview(null)
      return
    }
    try {
      const compressed = await compressImage(file)
      setLabelImage(compressed)
      setLabelPreview(URL.createObjectURL(compressed))
    } catch (err: any) {
      setSaveError(err?.message || 'Kunne ikke lese bildet')
    }
  }

  return (
    <div className="wine-detail">
      {saveError && (
        <div className="text-sm mb-3" style={{ color: 'var(--danger)' }}>
          {saveError}
        </div>
      )}

      <WineLabelLightbox
        wineId={wine.id}
        imageUrl={!wine.has_label_image && wine.varenummer ? vinmonopoletImageUrl(wine.varenummer) : undefined}
        alt={`Etikett for ${wine.name}`}
        open={lightboxOpen}
        onClose={() => setLightboxOpen(false)}
      />

      {!isEditingOm && (
        <div className="wine-detail__hero">
          <WineLabelThumb
            key={`hero-thumb-${labelThumbKey}`}
            wineId={wine.id}
            enabled={Boolean(wine.has_label_image)}
            imageUrl={!wine.has_label_image && wine.varenummer ? vinmonopoletImageUrl(wine.varenummer) : undefined}
            alt={`Etikett for ${wine.name}`}
            className="entity-row__thumb--lg"
            onOpen={wine.has_label_image || wine.varenummer ? () => setLightboxOpen(true) : undefined}
          />
          <div>
            <h1 className="wine-detail__title">{wine.name}</h1>
            <p className="wine-detail__sub">
              {[wine.producer, wine.vintage].filter(Boolean).join(' · ') || '—'}
            </p>
            <p className="wine-detail__meta">
              {[wine.type, wine.country, wine.district].filter(Boolean).join(' · ') || 'Uten sted'}
              {wine.purchase_price != null ? ` · ${formatPrice(wine.purchase_price)}` : ''}
            </p>
          </div>
        </div>
      )}

      {showInventoryTracking && (
        <section className="wine-block">
          <div className="wine-block__head">
            <h2>Vinmonopolet</h2>
          </div>
          <p className="text-sm" style={{ color: 'var(--ink-soft)', marginBottom: '0.75rem' }}>
            Skriv varenummeret eller strekkoden fra flasken. Se over feltene og lagre.
          </p>
          <div className="flex flex-wrap gap-2">
            <input
              className="field-control"
              style={{ maxWidth: '16rem' }}
              value={lookupCode}
              onChange={(e) => setLookupCode(e.target.value)}
              placeholder="Varenummer eller strekkode"
              aria-label="Varenummer eller strekkode"
              disabled={lookupBusy || isSaving}
            />
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={fetchFromVinmonopolet}
              disabled={lookupBusy || isSaving}
            >
              {lookupBusy ? 'Henter…' : 'Hent fra Vinmonopolet'}
            </button>
          </div>
          {lookupMessage && (
            <p className="text-sm mt-2" style={{ color: 'var(--ink-soft)' }}>{lookupMessage}</p>
          )}
          {lookupError && (
            <p className="text-sm mt-2" style={{ color: 'var(--danger)' }}>{lookupError}</p>
          )}
        </section>
      )}

      <section className="wine-block">
        <div className="wine-block__head">
          <h2>Om</h2>
          {!isEditingOm && (
            <button type="button" className="btn btn--ghost btn--small" onClick={() => setIsEditingOm(true)}>
              Rediger
            </button>
          )}
        </div>

        {isEditingOm ? (
          <div className="space-y-4">
            <div className="wine-fields">
              <div>
                <label className="wine-field__label">Navn</label>
                <Input value={name} onChange={(e) => setName(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Produsent</label>
                <Input value={producer} onChange={(e) => setProducer(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Årgang</label>
                <Input type="number" value={vintage} onChange={(e) => setVintage(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Type</label>
                <select
                  value={type}
                  onChange={(e) => setType(e.target.value)}
                  className="field-control w-full"
                >
                  <option value="">Velg type</option>
                  <option value="Red">Rød</option>
                  <option value="White">Hvit</option>
                  <option value="Rose">Rosé</option>
                  <option value="Sparkling">Musserende</option>
                  <option value="Dessert">Dessert</option>
                  <option value="Fortified">Sterkvin</option>
                </select>
              </div>
              <div>
                <label className="wine-field__label">Kjøpspris</label>
                <Input
                  type="number"
                  step="0.01"
                  value={purchasePrice}
                  onChange={(e) => setPurchasePrice(e.target.value)}
                  placeholder="0.00"
                />
              </div>
            </div>

            <div className="wine-fields wine-fields--3">
              <div>
                <label className="wine-field__label">Land</label>
                <Input value={country} onChange={(e) => setCountry(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Distrikt</label>
                <Input value={district} onChange={(e) => setDistrict(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Underdistrikt</label>
                <Input value={subdistrict} onChange={(e) => setSubdistrict(e.target.value)} />
              </div>
            </div>

            <div className="space-y-2">
              <span className="wine-field__label">Etikettbilde</span>
              <div className="flex flex-wrap items-start gap-3">
                {labelPreview ? (
                  <img
                    src={labelPreview}
                    alt="Nytt etikettbilde"
                    className="entity-row__thumb entity-row__thumb--lg"
                  />
                ) : (
                  <WineLabelThumb
                    key={`edit-thumb-${labelThumbKey}`}
                    wineId={wine.id}
                    enabled={Boolean(wine.has_label_image)}
                    imageUrl={!wine.has_label_image && wine.varenummer ? vinmonopoletImageUrl(wine.varenummer) : undefined}
                    alt={`Etikett for ${wine.name}`}
                    className="entity-row__thumb--lg"
                    onOpen={wine.has_label_image || wine.varenummer ? () => setLightboxOpen(true) : undefined}
                  />
                )}
                <label className="btn btn--ghost btn--small cursor-pointer">
                  {wine.has_label_image || labelImage ? 'Bytt bilde' : 'Legg til bilde'}
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    className="hidden"
                    onChange={(e) => onLabelFile(e.target.files?.[0] ?? null)}
                  />
                </label>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn btn--primary" onClick={handleSaveOm} disabled={isSaving}>
                {isSaving ? 'Lagrer…' : 'Lagre'}
              </button>
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  resetOmFields()
                  setIsEditingOm(false)
                }}
                disabled={isSaving}
              >
                Avbryt
              </button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="wine-fields">
              <div>
                <span className="wine-field__label">Navn</span>
                <p className="wine-field__value">{wine.name}</p>
              </div>
              <div>
                <span className="wine-field__label">Produsent</span>
                <p className="wine-field__value">{wine.producer || '—'}</p>
              </div>
              <div>
                <span className="wine-field__label">Årgang</span>
                <p className="wine-field__value">{wine.vintage ?? '—'}</p>
              </div>
              <div>
                <span className="wine-field__label">Type</span>
                <p className="wine-field__value">{wine.type || '—'}</p>
              </div>
              <div>
                <span className="wine-field__label">Kjøpspris</span>
                <p className="wine-field__value">{formatPrice(wine.purchase_price)}</p>
              </div>
            </div>
            <div className="wine-fields wine-fields--3">
              <div>
                <span className="wine-field__label">Land</span>
                <p className="wine-field__value">{wine.country || '—'}</p>
              </div>
              <div>
                <span className="wine-field__label">Distrikt</span>
                <p className="wine-field__value">{wine.district || '—'}</p>
              </div>
              <div>
                <span className="wine-field__label">Underdistrikt</span>
                <p className="wine-field__value">{wine.subdistrict || '—'}</p>
              </div>
            </div>
          </div>
        )}
      </section>

      <section className="wine-block">
        <div className="wine-block__head">
          <h2>Drikkevindu</h2>
          {!isEditingDrinkingWindow && (
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={() => setIsEditingDrinkingWindow(true)}
            >
              {wine.drink_after_date || wine.drink_before_date ? 'Rediger' : 'Legg til'}
            </button>
          )}
        </div>
        {isEditingDrinkingWindow ? (
          <div className="space-y-4">
            <div className="wine-fields">
              <div>
                <label className="wine-field__label">Drikk etter</label>
                <Input type="date" value={drinkAfterDate} onChange={(e) => setDrinkAfterDate(e.target.value)} />
              </div>
              <div>
                <label className="wine-field__label">Drikk før</label>
                <Input type="date" value={drinkBeforeDate} onChange={(e) => setDrinkBeforeDate(e.target.value)} />
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn btn--primary" onClick={handleSaveDrinkingWindow} disabled={isSaving}>
                {isSaving ? 'Lagrer…' : 'Lagre'}
              </button>
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  setDrinkAfterDate(wine.drink_after_date || '')
                  setDrinkBeforeDate(wine.drink_before_date || '')
                  setIsEditingDrinkingWindow(false)
                }}
                disabled={isSaving}
              >
                Avbryt
              </button>
            </div>
          </div>
        ) : (
          <div>
            <span className="wine-field__label">Anbefalt periode</span>
            <p className="wine-field__value">{formatDrinkingWindow(wine.drink_after_date, wine.drink_before_date)}</p>
          </div>
        )}
      </section>

      <section className="wine-block">
        <div className="wine-block__head">
          <h2>Druer</h2>
          {!isEditingDruer && (
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={() => {
                const existing = (wine.grape_composition || []).map((g) => ({
                  grape_variety: g.grape_variety,
                  percentage: g.percentage,
                }))
                setGrapes(existing.length ? existing : [{ grape_variety: '', percentage: 0 }])
                setGrapeFormKey((k) => k + 1)
                setIsEditingDruer(true)
              }}
            >
              {wine.grape_composition?.length ? 'Rediger' : 'Legg til'}
            </button>
          )}
        </div>
        {isEditingDruer ? (
          <div className="space-y-4">
            <GrapeCompositionInput
              key={`grapes-${grapeFormKey}`}
              value={grapes}
              onChange={setGrapes}
              disabled={isSaving}
              showHeading={false}
            />
            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn btn--primary" onClick={handleSaveDruer} disabled={isSaving}>
                {isSaving ? 'Lagrer…' : 'Lagre'}
              </button>
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  setGrapes(
                    (wine.grape_composition || []).map((g) => ({
                      grape_variety: g.grape_variety,
                      percentage: g.percentage,
                    }))
                  )
                  setIsEditingDruer(false)
                }}
                disabled={isSaving}
              >
                Avbryt
              </button>
            </div>
          </div>
        ) : wine.grape_composition && wine.grape_composition.length > 0 ? (
          <div>
            {wine.grape_composition.map((gc) => (
              <div key={gc.id} className="wine-grape-row">
                <span>{gc.grape_variety}</span>
                <span className="wine-grape-row__pct">{gc.percentage}%</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="empty-state" style={{ padding: 0 }}>
            Ingen druer registrert
          </p>
        )}
      </section>

      <section className="wine-block">
        <div className="wine-block__head">
          <h2>Vurdering</h2>
          {!isEditingVurdering && (
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={() => {
                setTasteDice(wine.taste_dice ?? null)
                setTasteVerdict((wine.taste_verdict as TasteVerdict) || '')
                setIsEditingVurdering(true)
              }}
            >
              {wine.taste_dice != null || wine.taste_verdict ? 'Rediger' : 'Legg til'}
            </button>
          )}
        </div>
        {isEditingVurdering ? (
          <div className="space-y-4">
            <div>
              <span className="wine-field__label">Terningkast</span>
              <div className="taste-dice" role="group" aria-label="Terningkast">
                {[1, 2, 3, 4, 5, 6].map((n) => (
                  <button
                    key={n}
                    type="button"
                    className={`taste-dice__btn ${tasteDice === n ? 'is-active' : ''}`}
                    onClick={() => setTasteDice(n)}
                    disabled={isSaving}
                  >
                    {n}
                  </button>
                ))}
                {tasteDice != null && (
                  <button
                    type="button"
                    className="btn btn--ghost btn--small"
                    onClick={() => setTasteDice(null)}
                    disabled={isSaving}
                  >
                    Fjern
                  </button>
                )}
              </div>
            </div>
            <div>
              <span className="wine-field__label">Konklusjon</span>
              <div className="taste-verdicts" role="group" aria-label="Smaksvurdering">
                {TASTE_VERDICTS.map((v) => (
                  <button
                    key={v.value}
                    type="button"
                    className={`taste-verdict ${tasteVerdict === v.value ? 'is-active' : ''}`}
                    onClick={() => setTasteVerdict(v.value)}
                    disabled={isSaving}
                  >
                    {v.label}
                  </button>
                ))}
              </div>
              {tasteVerdict && (
                <button
                  type="button"
                  className="btn btn--ghost btn--small mt-2"
                  onClick={() => setTasteVerdict('')}
                  disabled={isSaving}
                >
                  Fjern konklusjon
                </button>
              )}
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn btn--primary" onClick={handleSaveVurdering} disabled={isSaving}>
                {isSaving ? 'Lagrer…' : 'Lagre'}
              </button>
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  setTasteDice(wine.taste_dice ?? null)
                  setTasteVerdict((wine.taste_verdict as TasteVerdict) || '')
                  setIsEditingVurdering(false)
                }}
                disabled={isSaving}
              >
                Avbryt
              </button>
            </div>
          </div>
        ) : wine.taste_dice != null || wine.taste_verdict ? (
          <div className="wine-fields">
            <div>
              <span className="wine-field__label">Terningkast</span>
              <p className="wine-field__value">{formatTasteDice(wine.taste_dice)}</p>
            </div>
            <div>
              <span className="wine-field__label">Konklusjon</span>
              <p className="wine-field__value">{tasteVerdictLabel(wine.taste_verdict)}</p>
            </div>
          </div>
        ) : (
          <p className="empty-state" style={{ padding: 0 }}>
            Ingen vurdering ennå
          </p>
        )}
      </section>

      {showInventoryTracking && (
        <section className="wine-block">
          <div className="wine-block__head">
            <h2>Passer til</h2>
          </div>
          <p className="wine-field__value">
            {(pendingFood && pendingFood.length > 0
              ? pendingFood
              : wine.food_pairings
            )?.map((food) => food.name).join(', ') || 'Ingen matparing lagret.'}
          </p>
          {pendingFood && pendingFood.length > 0 && (
            <p className="text-sm mt-2" style={{ color: 'var(--ink-soft)' }}>Ikke lagret ennå.</p>
          )}
        </section>
      )}

      {showInventoryTracking && (
        <section className="wine-block">
          <div className="wine-block__head">
            <h2>Beholdning</h2>
          </div>
          <InventoryTrackingSystemView
            wineId={wine.id}
            initialQuantity={wine.quantity ?? 0}
            onQuantityUpdate={onQuantityUpdate}
          />
        </section>
      )}

      {showInventoryTracking && (
        <section className="wine-block">
          <div className="wine-block__head">
            <h2>Slett vin</h2>
          </div>
          {confirmDelete ? (
            <div className="space-y-3">
              <p className="wine-field__value">{deletePrompt(wine.name, wine.quantity)}</p>
              <div className="flex flex-wrap gap-2">
                <button type="button" className="btn btn--danger" onClick={handleDelete} disabled={deleting}>
                  {deleting ? 'Sletter…' : 'Slett'}
                </button>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => setConfirmDelete(false)}
                  disabled={deleting}
                >
                  Avbryt
                </button>
              </div>
            </div>
          ) : (
            <button type="button" className="btn btn--ghost" onClick={() => setConfirmDelete(true)}>
              Slett vin
            </button>
          )}
          {deleteError && (
            <p className="text-sm mt-2" style={{ color: 'var(--danger)' }}>{deleteError}</p>
          )}
        </section>
      )}
    </div>
  )
}

function deletePrompt(name: string, quantity?: number | null): string {
  const bottles = quantity ?? 0
  if (bottles > 1) return `Slette ${name}? ${bottles} flasker slettes med vinen.`
  if (bottles === 1) return `Slette ${name}? 1 flaske slettes med vinen.`
  return `Slette ${name}? Vinen fjernes fra samlingen.`
}
