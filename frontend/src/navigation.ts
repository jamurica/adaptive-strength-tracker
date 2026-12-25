export const links = {
  dashboard: '#/',
  history: '#/history',
  /** The history with what the workouts just saved have changed. */
  historySaved: (ids: string[]) => `#/history/saved/${ids.map(encodeURIComponent).join(',')}`,
  notebookImport: '#/history/notebook',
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
  progressionHistory: '#/progression/history',
  goals: '#/goals',
  goal: (id: string) => `#/goals/${encodeURIComponent(id)}`,
  equipment: '#/equipment',
  body: '#/body',
  administration: '#/administration',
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

/**
 * Asks before a link or the Back button leaves unsaved entries. The address has changed by then, so
 * staying puts the former one back, which fires no further event.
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
