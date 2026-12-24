import { messages } from './messages'
import { links } from './navigation'
import { ViewTabs } from './ui'

const copy = messages.planning

/** What to train, and the targets of every exercise. The second one was the page "Next session". */
export function PlanningTabs({ current }: { current: string }) {
  return (
    <ViewTabs label={copy.tabs} current={current} tabs={[
      { href: links.nextWorkout, label: copy.workoutTab },
      { href: links.progression, label: copy.targetsTab },
    ]} />
  )
}
