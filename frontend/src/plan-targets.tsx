import { Check, Target } from 'lucide-react'
import { useState } from 'react'
import { write } from './api'
import { dateKey } from './dates'
import { useAction, useResource } from './hooks'
import { OrdinaryTargetsNote } from './lighter-week'
import { messages } from './messages'
import { links } from './navigation'
import { goalOf, shownSteps, targetNotes, targetPace, targetsPath } from './plan-targets-format'
import { loadText } from './progression-format'
import type { GoalInput, GoalSummary, OwnPlan, PlanTarget, PlanTargets } from './types'
import { Feedback, ResourceFeedback } from './ui'

const text = messages.myPlan.targets

function Steps({ target }: { target: PlanTarget }) {
  const steps = shownSteps(target)
  if (steps.length === 0) return null
  return (
    <ol className="plan-steps" aria-label={text.steps(target.exercise_name)}>
      {steps.map((step, index) => 'hidden' in step
        ? <li key={index} className="plan-steps-more">{text.more(step.hidden)}</li>
        : (
          <li key={index} data-state={step.state}>
            {step.state === 'done' && <Check size={15} aria-hidden="true" />}
            <strong>{step.load}</strong>
            {step.state === 'open' ? <span className="sr-only">{step.note}</span> : <span>{step.note}</span>}
          </li>
        ))}
    </ol>
  )
}

function GoalAction({ target, pending, onSave }: {
  target: PlanTarget
  pending: boolean
  onSave: (target: PlanTarget, goal: GoalInput) => void
}) {
  if (target.goal_id !== null && target.target_by) return <p><a className="text-link" href={links.goal(target.goal_id)}>{text.goal}</a></p>
  const goal = goalOf(target)
  return goal && (
    <button type="button" className="button subtle small" aria-label={text.saveGoalFor(target.exercise_name)} disabled={pending}
      onClick={() => onSave(target, goal)}>
      <Target size={16} aria-hidden="true" />{text.saveGoal}
    </button>
  )
}

function PaceNote({ target }: { target: PlanTarget }) {
  const pace = targetPace(target)
  if (!pace) return null
  return (
    <div className="target-pace">
      <p>{target.pace!.recent ? <strong>{pace.verdict}</strong> : pace.verdict}</p>
      {pace.facts.map((fact) => <p key={fact} className="muted">{fact}</p>)}
    </div>
  )
}

/** The way to every target load of a saved plan. It only shows what the log says. */
export function PlanTargetsPanel({ plan }: { plan: OwnPlan }) {
  const resource = useResource<PlanTargets>(targetsPath(plan.id))
  const save = useAction()
  const [saved, setSaved] = useState<string | null>(null)

  function saveGoal(target: PlanTarget, goal: GoalInput) {
    setSaved(null)
    void save.run(() => write<GoalSummary>('/goals', 'POST', goal), () => {
      setSaved(text.savedGoal(target.exercise_name))
      resource.refresh()
    })
  }

  return (
    <section className="panel editor-section own-targets" aria-labelledby="own-targets">
      <h2 id="own-targets">{text.title}</h2>
      <p className="muted">{text.intro}{resource.latest?.targets.some((target) => target.pace?.recent) && ` ${text.paceIntro}`}</p>
      <OrdinaryTargetsNote day={dateKey(new Date())} />
      {!resource.latest && <ResourceFeedback {...resource} />}
      <ul className="target-list">
        {resource.latest?.targets.map((target) => (
          <li key={`${target.module}-${target.line}`} className="target-row">
            <div className="target-heading">
              <h3><a className="text-link" href={links.progress(target.exercise_id)}>{target.exercise_name}</a></h3>
              <span className="muted">{text.aim(target.module, loadText(target.target_load_kg, target.loading_convention), target.repetitions)}</span>
            </div>
            <Steps target={target} />
            {targetNotes(target).map((note) => <p key={note}>{note}</p>)}
            <PaceNote target={target} />
            <GoalAction target={target} pending={save.pending || resource.pending} onSave={saveGoal} />
          </li>
        ))}
      </ul>
      <Feedback text={save.error} error />
      <Feedback text={saved} />
    </section>
  )
}
