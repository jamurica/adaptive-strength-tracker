import { Plus } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { NARROW, usePreview } from './hooks'
import { messages } from './messages'
import { draftSets, issueText, loadText, previewStatus, setTypeText } from './notation-format'
import type { LoadingConvention, NotationSetsResult } from './types'
import { ResourceFeedback } from './ui'
import type { SetDraft } from './workout-draft'

const copy = messages.workout.quickEntry

/**
 * Notebook notation for one exercise. Sets are added to the draft only on request, so text that is
 * still in the field stops the form around it from being saved without these sets.
 */
export function QuickEntry({ convention, onAdd, onWaiting, autoFocus = false }: {
  convention: LoadingConvention
  onAdd: (sets: SetDraft[]) => void
  onWaiting: (waiting: boolean) => void
  autoFocus?: boolean
}) {
  const field = useRef<HTMLTextAreaElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const [text, setText] = useState('')
  const [added, setAdded] = useState<number | null>(null)
  const hintId = useId()
  const statusId = useId()
  const body = text.trim() ? { text, loading_convention: convention } : null
  const preview = usePreview<NotationSetsResult>('/notation/sets', body, 200)
  const result = preview.data
  const sets = result && !result.has_errors ? result.sets : []
  const ready = sets.length > 0
  const waiting = body !== null
  // Ctrl+Enter pressed before the preview was read. The sets are added as soon as it is.
  const wanted = useRef(false)
  useEffect(() => { field.current?.setCustomValidity(waiting ? copy.notAdded : '') }, [waiting])

  // The sets just added push the field out of sight.
  useEffect(() => {
    if (added !== null && document.activeElement === field.current) field.current?.scrollIntoView({ block: 'center' })
  }, [added])

  function change(value: string) {
    setText(value)
    wanted.current = false
    if (Boolean(value.trim()) !== waiting) onWaiting(!waiting)
  }

  function add() {
    if (!ready) return
    onAdd(draftSets(sets))
    setAdded(sets.length)
    change('')
    // The button is disabled now and would lose the focus. A phone would open its keyboard.
    if (document.activeElement === button.current && !window.matchMedia(NARROW).matches) field.current?.focus()
  }

  useEffect(() => {
    if (!wanted.current || preview.pending) return
    wanted.current = false
    add()
  })

  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      event.preventDefault()
      if (preview.pending) wanted.current = true
      else add()
    }
  }

  return (
    <div className="quick-entry">
      <label>{copy.label}
        <textarea ref={field} rows={2} value={text} autoFocus={autoFocus} spellCheck={false} autoCapitalize="off" autoCorrect="off"
          aria-describedby={`${hintId} ${statusId}`} onKeyDown={keyDown}
          onChange={(event) => { change(event.currentTarget.value); setAdded(null) }} />
      </label>
      <p id={hintId} className="hint">{copy.hint}</p>
      <p id={statusId} className="quick-entry-status" role="status">
        {body === null ? (added === null ? '' : copy.added(added))
          : preview.pending ? copy.reading : result ? previewStatus(result) : ''}
      </p>
      {preview.error !== null && <ResourceFeedback {...preview} />}
      {result && result.issues.length > 0 && (
        <ul className="notation-issues">
          {result.issues.map((issue, index) => (
            <li key={`${issue.start}-${issue.code}-${index}`} className={issue.severity}>{issueText(issue)}</li>
          ))}
        </ul>
      )}
      {ready && (
        <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.previewLabel}>
          <table className="data-table quick-entry-table">
            <thead>
              <tr>
                <th scope="col">{copy.columns.set}</th>
                <th scope="col">{copy.columns.load}</th>
                <th scope="col">{copy.columns.reps}</th>
                <th scope="col">{copy.columns.rir}</th>
                <th scope="col">{copy.columns.failure}</th>
                <th scope="col">{copy.columns.type}</th>
                <th scope="col">{copy.columns.notes}</th>
              </tr>
            </thead>
            <tbody>
              {sets.map((set, index) => (
                <tr key={index}>
                  <th scope="row">{index + 1}</th>
                  <td>{loadText(set.weight_kg, convention)}</td>
                  <td>{set.repetitions}</td>
                  <td>{set.rir ?? ''}</td>
                  <td>{set.muscular_failure ? messages.notation.failure : ''}</td>
                  <td>{setTypeText(set)}</td>
                  <td>{set.notes ?? ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <button ref={button} type="button" className="button secondary" disabled={!ready} onClick={add}>
        <Plus size={17} aria-hidden="true" />{copy.add(sets.length)}
      </button>
    </div>
  )
}
