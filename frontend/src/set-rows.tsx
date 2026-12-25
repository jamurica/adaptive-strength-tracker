import { Ellipsis, Plus, Trash2 } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { NARROW } from './hooks'
import { labels, messages } from './messages'
import type { LoadingConvention } from './types'
import { Options } from './ui'
import { emptySet, hasDetails, isBlank } from './workout-draft'
import type { SetDraft } from './workout-draft'

const copy = messages.workout

function SetRow({
  set, index, convention, rirHintId, onChange, onRemove, onNext,
}: {
  set: SetDraft
  index: number
  convention: LoadingConvention
  rirHintId: string
  onChange: (set: SetDraft) => void
  onRemove: () => void
  onNext: () => void
}) {
  const [open, setOpen] = useState(false)
  const bodyweight = convention === 'bodyweight'
  const filled = hasDetails(set)
  const failure = set.muscular_failure === null ? '' : String(set.muscular_failure)

  function keyDown(event: KeyboardEvent<HTMLFieldSetElement>) {
    if (event.key !== 'Enter' || !(event.target instanceof HTMLInputElement)) return
    event.preventDefault()
    // "-" or "8e" is no number yet and gives an empty value, but something was typed.
    const unfinished = [...event.currentTarget.querySelectorAll('input')].find((field) => field.validity.badInput)
    if (unfinished) {
      unfinished.focus()
      unfinished.reportValidity()
      return
    }
    // First what the set still needs, then the next set.
    const missing = isBlank(set) ? undefined : [...event.currentTarget.querySelectorAll<HTMLInputElement>('input:required')]
      .find((field) => !field.value && field !== event.target)
    if (missing) missing.focus()
    else onNext()
  }

  return (
    <fieldset className={`set-row${open || filled ? ' open' : ''}`} data-set={set.key} onKeyDown={keyDown}>
      <legend className="sr-only">{copy.set(index + 1)}</legend>
      <span className="set-number" aria-hidden="true">{index + 1}</span>
      <label><span className="sr-only">{copy.weight}</span>
        <input type="number" step="any" min="0" inputMode="decimal" disabled={bodyweight}
          value={bodyweight ? '' : set.weight_kg}
          required={!bodyweight && convention !== 'unknown' && set.status !== 'planned'}
          onChange={(event) => onChange({ ...set, weight_kg: event.currentTarget.value })} />
      </label>
      <label><span className="sr-only">{copy.repetitions}</span>
        <input type="number" step="1" min={set.status === 'completed' ? 1 : 0} inputMode="numeric"
          value={set.repetitions} required={set.status === 'completed'}
          onChange={(event) => onChange({ ...set, repetitions: event.currentTarget.value })} />
      </label>
      <label><span className="sr-only">{copy.rir}</span>
        <input type="number" step="0.5" min="0" max="10" inputMode="decimal" value={set.rir}
          aria-describedby={rirHintId} onChange={(event) => onChange({ ...set, rir: event.currentTarget.value })} />
      </label>
      {/* A filled detail is never folded, so there is nothing to open then. */}
      {!filled && (
        <button type="button" className="icon-button set-more" aria-label={copy.setDetails} aria-expanded={open} onClick={() => setOpen(!open)}>
          <Ellipsis size={17} aria-hidden="true" />
        </button>
      )}
      {/* Beside the other fields where there is room, else on a second line (styles.css). */}
      {/* Emptying the last filled field must not fold the line under the cursor. */}
      <div className="set-details" onFocus={() => setOpen(true)}>
        <label><span>{copy.setType}</span>
          <select value={set.set_type} data-usual={set.set_type === 'working'}
            onChange={(event) => onChange({ ...set, set_type: event.currentTarget.value as SetDraft['set_type'] })}>
            <Options labels={labels.setType} />
          </select>
        </label>
        <label><span>{copy.setStatus}</span>
          <select value={set.status} data-usual={set.status === 'completed'}
            onChange={(event) => onChange({ ...set, status: event.currentTarget.value as SetDraft['status'] })}>
            <Options labels={labels.setStatus} />
          </select>
        </label>
        <label><span>{copy.failure}</span>
          <select value={failure} data-usual={failure === ''} onChange={(event) => {
            const value = event.currentTarget.value
            onChange({ ...set, muscular_failure: value === '' ? null : value === 'true' })
          }}>
            <option value="">{messages.unknown}</option>
            <option value="true">{copy.yes}</option>
            <option value="false">{copy.no}</option>
          </select>
        </label>
        <label><span>{copy.setNotes}</span>
          <input value={set.notes ?? ''} title={set.notes ?? undefined}
            onChange={(event) => onChange({ ...set, notes: event.currentTarget.value })} />
        </label>
      </div>
      <button type="button" className="icon-button set-remove" aria-label={copy.removeSet} onClick={onRemove}>
        <Trash2 size={17} aria-hidden="true" />
      </button>
    </fieldset>
  )
}

/** The sets of one exercise, one in a row. `onDone` follows Enter in an empty last set. */
export function SetRows({ sets, convention, onChange, onDone }: {
  sets: SetDraft[]
  convention: LoadingConvention
  onChange: (sets: SetDraft[]) => void
  onDone: () => void
}) {
  const section = useRef<HTMLDivElement>(null)
  const addButton = useRef<HTMLButtonElement>(null)
  // The set that takes the focus once it is on the page. On a phone that would open the keyboard.
  const focusNext = useRef<string | null>(null)
  const rirHintId = useId()

  function focusSet(key: string) {
    const field = section.current?.querySelector<HTMLInputElement>(`[data-set="${key}"] input:not(:disabled)`)
    field?.focus()
    field?.select()
  }

  useEffect(() => {
    if (focusNext.current === null) return
    focusSet(focusNext.current)
    focusNext.current = null
  }, [sets])

  const isPhone = () => window.matchMedia(NARROW).matches

  function add(focus: boolean) {
    const set = emptySet()
    if (focus) focusNext.current = set.key
    onChange([...sets, set])
  }

  function remove(index: number) {
    const neighbour = sets[index + 1] ?? sets[index - 1]
    if (neighbour && !isPhone()) focusNext.current = neighbour.key
    else addButton.current?.focus()
    onChange(sets.filter((_, position) => position !== index))
  }

  function goOn(index: number) {
    if (sets[index + 1]) focusSet(sets[index + 1].key)
    else if (!isBlank(sets[index])) add(true)
    else {
      onChange(sets.slice(0, -1))
      onDone()
    }
  }

  return (
    <>
      {sets.length > 0 && (
        <div className="sets" ref={section}>
          <div className="set-row set-head" aria-hidden="true">
            <span>{copy.columns.set}</span><span>{copy.weight}</span><span>{copy.repetitions}</span><span>{copy.rir}</span>
            <div className="set-details">
              <span>{copy.columns.type}</span><span>{copy.columns.status}</span><span>{copy.columns.failure}</span><span>{copy.columns.notes}</span>
            </div>
          </div>
          {sets.map((set, index) => (
            <SetRow key={set.key} set={set} index={index} convention={convention} rirHintId={rirHintId}
              onChange={(updated) => onChange(sets.map((row) => row.key === set.key ? updated : row))}
              onRemove={() => remove(index)} onNext={() => goOn(index)} />
          ))}
          <p id={rirHintId} className="sr-only">{copy.effort}</p>
        </div>
      )}
      <div className="set-actions">
        <button ref={addButton} type="button" className="button secondary" onClick={() => add(!isPhone())}><Plus size={17} aria-hidden="true" />{copy.addSet}</button>
        {sets.length > 0 && <p className="hint">{copy.rowsHint}</p>}
      </div>
    </>
  )
}
