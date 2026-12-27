import { Play } from 'lucide-react'
import { useEffect, useSyncExternalStore } from 'react'
import { formatDate } from './dates'
import { useResource } from './hooks'
import { messages } from './messages'
import { links } from './navigation'
import { useStartWorkout } from './start-action'
import { statusLine } from './train-format'
import type { NextWorkoutData, WorkoutSummary } from './types'
import { Feedback, PageHeader, ResourceFeedback } from './ui'
import { attemptedSets } from './workout-log'
import type { DeviceWorkout } from './workout-log'
import { contextDuringWorkout, emptyWorkout, fromProposal, fromWorkout, isAccepted, lastWorkout } from './workout-start'
import { useDeviceWorkouts, workoutStore } from './workout-store'
import { useSendState, workoutSender } from './workout-sync'

const copy = messages.train

function subscribeToConnection(change: () => void) {
  window.addEventListener('online', change)
  window.addEventListener('offline', change)
  return () => {
    window.removeEventListener('online', change)
    window.removeEventListener('offline', change)
  }
}

/** Where the workout is saved, always in words. */
export function SavedLine({ doc }: { doc: DeviceWorkout }) {
  const state = useSendState(doc.id)
  const online = useSyncExternalStore(subscribeToConnection, () => navigator.onLine)
  return <p className="saved-line" role="status">{statusLine(doc, state, workoutStore.isStored(doc.id), online)}</p>
}

function StartedWorkout({ doc }: { doc: DeviceWorkout }) {
  const { content } = doc
  const sets = content.exercises.reduce((sum, entry) => sum + attemptedSets(entry).length, 0)
  return (
    <li className="panel history-row">
      <div>
        <div className="history-row-title"><h3>{content.title}</h3></div>
        <div className="metadata">
          <time dateTime={content.performed_on}>{formatDate(content.performed_on)}</time>
          <span>{messages.historyPage.exerciseCount(content.exercises.length)}</span>
          <span>{copy.sets(sets)}</span>
        </div>
        <SavedLine doc={doc} />
      </div>
      <div className="actions">
        <a className="button primary" href={links.trainWorkout(doc.id)} aria-label={copy.continueLabel(content.title)}>
          <Play size={17} aria-hidden="true" />{copy.continue}
        </a>
      </div>
    </li>
  )
}

export function TrainPage() {
  const started = useDeviceWorkouts()
  // One of them may have been finished or deleted a moment ago in the workout form or the history.
  useEffect(() => workoutSender.wake(), [])
  const next = useResource<NextWorkoutData>('/planning/next-workout')
  const history = useResource<WorkoutSummary[]>('/workouts')
  const action = useStartWorkout()
  const loading = next.pending || history.pending
  const proposal = next.data && isAccepted(next.data.proposal) ? next.data.proposal : null
  const proposalStarted = proposal && started.find((doc) => doc.proposal_id === proposal.id)
  const last = history.data?.find((item) => item.status === 'completed') ?? null

  return (
    <>
      <PageHeader title={copy.title} />
      <p className="muted page-intro">{copy.intro}</p>
      {started.length > 0 && (
        <section className="train-section" aria-label={copy.inProgress}>
          <h2>{copy.inProgress}</h2>
          <ul className="history-list">{started.map((doc) => <StartedWorkout key={doc.id} doc={doc} />)}</ul>
        </section>
      )}
      <section className="train-section" aria-label={copy.start}>
        <h2>{copy.start}</h2>
        <Feedback text={action.error} error />
        {/* All three at once: a card that grows later would move the button under a finger. */}
        {loading ? <p className="loading" role="status">{messages.loading}</p> : <div className="train-starts">
          <section className="panel train-start" aria-label={copy.proposal.title}>
            <h3>{copy.proposal.title}</h3>
            <ResourceFeedback {...next} />
            {proposal && (
              <>
                <p className="muted">
                  {copy.proposal.for(formatDate(proposal.as_of), proposal.gym?.name ?? null)}
                  {proposal.lighter && ` · ${messages.lighterWeek.name}`}
                </p>
                <ul className="train-list">{proposal.items.map((item) => <li key={item.group.exercise_id}>{item.group.exercise_name}</li>)}</ul>
                {proposalStarted ? <p className="hint">{copy.proposal.started}</p> : (
                  <button type="button" className="button primary" disabled={action.pending}
                    onClick={() => action.start((context) => fromProposal(proposal, context))}>{copy.proposal.start}</button>
                )}
              </>
            )}
            {next.data && !proposal && (
              <>
                <p className="muted">{copy.proposal.none}</p>
                <a className="button secondary" href={links.nextWorkout}>{copy.proposal.open}</a>
              </>
            )}
          </section>
          <section className="panel train-start" aria-label={copy.last.title}>
            <h3>{copy.last.title}</h3>
            <ResourceFeedback {...history} />
            {last && (
              <>
                <p>{last.title}</p>
                <p className="muted">{formatDate(last.performed_on)} · {messages.historyPage.exerciseCount(last.exercise_count)}</p>
                <p className="hint">{copy.last.hint}</p>
                <button type="button" className="button secondary" disabled={action.pending}
                  onClick={() => action.start(async (context) => {
                    const workout = await lastWorkout()
                    if (!workout) throw new Error(copy.last.none)
                    return fromWorkout(workout, context)
                  })}>{copy.last.start}</button>
              </>
            )}
            {history.data && !last && <p className="muted">{copy.last.none}</p>}
          </section>
          <section className="panel train-start" aria-label={copy.empty.title}>
            <h3>{copy.empty.title}</h3>
            <p className="hint">{copy.empty.hint}</p>
            <button type="button" className="button secondary" disabled={action.pending}
              onClick={() => action.start(() => emptyWorkout(), contextDuringWorkout)}>{copy.empty.start}</button>
          </section>
        </div>}
        <p className="hint">{copy.finishedAlready} <a className="text-link" href={links.workoutNew}>{messages.enterWorkout}</a>.</p>
      </section>
    </>
  )
}
