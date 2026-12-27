import { Check } from 'lucide-react'
import { useResource } from './hooks'
import { messages } from './messages'
import { links } from './navigation'
import { shownSteps, targetNotes, targetsPath } from './plan-targets-format'
import { loadText } from './progression-format'
import type { OwnPlan, PlanTarget, PlanTargets } from './types'
import { ResourceFeedback } from './ui'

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

/** The way to every target load of a saved plan. It only shows what the log says. */
export function PlanTargetsPanel({ plan }: { plan: OwnPlan }) {
  const resource = useResource<PlanTargets>(targetsPath(plan.id))
  return (
    <section className="panel editor-section own-targets" aria-labelledby="own-targets">
      <h2 id="own-targets">{text.title}</h2>
      <p className="muted">{text.intro}</p>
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
          </li>
        ))}
      </ul>
    </section>
  )
}
