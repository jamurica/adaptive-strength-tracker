import { addDays, formatDate } from './dates'
import { messages } from './messages'
import { formatSets } from './planning-format'
import { loadText } from './progression-format'
import type { LighterWeek, LighterWeeks, PlanItem } from './types'

const copy = messages.lighterWeek

/** The days after the first one of a whole week. */
const MOST_DAYS_LATER = 6

export const lastDayFrom = (firstDay: string): string => addDays(firstDay, MOST_DAYS_LATER)

/** The lighter week that a day belongs to. */
export function weekOf({ weeks }: LighterWeeks, day: string): LighterWeek | null {
  return weeks.find((week) => week.starts_on <= day && day <= week.ends_on) ?? null
}

/** Today, or the day after the last week that has not passed yet, because two weeks cannot share a day. */
export function nextFirstDay({ today, weeks }: LighterWeeks): string {
  const last = weeks.filter((week) => week.state !== 'past').map((week) => week.ends_on).sort().at(-1)
  return last ? addDays(last, 1) : today
}

/** "Lighter week until Jan 2, 2027", or the name alone when none is on or ahead. */
export function weekSummary({ weeks }: LighterWeeks): string {
  const current = weeks.find((week) => week.state === 'current')
  if (current) return copy.until(formatDate(current.ends_on))
  const next = weeks.filter((week) => week.state === 'upcoming').at(-1)
  return next ? copy.from(formatDate(next.starts_on)) : copy.name
}

/** "Dec 27, 2026 – Jan 2, 2027 · 2 workouts" */
export function weekLine(week: LighterWeek): string {
  return copy.line(formatDate(week.starts_on), formatDate(week.ends_on), week.workouts)
}

/** What the exercise has outside the lighter week, or null when it is not lowered. */
export function ordinaryText(item: Pick<PlanItem, 'group' | 'ordinary' | 'load_kg' | 'target_reps'>): string | null {
  const { ordinary, group } = item
  if (!ordinary) return null
  const line = copy.ordinary([
    messages.progression.sets(ordinary.sets),
    ordinary.load_kg !== null && loadText(ordinary.load_kg, group.loading_convention),
    ordinary.target_reps !== null && ordinary.target_reps !== item.target_reps && copy.reps(ordinary.target_reps),
    copy.reserve(formatSets(ordinary.target_rir)),
  ].filter(Boolean).join(', '))
  return ordinary.load_kg !== null && item.load_kg === ordinary.load_kg ? `${line} ${copy.noLighterLoad}` : line
}
