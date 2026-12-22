import { Plus } from 'lucide-react'
import { useId, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { usePreview } from './hooks'
import { messages } from './messages'
import { draftSets, issueText, loadText, previewStatus, setTypeText } from './notation-format'
import type { LoadingConvention, NotationSetsResult } from './types'
import { Feedback } from './ui'
import type { SetDraft } from './workout-draft'

const copy = messages.workout.quickEntry

/** Notebook notation for one exercise. Sets are added to the draft only on request. */
export function QuickEntry({ convention, onAdd }: {
  convention: LoadingConvention
  onAdd: (sets: SetDraft[]) => void
}) {
  const [text, setText] = useState('')
  const [added, setAdded] = useState<number | null>(null)
  const hintId = useId()
  const statusId = useId()
  const body = text.trim() ? { text, loading_convention: convention } : null
  const preview = usePreview<NotationSetsResult>('/notation/sets', body, 200)
  const result = preview.data
  const sets = result && !result.has_errors ? result.sets : []
  const ready = sets.length > 0

  function add() {
    if (!ready) return
    onAdd(draftSets(sets))
    setAdded(sets.length)
    setText('')
  }

  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      event.preventDefault()
      add()
    }
  }

  return (
    <div className="quick-entry">
      <label>{copy.label}
        <textarea rows={2} value={text} spellCheck={false} autoCapitalize="off" autoCorrect="off"
          aria-describedby={`${hintId} ${statusId}`} onKeyDown={keyDown}
          onChange={(event) => { setText(event.currentTarget.value); setAdded(null) }} />
      </label>
      <p id={hintId} className="hint">{copy.hint}</p>
      <p id={statusId} className="quick-entry-status" role="status">
        {body === null ? (added === null ? '' : copy.added(added))
          : preview.pending ? copy.reading : result ? previewStatus(result) : ''}
      </p>
      <Feedback text={preview.error} error />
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
      <button type="button" className="button secondary" disabled={!ready} onClick={add}>
        <Plus size={17} aria-hidden="true" />{copy.add(sets.length)}
      </button>
    </div>
  )
}
