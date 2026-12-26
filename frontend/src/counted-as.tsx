import { useEffect, useRef, useState } from 'react'
import { write } from './api'
import { formatDate } from './dates'
import { useAction } from './hooks'
import { messages, planLabels } from './messages'
import { moduleTitle } from './planning-format'
import type { CountedWorkout, PlanProgress } from './types'
import { Feedback, ResourceFeedback } from './ui'
import { useCounted } from './use-counted'

const copy = messages.planning.counted

type Modules = Pick<PlanProgress, 'plan_id' | 'modules'>

const titleOf = (plan: Modules, label: string) => (
  moduleTitle(label, plan.modules.find((module) => module.label === label)?.name ?? null)
)

/** Says what a workout was in the plan. `null` is outside the plan, and `undefined` leaves it to AST again. */
function useCorrection(plan: Modules, counted: CountedWorkout, onChanged: (result: CountedWorkout) => void) {
  const action = useAction()
  const path = `/plans/${encodeURIComponent(plan.plan_id)}/workouts/${encodeURIComponent(counted.workout_id)}`
  const correct = (module: string | null | undefined) => {
    void action.run(
      () => module === undefined
        ? write<CountedWorkout>(path, 'DELETE')
        : write<CountedWorkout>(path, 'PUT', { module }),
      onChanged,
    )
  }
  return { ...action, correct }
}

/** What a workout counted as, with **Change** beside it. */
export function CountedAs({ plan, counted, text, onChanged }: {
  plan: Modules
  counted: CountedWorkout
  text: string
  onChanged: (result: CountedWorkout) => void
}) {
  const [open, setOpen] = useState(false)
  const { pending, error, correct } = useCorrection(plan, counted, (result) => { setOpen(false); onChanged(result) })
  const field = useRef<HTMLSelectElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const opened = useRef(false)
  const day = formatDate(counted.performed_on)
  // The field takes the place of the button, and the other way round, so the focus goes along.
  useEffect(() => {
    if (open) field.current?.focus()
    else if (opened.current) button.current?.focus()
    opened.current = open
  }, [open])
  const current = counted.verdict === 'counted' ? counted.module : null
  // A module that a later revision of the plan has no more is still what this workout was.
  const former = current !== null && !plan.modules.some((module) => module.label === current)
  return (
    <div className="counted-as">
      <span>{text}</span>
      {!open && (
        <>
          <span className="counted-dot" aria-hidden="true">·</span>
          <button ref={button} type="button" className="text-link" aria-label={copy.changeLabel(day)} onClick={() => setOpen(true)}>{copy.change}</button>
        </>
      )}
      {open && (
        <span className="counted-choice">
          <select ref={field} aria-label={copy.choose(day)} disabled={pending} value={current ?? ''}
            onChange={(event) => {
              const value = event.currentTarget.value
              correct(value === 'rules' ? undefined : value || null)
            }}>
            {former && <option value={current}>{moduleTitle(current, counted.module_name)}</option>}
            {plan.modules.map((module) => <option key={module.label} value={module.label}>{moduleTitle(module.label, module.name)}</option>)}
            <option value="">{copy.outside}</option>
            {counted.decided_by === 'owner' && <option value="rules">{copy.byRules}</option>}
          </select>
          <button type="button" className="button subtle small" disabled={pending} onClick={() => setOpen(false)}>{messages.cancel}</button>
        </span>
      )}
      <Feedback text={error} error />
    </div>
  )
}

/** A workout that fits several modules equally. AST asks and does not guess. */
export function ModuleQuestion({ plan, counted, onChanged }: {
  plan: Modules
  counted: CountedWorkout
  onChanged: (result: CountedWorkout) => void
}) {
  const { pending, error, correct } = useCorrection(plan, counted, onChanged)
  const day = formatDate(counted.performed_on)
  return (
    <div className="plan-question" role="group" aria-label={copy.choose(day)}>
      <p>{copy.question(day, counted.choices.join(messages.planning.plan.and))}</p>
      <div className="actions">
        {counted.choices.map((label) => (
          <button key={label} type="button" className="button secondary small" disabled={pending} onClick={() => correct(label)}>{titleOf(plan, label)}</button>
        ))}
        <button type="button" className="button subtle small" disabled={pending} onClick={() => correct(null)}>{copy.outside}</button>
      </div>
      <Feedback text={error} error />
    </div>
  )
}

/** A workout with less than half of a module, which can still be counted by hand. */
export function NotCounted({ plan, counted, onChanged }: {
  plan: Modules
  counted: CountedWorkout
  onChanged: (result: CountedWorkout) => void
}) {
  const { pending, error, correct } = useCorrection(plan, counted, onChanged)
  const missing = counted.missing.map((line) => line.exercise_name ?? (line.muscle ? planLabels.muscle[line.muscle] : ''))
  const module = counted.module!
  return (
    <div className="plan-question">
      <p>
        {copy.tooLittle(formatDate(counted.performed_on), counted.trained, counted.lines, moduleTitle(module, counted.module_name))}
        {missing.length > 0 && ` ${copy.missing(missing.join(', '))}`}
      </p>
      <button type="button" className="button secondary small" disabled={pending} onClick={() => correct(module)}>{copy.count}</button>
      <Feedback text={error} error />
    </div>
  )
}

/** "Counted as module B · Change" for one saved workout, or the question that only the owner can answer. */
export function CountedResult({ id, result, onChanged }: {
  id: string
  result: ReturnType<typeof useCounted>
  onChanged?: () => void
}) {
  const { plan, asked, counted: all } = result
  if (!plan || !all || !asked.includes(id)) return null
  const counted = all.find((item) => item.workout_id === id)
  const changed = () => {
    result.refresh()
    onChanged?.()
  }
  if (!counted) return <p className="muted">{copy.notInPlan(plan.plan_name)}</p>
  if (counted.verdict === 'unclear') return <ModuleQuestion plan={plan} counted={counted} onChanged={changed} />
  const tooLittle = counted.verdict === 'outside' && counted.decided_by === 'content' && counted.module !== null
  return (
    <>
      <CountedAs plan={plan} counted={counted} onChanged={changed}
        text={counted.verdict === 'counted' ? copy.saved(moduleTitle(counted.module!, counted.module_name)) : copy.savedOutside} />
      {tooLittle && <NotCounted plan={plan} counted={counted} onChanged={changed} />}
    </>
  )
}

/** The same for one workout on a page of its own. */
export function CountedInPlan({ id }: { id: string }) {
  const result = useCounted([id])
  return result.failed ? <ResourceFeedback {...result.failed} /> : <CountedResult id={id} result={result} />
}
