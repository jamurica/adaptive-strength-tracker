import { messages } from './messages'

export interface NavigationEntry {
  href: string
  label: string
  /** Every address that begins like this belongs to the entry. */
  section?: string
}

/** Pages that no entry of the menu marks as its own. */
const others: [start: string, name: string][] = [
  ['#/workouts/new', messages.enterWorkout],
  ['#/workouts/', messages.editWorkout],
  ['#/exercises/', messages.library],
]

/** The name of the present page for the button of the menu. */
export function currentPage(route: string, entries: NavigationEntry[]): string {
  const entry = entries.find(({ href, section }) => route === href || (section !== undefined && route.startsWith(section)))
  return entry?.label ?? others.find(([start]) => route.startsWith(start))?.[1] ?? messages.missingPage
}
