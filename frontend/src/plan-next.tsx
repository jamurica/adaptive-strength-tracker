import { formatDate } from './dates'
import { CountedAs, ModuleQuestion, NotCounted } from './counted-as'
import { messages, planLabels } from './messages'
import { links } from './navigation'
import { isWarning, moduleTitle, plannedAim, plannedLine, planReasonText, similarText } from './planning-format'
import { warmUpText } from './progression-format'
import type { CountedWorkout, PlanItem, PlanProgress, WorkoutProposal } from './types'

const copy = messages.planning
const text = copy.plan

/** The last counted workout, what was skipped, and what only the owner can answer. */
export function PlanPlaceNotes({ progress, onChanged }: {
  progress: PlanProgress
  onChanged: (result: CountedWorkout) => void
}) {
  const { last, question, not_counted: notCounted } = progress
  return (
    <div className="plan-place-notes">
      {last
        ? <CountedAs key={last.workout_id} plan={progress} counted={last} onChanged={onChanged}
            text={copy.counted.as(moduleTitle(last.module ?? '', last.module_name), formatDate(last.performed_on))} />
        : <p className="muted">{text.noneYet}</p>}
      {progress.skipped.map((item) => (
        <p key={item.label}>{text.skipped(moduleTitle(item.label, item.name), item.last_done && formatDate(item.last_done))}</p>
      ))}
      {question && <ModuleQuestion key={question.workout_id} plan={progress} counted={question} onChanged={onChanged} />}
      {notCounted && !question && <NotCounted key={notCounted.workout_id} plan={progress} counted={notCounted} onChanged={onChanged} />}
    </div>
  )
}

/** The choice of a module, in place of the size of a workout that AST chooses. */
export function ModuleChoice({ progress, shown, busy, onModule, onWithout }: {
  progress: PlanProgress
  shown: string
  busy: boolean
  onModule: (label: string) => void
  onWithout: () => void
}) {
  return (
    <>
      <label>{text.module}
        <select value={shown} disabled={busy} onChange={(event) => onModule(event.currentTarget.value)}>
          {progress.modules.map((module) => {
            const title = moduleTitle(module.label, module.name)
            return (
              <option key={module.label} value={module.label}>
                {module.in_order ? text.option(title, module.label === progress.next) : text.notInOrder(title)}
              </option>
            )
          })}
        </select>
      </label>
      <button type="button" className="button subtle small plan-without" disabled={busy} onClick={onWithout}>{text.without}</button>
      <p className="hint">{text.size} <a className="text-link" href={links.myPlan}>{progress.plan_name}</a>.</p>
    </>
  )
}

/** What stands in for the plan in this workout, and the ways to keep it or to go back. */
export function StandIn({ item, disabled, onKeep, onUndo }: {
  item: PlanItem
  disabled: boolean
  onKeep: () => void
  onUndo: () => void
}) {
  const { plan, group } = item
  if (!plan || plan.planned_id === group.exercise_id) return null
  const canUndo = item.substitutes.some((found) => found.group.exercise_id === plan.planned_id)
  return (
    <div className="plan-swapped">
      <span className="saved-note">{text.instead(plan.planned_name)}</span>
      <button type="button" className="button subtle small" disabled={disabled}
        aria-label={text.inPlanLabel(group.exercise_name, plan.planned_name)} onClick={onKeep}>{text.inPlan}</button>
      {canUndo && (
        <button type="button" className="button subtle small" disabled={disabled}
          aria-label={text.undoLabel(plan.planned_name)} onClick={onUndo}>{text.undo}</button>
      )}
    </div>
  )
}

export function SimilarResults({ item }: { item: PlanItem }) {
  if (!item.plan?.similar.length) return null
  return (
    <div className="plan-similar">
      <dt>{text.similar}</dt>
      <dd><ul>{item.plan.similar.map((found) => <li key={found.group.exercise_id}>{similarText(found)}</li>)}</ul></dd>
    </div>
  )
}

/** One place for each set: the load and the repetitions, or only the repetitions with body weight. */
function SetBlanks({ item }: { item: PlanItem }) {
  const bodyWeight = item.group.loading_convention === 'bodyweight'
  return (
    <span className="set-blanks">
      {Array.from({ length: item.sets }, (_, index) => (
        <span key={index}>{bodyWeight ? <><i /> {text.reps}</> : <><i /> kg × <i /></>}</span>
      ))}
    </span>
  )
}

/**
 * A module with its substitutes and their loads. On paper every set has a place for the load and the
 * repetitions; a photograph needs none.
 */
export function ModuleTable({ proposal, toWrite }: { proposal: WorkoutProposal; toWrite: boolean }) {
  return (
    <table className="module-sheet">
      <thead>
        <tr>
          <th scope="col">{copy.exercise}</th><th scope="col">{copy.target}</th>
          {toWrite && <th scope="col">{text.done}</th>}
        </tr>
      </thead>
      <tbody>
        {proposal.items.map((item, index) => {
          const aim = plannedAim(item)
          const warmUps = warmUpText(item.warm_ups)
          return (
            <tr key={item.group.exercise_id}>
              <th scope="row">
                {index + 1}. {item.group.exercise_name}
                {item.plan && item.plan.planned_id !== item.group.exercise_id && <span>{text.insteadShort(item.plan.planned_name)}</span>}
                {item.plan?.muscle && item.plan.planned_id === item.group.exercise_id && <span>{planLabels.muscle[item.plan.muscle]}</span>}
              </th>
              <td>
                <strong>{plannedLine(item, true)}</strong>
                {aim && <span>{aim}</span>}
                {warmUps && <span>{text.warmUp(warmUps)}</span>}
                {item.reasons.filter(isWarning).map((reason) => <span key={reason.code} className="sheet-warning">{planReasonText(reason, item)}</span>)}
                {item.plan?.similar.map((found) => <span key={found.group.exercise_id}>{text.similarPrint} {similarText(found)}</span>)}
                {item.substitutes.map((found) => (
                  <span key={found.group.exercise_id} className="sheet-or">{text.or} <b>{found.group.exercise_name}</b>: {plannedLine(found, true)}</span>
                ))}
              </td>
              {toWrite && <td className="done-cell"><SetBlanks item={item} /></td>}
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}
