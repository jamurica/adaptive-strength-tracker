import { useId, useState } from 'react'
import { CountedResult } from './counted-as'
import { formatDate } from './dates'
import { useResource } from './hooks'
import { messages } from './messages'
import { links } from './navigation'
import { NextWorkoutSummary } from './next-summary'
import { itemOutcomeText, planOutcomeText } from './planning-format'
import { formatRecordValue, headlineRecords, recordLabel } from './records-format'
import type { WorkoutProposal, WorkoutRecords } from './types'
import { ResourceFeedback } from './ui'
import { useCounted } from './use-counted'

const copy = messages.result

function NewRecords({ data }: { data: WorkoutRecords }) {
  const improved = data.exercises.map((entry) => ({ ...entry, headline: headlineRecords(entry.records) }))
    .filter((entry) => entry.headline.length > 0)
  // The same exercise with other equipment has its own results, so the equipment is named too.
  const first = data.exercises.filter((entry) => entry.first_time)
    .map((entry) => copy.firstOf(entry.exercise_name, entry.group.equipment_name))
  return (
    <>
      <h4>{copy.records}</h4>
      {improved.length === 0 && <p className="muted">{copy.noRecords}</p>}
      <ul className="result-list">
        {improved.map(({ exercise_name: name, group, headline }) => (
          <li key={[group.exercise_id, group.equipment_id, group.loading_convention, group.execution].join('|')}>
            <a className="text-link" href={links.records(group.exercise_id)} aria-label={copy.allRecords(name)}>{name}</a>
            <ul>
              {headline.map((record) => (
                <li key={`${record.metric}-${record.at_weight_kg}-${record.at_repetitions}`}>
                  {copy.record(recordLabel(record, group), formatRecordValue(record.value, record.unit),
                    formatRecordValue(record.previous!.value, record.unit), formatDate(record.previous!.performed_on))}
                  {record.kind === 'estimated' && <> <span className="kind-badge estimated">{messages.records.kind.estimated}</span></>}
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
      {first.length > 0 && <p className="muted">{copy.firstTime(first.join(', '))}</p>}
    </>
  )
}

/** One saved workout: what it was in the plan, what became of the proposal, and the records it set. */
function OneResult({ id, proposals, counted, onCounted }: {
  id: string
  proposals: WorkoutProposal[] | null
  counted: ReturnType<typeof useCounted>
  onCounted: () => void
}) {
  const records = useResource<WorkoutRecords>(`/workouts/${encodeURIComponent(id)}/records`)
  const { data } = records
  const proposal = proposals?.find((item) => item.outcome?.workout_id === id)
  const headingId = useId()
  if (!data) return <ResourceFeedback {...records} />
  return (
    <article className="result-workout" aria-labelledby={headingId}>
      <h3 id={headingId}>{copy.heading(data.title, formatDate(data.performed_on))}</h3>
      <CountedResult id={id} result={counted} onChanged={onCounted} />
      {proposals && (
        <>
          <h4>{copy.proposal}</h4>
          {proposal ? (
            <>
              <p>{planOutcomeText(proposal.outcome!)}</p>
              <ul className="result-list">
                {proposal.items.map((item) => (
                  <li key={item.id}>{item.group.exercise_name}<span className="muted"> – {itemOutcomeText(item)}</span></li>
                ))}
              </ul>
            </>
          ) : <p className="muted">{copy.noProposal}</p>}
        </>
      )}
      <NewRecords data={data} />
    </article>
  )
}

/** What the workouts just saved changed, and what comes next. Everything is read, nothing is stored. */
export function WorkoutResult({ ids }: { ids: string[] }) {
  const proposals = useResource<WorkoutProposal[]>('/planning/proposals?limit=100')
  const waiting = proposals.data?.some((item) =>
    (item.status === 'accepted' || item.status === 'modified') && item.outcome === null) ?? false
  const counted = useCounted(ids)
  // A correction can change what comes next, so the summary is read again.
  const [corrections, setCorrections] = useState(0)
  const headingId = useId()
  const nextId = useId()
  return (
    <section className="panel result-panel" aria-labelledby={headingId}>
      <h2 id={headingId}>{copy.title}</h2>
      <div className="result-columns">
        <div className="result-workouts">
          {ids.map((id) => (
            <OneResult key={id} id={id} proposals={proposals.data} counted={counted} onCounted={() => setCorrections((value) => value + 1)} />
          ))}
          {counted.failed && <ResourceFeedback {...counted.failed} />}
          {proposals.error && <ResourceFeedback {...proposals} />}
        </div>
        <NextWorkoutSummary key={corrections} headingId={nextId} title={copy.next} replaced={waiting} open={copy.openNext} primary />
      </div>
    </section>
  )
}
