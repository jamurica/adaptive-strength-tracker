export const links = {
  dashboard: '#/',
  history: '#/history',
  /** The history with what the workouts just saved have changed. */
  historySaved: (ids: string[]) => `#/history/saved/${ids.map(encodeURIComponent).join(',')}`,
  notebookImport: '#/history/notebook',
  /** The last finished month, or the given one (`2026-12`). */
  month: (month?: string) => month ? `#/history/month/${month}` : '#/history/month',
  historyCalendar: '#/history/calendar',
  /** The calendar of the month of a day, with the day chosen. */
  historyDay: (day: string) => `#/history/day/${day}`,
  /** The newest year with a workout or cardio, or the given one. */
  year: (year?: string) => year ? `#/history/year/${year}` : '#/history/year',
  train: '#/train',
  trainWorkout: (id: string) => `#/train/${encodeURIComponent(id)}`,
  workoutNew: '#/workouts/new',
  workout: (id: string) => `#/workouts/${encodeURIComponent(id)}`,
  library: '#/exercises',
  records: (id: string) => `#/exercises/${encodeURIComponent(id)}/records`,
  progress: (id: string) => `#/exercises/${encodeURIComponent(id)}/progress`,
  analyticsVolume: '#/analytics/volume',
  analyticsCompare: '#/analytics/compare',
  analyticsMap: '#/analytics/map',
  nextWorkout: '#/next-workout',
  progression: '#/progression',
  myPlan: '#/progression/plan',
  progressionHistory: '#/progression/history',
  goals: '#/goals',
  goal: (id: string) => `#/goals/${encodeURIComponent(id)}`,
  equipment: '#/equipment',
  body: '#/body',
  cardio: '#/cardio',
  administration: '#/administration',
  settings: '#/settings',
  /** The same page, at the names remembered from notes. */
  rememberedNames: '#/settings/names',
}

// The question to ask before a page with unsaved entries is left, or null while there is nothing to lose.
let leaveQuestion: string | null = null

export function askBeforeLeaving(question: string | null) {
  leaveQuestion = question
}

/** A step of the application itself, such as after saving, asks nothing. */
export function navigate(href: string) {
  leaveQuestion = null
  window.location.hash = href
}

/** Asks before a link is followed, so that staying leaves nothing in the history of the browser. */
export function askAtLink(event: MouseEvent) {
  if (leaveQuestion === null || event.defaultPrevented || event.button !== 0) return
  // With one of these keys the link opens elsewhere, and this page stays.
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  const link = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>('a[href^="#"]') : null
  if (!link || link.target === '_blank' || link.hash === window.location.hash) return
  if (window.confirm(leaveQuestion)) leaveQuestion = null
  else event.preventDefault()
}

/**
 * Asks before the Back button or a typed address leaves unsaved entries. The address has changed by
 * then, so staying puts the former one back, which fires no further event.
 */
export function staysOnPage(event: Pick<HashChangeEvent, 'oldURL'>): boolean {
  if (leaveQuestion === null) return false
  if (window.confirm(leaveQuestion)) {
    leaveQuestion = null
    return false
  }
  window.history.pushState(null, '', event.oldURL)
  return true
}
