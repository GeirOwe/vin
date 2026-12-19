import { useEffect, useRef, useState } from 'react'
import { Input } from './ui/input'
import { Label } from './ui/label'

export type PricingQuantity = {
  purchase_price?: number | null
  quantity?: number | null
}

export type PricingQuantityInputProps = {
  value?: PricingQuantity
  onChange: (pq: PricingQuantity) => void
  disabled?: boolean
  currencySymbol?: string
  fields?: 'both' | 'price' | 'quantity'
  compact?: boolean
}

function debounce<T extends (...args: any[]) => void>(fn: T, delay: number) {
  let id: number | undefined
  return (...args: Parameters<T>) => {
    if (id) window.clearTimeout(id)
    id = window.setTimeout(() => fn(...args), delay)
  }
}

function formatCurrency(value: string, symbol: string) {
  if (value === '') return ''
  const parts = value.split('.')
  let whole = parts[0].replace(/[^0-9]/g, '')
  let frac = parts[1]?.replace(/[^0-9]/g, '').slice(0, 2) ?? ''
  if (whole.length > 1) whole = whole.replace(/^0+/, '') || '0'
  return frac ? `${symbol}${whole}.${frac}` : `${symbol}${whole}`
}

function parseCurrency(value: string) {
  const clean = value.replace(/[^0-9.]/g, '')
  if (!clean) return null
  const num = Number(clean)
  return Number.isFinite(num) ? num : null
}

export function PricingQuantityInput({
  value,
  onChange,
  disabled,
  currencySymbol = '',
  fields = 'both',
  compact = false,
}: PricingQuantityInputProps) {
  const showPrice = fields !== 'quantity'
  const showQuantity = fields !== 'price'
  const [priceInput, setPriceInput] = useState<string>(
    value?.purchase_price != null ? `${currencySymbol}${value.purchase_price.toFixed(2)}` : ''
  )
  const [qtyInput, setQtyInput] = useState<string>(
    value?.quantity != null ? String(value.quantity) : showQuantity ? '1' : ''
  )

  const [errors, setErrors] = useState<Record<string, string | null>>({})

  const debouncedEmit = useRef(
    debounce((pq: PricingQuantity) => onChange(pq), 150)
  )

  useEffect(() => {
    const errs: Record<string, string | null> = {}

    const parsedPrice = parseCurrency(priceInput ?? '')
    if (showPrice && priceInput !== '') {
      if (parsedPrice == null || parsedPrice < 0) errs.purchase_price = 'Pris må være et positivt tall'
      const decimals = priceInput.split('.')[1]
      if (decimals && decimals.replace(/[^0-9]/g, '').length > 2) errs.purchase_price = 'Maks 2 desimaler'
    }

    if (showQuantity && qtyInput !== '') {
      if (!/^\d+$/.test(qtyInput)) errs.quantity = 'Antall må være et positivt heltall'
      else if (Number(qtyInput) <= 0) errs.quantity = 'Antall må være større enn null'
    }

    setErrors(errs)

    if (Object.keys(errs).length === 0) {
      const next: PricingQuantity = {}
      if (showPrice) next.purchase_price = priceInput === '' ? undefined : parsedPrice
      if (showQuantity) next.quantity = qtyInput === '' ? undefined : Number(qtyInput)
      debouncedEmit.current(next)
    }
  }, [priceInput, qtyInput, showPrice, showQuantity])

  return (
    <div className={compact ? 'entry-qty' : showPrice && showQuantity ? 'grid grid-cols-1 md:grid-cols-2 gap-4' : 'grid gap-4'}>
      {showPrice && (
        <div className="grid gap-1">
          <Label htmlFor="purchase_price">Kjøpspris</Label>
          <Input
            id="purchase_price"
            placeholder="0.00"
            value={priceInput}
            onChange={e => setPriceInput(formatCurrency(e.target.value, currencySymbol))}
            disabled={disabled}
            inputMode="decimal"
            aria-invalid={!!errors.purchase_price}
            aria-describedby={errors.purchase_price ? 'purchase_price-error' : undefined}
          />
          {errors.purchase_price ? (
            <span id="purchase_price-error" className="field__error">{errors.purchase_price}</span>
          ) : null}
        </div>
      )}

      {showQuantity && (
        <div className={compact ? 'entry-qty__field' : 'grid gap-1'}>
          <Label htmlFor="quantity">Antall</Label>
          <Input
            id="quantity"
            className={compact ? 'entry-qty__input' : undefined}
            placeholder="1"
            value={qtyInput}
            onChange={e => setQtyInput(e.target.value.replace(/[^0-9]/g, ''))}
            disabled={disabled}
            inputMode="numeric"
            aria-invalid={!!errors.quantity}
            aria-describedby={errors.quantity ? 'quantity-error' : undefined}
          />
          {errors.quantity ? (
            <span id="quantity-error" className="field__error">{errors.quantity}</span>
          ) : null}
        </div>
      )}
    </div>
  )
}
