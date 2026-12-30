import { useId, useState } from 'react'
import { CardioFields } from './cardio-fields'
import { distanceText, durationText, paceText, valuesText } from './cardio-format'
import { formatDate } from './dates'
import { labels, messages } from './messages'
import { issueText } from './notation-format'
import { cardioValues, chooseCardio } from './notebook-format'
import type { NotebookChoices } from './notebook-format'
import type { NotebookCardioPreview } from './types'

const copy = messages.notebook.cardio
/** What was read can be right all the same, such as the time of "Bike 10 min level 5". */
const CONFIRMED: NotebookCardioPreview['question'][] = ['unlikely_speed', 'pace_differs', 'unread_number', 'several_values']

/** One cardio line: what was read, what is asked, and the values to correct. */
export function CardioCard({ entry, choices, onChange }: {
  entry: NotebookCardioPreview
  choices: NotebookChoices
  onChange: (choices: NotebookChoices) => void
}) {
  const headingId = useId()
  // The fields keep what is typed. A reading that is picked puts its values in by a new key.
  const [picked, setPicked] = useState(0)
  const choice = choices.cardio[entry.index]
  const include = choice?.include ?? entry.include
  const values = cardioValues(entry, choices)
  const day = choice?.performed_on ?? entry.performed_on
  const change = (next: Parameters<typeof chooseCardio>[2]) => onChange(chooseCardio(choices, entry.index, next))
  const known = valuesText(entry, entry.kind)
  return (
    <article className={`panel notebook-workout ${include ? '' : 'excluded'}`} aria-labelledby={headingId}>
      <header className="notebook-workout-heading">
        <h3 id={headingId}>{copy.heading(values.kind ? labels.cardioKind[values.kind] : copy.unknownKind, day ? formatDate(day) : null)}</h3>
        <label className="checkbox">
          <input type="checkbox" checked={include} onChange={(event) => change({ include: event.currentTarget.checked })} />
          {copy.include}
        </label>
      </header>
      {entry.duplicate && <p className="notebook-duplicate">{copy.duplicate[entry.duplicate]}</p>}
      <p className="muted">{copy.line(entry.line, entry.text)}</p>
      {!entry.question && known && <p className="cardio-read"><strong>{known}</strong></p>}
      {entry.note && <p className="muted">{copy.note(entry.note)}</p>}
      {entry.question && (
        <div className="cardio-question">
          <p>{copy.questions[entry.question]}</p>
          {entry.pace && <p>{paceText(entry.pace)}</p>}
          <div className="actions">
            {entry.readings.map((reading, index) => (
              <button key={index} type="button" className="button secondary small" onClick={() => {
                change({ duration_s: reading.duration_s, distance_m: reading.distance_m })
                setPicked(picked + 1)
              }}>{valuesText(reading, values.kind)}</button>
            ))}
            {CONFIRMED.includes(entry.question) && (values.duration_s !== null || values.distance_m !== null) && (
              <button type="button" className="button secondary small"
                onClick={() => change({ duration_s: values.duration_s, distance_m: values.distance_m })}>
                {copy.keep([
                  values.duration_s !== null && durationText(values.duration_s),
                  values.distance_m !== null && distanceText(values.distance_m, values.kind),
                ].filter(Boolean).join(' · '))}
              </button>
            )}
          </div>
        </div>
      )}
      {entry.issues.length > 0 && (
        <ul className="notation-issues">
          {entry.issues.map((issue) => <li key={issue.code} className={issue.severity}>{issueText(issue)}</li>)}
        </ul>
      )}
      <CardioFields key={picked} values={values} name={copy.fieldName(entry.line)} onChange={(next) => change({
        ...(next.kind && next.kind !== values.kind ? { kind: next.kind } : {}),
        ...(next.duration_s !== values.duration_s || next.distance_m !== values.distance_m
          ? { duration_s: next.duration_s, distance_m: next.distance_m } : {}),
      })} />
      <label className="cardio-date">{messages.notebook.date}
        <input type="date" value={day ?? ''} aria-label={messages.cardio.fieldFor(messages.notebook.date, copy.fieldName(entry.line))}
          onChange={(event) => change({ performed_on: event.currentTarget.value || undefined })} />
      </label>
    </article>
  )
}
