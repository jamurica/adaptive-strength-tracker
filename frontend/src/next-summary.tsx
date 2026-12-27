import { ListChecks } from 'lucide-react'
import { formatDate } from './dates'
import { useResource } from './hooks'
import { messages, planLabels } from './messages'
import { links } from './navigation'
import { moduleTitle, nextWorkoutPath, noChoice, plannedLine } from './planning-format'
import type { NextWorkoutData } from './types'
import { ResourceFeedback } from './ui'

/** The next workout at a glance: its exercises with their targets, and the way to the whole proposal. */
export function NextWorkoutSummary({ headingId, title, replaced = false, open, primary }: {
  headingId: string
  title?: string
  /** An accepted proposal still waits, but the page may show a new one instead of it. */
  replaced?: boolean
  open: string
  primary: boolean
}) {
  const resource = useResource<NextWorkoutData>(nextWorkoutPath(noChoice))
  const proposal = resource.latest?.proposal
  return (
    <section className="next-summary" aria-labelledby={headingId}>
      <h2 id={headingId}>{title ?? (proposal ? messages.dash.nextOn(formatDate(proposal.as_of)) : messages.dash.nextTitle)}</h2>
      {!proposal && <ResourceFeedback {...resource} />}
      {proposal && title && <p>{formatDate(proposal.as_of)}</p>}
      {proposal?.plan && <p>{moduleTitle(proposal.plan.module, proposal.plan.module_name)} · {proposal.plan.plan_name}</p>}
      {proposal?.lighter && <p>{messages.lighterWeek.name}</p>}
      {proposal?.status && <p>{planLabels.status[proposal.status]}</p>}
      {proposal && replaced && proposal.id === null && <p>{messages.result.replaced}</p>}
      {proposal && (proposal.items.length === 0 ? <p>{messages.planning.empty}</p> : (
        <ol>
          {proposal.items.map((item) => (
            <li key={item.group.exercise_id}><strong>{item.group.exercise_name}</strong> <span>{plannedLine(item, true)}</span></li>
          ))}
        </ol>
      ))}
      <a className={`button ${primary ? 'primary' : 'secondary'}`} href={links.nextWorkout}>
        <ListChecks size={20} aria-hidden="true" />{open}
      </a>
    </section>
  )
}
