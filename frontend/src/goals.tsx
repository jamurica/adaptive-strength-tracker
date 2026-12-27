import { Plus } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { dateKey, formatDate } from './dates'
import { byUse, libraryPath } from './exercise-list'
import {
  deadlineText, goalInput, goalTarget, groupChoiceKey, measuredSetText, noteText, reasonText, remainingText,
  stagnationLabel, valueText,
} from './goals-format'
import type { GoalFormState, GroupChoice } from './goals-format'
import { useAction, usePreview, useResource } from './hooks'
import { goalLabels, labels, messages } from './messages'
import { links } from './navigation'
import { groupTitle } from './records-format'
import type {
  Exercise, Goal, GoalPreview, GoalRecordStatus, GoalSummary, GoalType, SessionBestsData,
} from './types'
import { Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.goals

export function MeasurabilityBadge({ value }: { value: GoalSummary['measurability'] }) {
  return <span className="action-badge" data-tone={value === 'measurable' ? 'increase' : value === 'partly_measurable' ? 'hold' : 'none'}>
    {goalLabels.measurability[value]}
  </span>
}

export function StateBadge({ value }: { value: GoalSummary['state'] }) {
  const tone = value === 'reached' ? 'increase' : value === 'active' ? 'recalibrate' : 'none'
  return <span className="action-badge" data-tone={tone}>{goalLabels.state[value]}</span>
}

/** Reasons and notes of measurability, shown before any number (plan section 3). */
export function MeasurabilityDetails({ data }: { data: Pick<GoalPreview, 'reasons' | 'notes_codes'> }) {
  if (data.reasons.length === 0 && data.notes_codes.length === 0) return null
  return (
    <ul className="reason-list">
      {data.reasons.map((item, index) => <li key={`r-${item.code}-${index}`}>{reasonText(item)}</li>)}
      {data.notes_codes.map((item, index) => <li key={`n-${item.code}-${index}`}>{noteText(item)}</li>)}
    </ul>
  )
}

/** The best measured result, always shown beside the estimated remaining difference. */
export function BestMeasuredLine({ data, convention }: {
  data: Pick<GoalPreview, 'best'>
  convention: Goal['group']['loading_convention']
}) {
  const { for_target: target, heaviest } = data.best
  if (!target && !heaviest) return <p className="muted">{copy.noBest}</p>
  return (
    <p>
      {target ? copy.bestForTarget(measuredSetText(target, convention)) : copy.noBest}
      {heaviest && heaviest.set_id !== target?.set_id && <span className="muted"> · {copy.heaviest(measuredSetText(heaviest, convention))}</span>}
    </p>
  )
}


function emptyForm(goal?: Goal): GoalFormState {
  return {
    exercise_id: goal?.group.exercise_id ?? '',
    group: goal ? groupChoiceKey(goal.group) : '',
    goal_type: goal?.goal_type ?? 'load_for_reps',
    load: goal?.target_load_kg === null || goal?.target_load_kg === undefined ? '' : String(goal.target_load_kg),
    repetitions: goal ? String(goal.target_repetitions) : '5',
    deadline: goal?.deadline ?? '',
    priority: String(goal?.priority ?? 2),
    planned: goal?.planned_sessions_per_week ? String(goal.planned_sessions_per_week) : '',
    notes: goal?.notes ?? '',
  }
}

/** Create or edit a goal. Measurability and the starting point update while the form is filled in. */
export function GoalForm({ goal, asOf, onSaved, onCancel }: {
  goal?: Goal
  asOf: string
  onSaved: (saved: GoalSummary) => void
  onCancel: () => void
}) {
  const [state, setState] = useState(() => emptyForm(goal))
  const exercises = useResource<Exercise[]>(libraryPath())
  const choices = byUse(exercises.data ?? [])
  const exercise = state.exercise_id ? encodeURIComponent(state.exercise_id) : null
  const history = useResource<SessionBestsData>(
    exercise && asOf ? `/exercises/${exercise}/session-bests?as_of=${encodeURIComponent(asOf)}&window=all` : null,
  )
  const save = useAction()
  const groups: GroupChoice[] = (history.data?.groups ?? []).map(({ group }) => ({
    key: groupChoiceKey(group),
    group: { ...group, exercise_name: history.data?.exercise_name ?? '' },
  }))
  if (goal && !groups.some((item) => item.key === groupChoiceKey(goal.group))) {
    groups.push({ key: groupChoiceKey(goal.group), group: goal.group })
  }
  const body = goalInput(state, groups)
  const preview = usePreview<GoalPreview>('/goals/preview', body && asOf ? { ...body, as_of: asOf } : null, 300)
  const chosen = groups.find((item) => item.key === state.group)?.group
  const bodyweight = chosen?.loading_convention === 'bodyweight'
  const set = (changes: Partial<GoalFormState>) => setState((current) => ({ ...current, ...changes }))
  const result = preview.latest

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!body) return
    const request: Promise<GoalSummary> = goal
      ? write<GoalSummary>(`/goals/${encodeURIComponent(goal.id)}`, 'PUT', { ...body, status: goal.status, revision: goal.revision })
      : write<GoalSummary>('/goals', 'POST', body)
    void save.run(() => request, onSaved)
  }

  return (
    <form className="panel editor-section goal-form" aria-label={goal ? copy.form.editTitle : copy.form.createTitle} onSubmit={submit}>
      <h2>{goal ? copy.form.editTitle : copy.form.createTitle}</h2>
      <div className="field-grid">
        <label>{copy.form.exercise}
          <select required value={state.exercise_id} onChange={(event) => set({ exercise_id: event.currentTarget.value, group: '' })}>
            <option value="">{copy.form.chooseExercise}</option>
            {([[copy.form.logged, choices.logged], [copy.form.others, choices.others]] as const).map(([label, items]) => items.length > 0 && (
              <optgroup key={label} label={label}>
                {items.map((item) => <option key={item.id} value={item.id}>{item.canonical_name}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
        <label>{copy.form.group}
          <select required value={state.group} disabled={!state.exercise_id} onChange={(event) => set({ group: event.currentTarget.value })}>
            <option value="">{copy.form.chooseGroup}</option>
            {groups.map((item) => <option key={item.key} value={item.key}>{groupTitle(item.group)}</option>)}
          </select>
        </label>
        <label>{copy.form.type}
          <select value={bodyweight ? 'reps_at_load' : state.goal_type} disabled={bodyweight}
            onChange={(event) => set({ goal_type: event.currentTarget.value as GoalType })}>
            <Options labels={goalLabels.goalType} />
          </select>
        </label>
        {!bodyweight && (
          <label>{copy.form.load(chosen ? labels.convention[chosen.loading_convention] : labels.convention.total)}
            <input type="number" inputMode="decimal" min={0} step={0.01} required value={state.load}
              onChange={(event) => set({ load: event.currentTarget.value })} />
          </label>
        )}
        <label>{copy.form.repetitions}
          <input type="number" inputMode="numeric" min={1} max={100} step={1} required value={state.repetitions}
            onChange={(event) => set({ repetitions: event.currentTarget.value })} />
        </label>
        <label>{copy.form.deadline}
          <input type="date" value={state.deadline} onChange={(event) => set({ deadline: event.currentTarget.value })} />
        </label>
        <label>{copy.form.priority}
          <select value={state.priority} onChange={(event) => set({ priority: event.currentTarget.value })}>
            <Options labels={goalLabels.priority} />
          </select>
        </label>
        <label>{copy.form.planned}
          <input type="number" inputMode="numeric" min={1} max={14} step={1} value={state.planned}
            onChange={(event) => set({ planned: event.currentTarget.value })} />
        </label>
        <label className="full-width">{copy.form.notes}
          <textarea rows={2} maxLength={4000} value={state.notes} onChange={(event) => set({ notes: event.currentTarget.value })} />
        </label>
      </div>
      {state.exercise_id && history.data && groups.length === 0 && <p className="muted">{copy.form.noGroups}</p>}
      {bodyweight && <p className="hint">{copy.form.bodyweightOnly}</p>}
      {body && (
        <section className="goal-preview" aria-label={copy.form.preview} aria-live="polite">
          <h3>{copy.form.preview}</h3>
          {preview.pending && !result && <p className="loading">{copy.form.previewPending}</p>}
          <Feedback text={preview.error} error />
          {result && chosen && (
            <>
              <p><MeasurabilityBadge value={result.measurability} /> <StateBadge value={result.state} /></p>
              <MeasurabilityDetails data={result} />
              <BestMeasuredLine data={result} convention={chosen.loading_convention} />
              {result.level !== null && (
                <p>{copy.level}: {copy.levelValue(valueText(result.level, result.unit), result.unit === 'kg', result.level_points)}</p>
              )}
              {remainingText(result) && <p>{copy.remaining}: {remainingText(result)}</p>}
            </>
          )}
        </section>
      )}
      <div className="actions">
        <button type="submit" className="button primary" disabled={!body || save.pending}>{save.pending ? messages.saving : copy.form.save}</button>
        <button type="button" className="button secondary" onClick={onCancel}>{copy.form.cancel}</button>
      </div>
      <Feedback text={save.error} error />
    </form>
  )
}

function GoalRow({ goal }: { goal: GoalSummary }) {
  const name = goal.group.exercise_name
  const remaining = remainingText(goal)
  return (
    <li className="target-row goal-row">
      <div className="target-heading">
        <h3><a className="text-link" href={links.goal(goal.id)} aria-label={copy.open(name)}>{name}</a></h3>
        <StateBadge value={goal.state} />
        <MeasurabilityBadge value={goal.measurability} />
      </div>
      <p className="muted">{groupTitle(goal.group)} · {goalLabels.priority[goal.priority]}</p>
      <p><strong>{goalTarget(goal)}</strong> · {deadlineText(goal.deadline)}</p>
      {goal.reached_on && <p>{copy.reachedOn(formatDate(goal.reached_on), goal.reached_late)}</p>}
      <BestMeasuredLine data={goal} convention={goal.group.loading_convention} />
      {goal.level !== null && (
        <p className="muted">
          {copy.level}: {copy.levelValue(valueText(goal.level, goal.unit), goal.unit === 'kg', goal.level_points)}{remaining && ` · ${copy.remaining}: ${remaining}`}
        </p>
      )}
      <p className="muted">{copy.stagnation}: {stagnationLabel(goal.stagnation)}</p>
    </li>
  )
}

export function GoalsPage({ notify }: { notify: (text: string) => void }) {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [creating, setCreating] = useState(false)
  const resource = useResource<GoalSummary[]>(asOf ? `/goals?as_of=${encodeURIComponent(asOf)}` : null)
  const goals = resource.data ?? []
  const byStatus = (status: GoalRecordStatus) => goals.filter((goal) => goal.status === status)
  const active = byStatus('active')
  const abandoned = byStatus('abandoned')

  return (
    <>
      <PageHeader title={copy.title}>
        <button type="button" className="button primary" onClick={() => setCreating(true)} disabled={creating}>
          <Plus size={18} aria-hidden="true" />{copy.newGoal}
        </button>
      </PageHeader>
      <p className="muted page-intro">{copy.intro}</p>
      <div className="panel history-controls">
        <label>{copy.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
      </div>
      {!asOf && <p className="muted">{copy.dateRequired}</p>}
      {creating && asOf && (
        <GoalForm asOf={asOf} onCancel={() => setCreating(false)} onSaved={() => {
          setCreating(false)
          notify(copy.saved)
          resource.refresh()
        }} />
      )}
      <ResourceFeedback {...resource} />
      {resource.data && goals.length === 0 && <div className="panel empty-state"><p>{copy.empty}</p></div>}
      {active.length > 0 && (
        <section className="panel editor-section" aria-label={copy.listLabel}>
          <ul className="target-list">{active.map((goal) => <GoalRow key={goal.id} goal={goal} />)}</ul>
        </section>
      )}
      {abandoned.length > 0 && (
        <section className="panel editor-section" aria-label={copy.abandonedTitle}>
          <h2>{copy.abandonedTitle}</h2>
          <ul className="target-list">{abandoned.map((goal) => <GoalRow key={goal.id} goal={goal} />)}</ul>
        </section>
      )}
    </>
  )
}

