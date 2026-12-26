import { messages } from './messages'
import { links } from './navigation'
import { ViewTabs } from './ui'

const copy = messages.planning

/** What to train, the own plan it can come from, and the targets of every exercise. */
export function PlanningTabs({ current }: { current: string }) {
  return (
    <ViewTabs label={copy.tabs} current={current} tabs={[
      { href: links.nextWorkout, label: copy.workoutTab },
      { href: links.myPlan, label: copy.planTab },
      { href: links.progression, label: copy.targetsTab },
    ]} />
  )
}
