export const links = {
  dashboard: '#/',
  history: '#/history',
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

export function navigate(href: string) {
  window.location.hash = href
}
