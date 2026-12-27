import { useId, useState } from 'react'
import { formatDate } from './dates'
import { usePreview } from './hooks'
import { messages, planLabels } from './messages'
import { draftOfText, hintsInput, nameKey } from './plan-draft'
import { PlanHintsNote } from './plan-hints'
import { loadText } from './progression-format'
import type { PlanHints, PlanTextIssue, PlanTextLine, PlanTextRead } from './types'
import { ResourceFeedback } from './ui'

const copy = messages.myPlan.paste

const issueLine = (issue: PlanTextIssue) => copy.issue(issue.line, issue.token, issue.message)

/** "4 × 5–8 · target 100 kg": the range is always the one that was read, so 3x10 shows 8–10. */
function readLine(item: PlanTextLine): string {
  const { sets, rep_min: low, rep_max: high, target_load_kg: target, start_load_kg: start } = item
  const range = low !== null && high !== null
  const parts = [
    sets !== null && range ? copy.setsReps(sets, low, high)
      : sets !== null ? copy.sets(sets) : range ? copy.reps(low, high) : copy.open_values,
  ]
  const convention = item.loading_convention ?? 'total'
  if (target !== null) parts.push(copy.target(loadText(target, convention), item.target_by && formatDate(item.target_by)))
  if (start !== null) parts.push(copy.start(loadText(start, convention)))
  return parts.join(' · ')
}

function ReadName({ item, onPick }: { item: PlanTextLine; onPick: (id: string) => void }) {
  if (item.muscle) return <strong>{planLabels.anyExercise(planLabels.muscle[item.muscle])}</strong>
  if (item.match !== 'uncertain') {
    return item.exercise_name ? <strong>{item.exercise_name}</strong> : (
      <span><strong>{item.name}</strong> <span className="open-name">{copy.unknown}</span></span>
    )
  }
  return (
    <label className="open-name">{copy.which(item.name)}
      <select value={item.exercise_id ?? ''} onChange={(event) => onPick(event.currentTarget.value)}>
        <option value="">{copy.choose}</option>
        {item.candidates.map((candidate) => <option key={candidate.id} value={candidate.id}>{candidate.name}</option>)}
      </select>
    </label>
  )
}

/** Text of a plan beside what AST read in it. Nothing is saved here: it only fills in the form. */
export function PlanPaste({ replaces, onUse, onClose }: {
  /** The form has entries that the text would replace. */
  replaces: boolean
  onUse: (read: PlanTextRead) => void
  onClose: () => void
}) {
  const [text, setText] = useState('')
  const [picked, setPicked] = useState<Record<string, { name: string; exercise_id: string }>>({})
  const hintId = useId()
  const names = Object.values(picked)
  const preview = usePreview<PlanTextRead>('/plans/parse', text.trim() ? { text, names } : null, 250)
  const read = preview.latest
  const hints = usePreview<PlanHints>('/plans/hints', read && read.modules.length > 0 ? hintsInput(draftOfText(read, ''), null, []) : null, 250)
  const wrong = new Set(read?.issues.filter((issue) => issue.severity === 'error').map((issue) => issue.line))
  const errors = wrong.size
  const open = read?.modules.flatMap((module) => module.items).filter((item) => !item.muscle && !item.exercise_id).length ?? 0
  return (
    <section className="panel editor-section plan-paste" aria-labelledby="plan-paste">
      <h2 id="plan-paste">{copy.title}</h2>
      <div className="plan-paste-columns">
        <div>
          <label>{copy.label}
            <textarea rows={16} value={text} autoFocus spellCheck={false} autoCapitalize="off" autoCorrect="off"
              placeholder={copy.placeholder} aria-describedby={hintId} onChange={(event) => setText(event.currentTarget.value)} />
          </label>
          <p id={hintId} className="hint">{copy.hint}</p>
        </div>
        <div className="plan-read" aria-live="polite" aria-busy={preview.pending}>
          <h3>{copy.read}</h3>
          {!read && preview.error === null && <p className="muted">{preview.pending ? copy.reading : copy.nothing}</p>}
          {preview.error !== null && <ResourceFeedback {...preview} />}
          {read && (
            <>
              {read.order.length > 0 && <p>{copy.order([...read.order, read.order[0]].join(' → '))}</p>}
              {read.issues.length > 0 && (
                <ul className="notation-issues">
                  {read.issues.map((issue, index) => (
                    <li key={`${issue.line}-${issue.code}-${index}`} className={issue.severity === 'error' ? 'error' : 'warning'}>{issueLine(issue)}</li>
                  ))}
                </ul>
              )}
              {read.modules.map((module) => (
                <div key={module.line} className="plan-read-module">
                  <h4>{module.label}{module.name && ` ${module.name}`}</h4>
                  <ol>
                    {module.items.map((item) => (
                      <li key={item.line}>
                        <ReadName item={item} onPick={(id) => setPicked((current) => {
                          const others = { ...current }
                          delete others[nameKey(item.name)]
                          return id ? { ...others, [nameKey(item.name)]: { name: item.name, exercise_id: id } } : others
                        })} />
                        <span className="muted">{wrong.has(item.line) ? copy.written(item.written) : readLine(item)}</span>
                      </li>
                    ))}
                  </ol>
                </div>
              ))}
              {errors === 0 && hints.latest && <PlanHintsNote found={hints.latest} />}
            </>
          )}
        </div>
      </div>
      <div className="actions">
        <button type="button" className="button primary" disabled={!read || preview.pending || preview.error !== null || errors > 0 || read.modules.length === 0}
          onClick={() => { if (read) onUse(read) }}>{copy.use}</button>
        <button type="button" className="button secondary" onClick={onClose}>{messages.cancel}</button>
        <p className="hint" role="status">
          {read && !preview.pending && (errors > 0 ? copy.errors(errors) : open > 0 ? copy.open_names(open) : copy.ready)}
          {replaces && ` ${copy.replaces}`}
        </p>
      </div>
    </section>
  )
}
