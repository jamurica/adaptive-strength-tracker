import { useState } from 'react'
import { cardioDraft, draftValues } from './cardio-format'
import type { CardioDraft } from './cardio-format'
import { labels, messages } from './messages'
import type { CardioKind } from './types'
import { Options } from './ui'

const copy = messages.cardio

export interface CardioValues {
  kind: CardioKind | null
  duration_s: number | null
  distance_m: number | null
}

/**
 * The kind, the time in parts and the distance, for the form and the notebook preview. The fields keep
 * the text that is typed, so give the component another `key` to put other values in.
 */
export function CardioFields({ values, onChange, name = '' }: {
  values: CardioValues
  onChange: (values: CardioValues) => void
  /** Tells the fields of several entries on one page apart. */
  name?: string
}) {
  const [draft, setDraft] = useState(() => cardioDraft(values.duration_s, values.distance_m, values.kind))
  const labelled = (text: string) => name ? copy.fieldFor(text, name) : undefined

  function update(change: Partial<CardioDraft>) {
    const next = { ...draft, ...change }
    setDraft(next)
    onChange({ kind: values.kind, ...draftValues(next, values.kind) })
  }

  function chooseKind(kind: CardioKind) {
    // The distance stays the same when its unit changes.
    setDraft({ ...draft, distance: cardioDraft(null, values.distance_m, kind).distance })
    onChange({ ...values, kind })
  }

  const part = (key: 'hours' | 'minutes' | 'seconds', max: number) => (
    <label>{copy.fields[key]}
      <input type="number" min="0" max={max} step="1" inputMode="numeric" value={draft[key]} aria-label={labelled(copy.fields[key])}
        onChange={(event) => update({ [key]: event.currentTarget.value })} />
    </label>
  )
  const pool = values.kind === 'pool'
  const distance = pool ? copy.fields.metres : copy.fields.kilometres
  return (
    <div className="cardio-fields">
      <label>{copy.fields.kind}
        <select required value={values.kind ?? ''} aria-label={labelled(copy.fields.kind)}
          onChange={(event) => chooseKind(event.currentTarget.value as CardioKind)}>
          {values.kind === null && <option value="" disabled>{copy.chooseKind}</option>}
          <Options labels={labels.cardioKind} />
        </select>
      </label>
      <div className="cardio-time">
        {part('hours', 24)}
        {part('minutes', 999)}
        {part('seconds', 59)}
      </div>
      <label>{distance}
        <input type="number" min="0" max={pool ? 1_000_000 : 1000} step={pool ? 1 : 0.001} inputMode="decimal" value={draft.distance}
          aria-label={labelled(distance)} onChange={(event) => update({ distance: event.currentTarget.value })} />
      </label>
    </div>
  )
}
