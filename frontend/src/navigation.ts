export const links = {
  dashboard: '#/',
  history: '#/history',
  workoutNew: '#/workouts/new',
  workout: (id: string) => `#/workouts/${encodeURIComponent(id)}`,
  library: '#/exercises',
  records: (id: string) => `#/exercises/${encodeURIComponent(id)}/records`,
  progress: (id: string) => `#/exercises/${encodeURIComponent(id)}/progress`,
  equipment: '#/equipment',
  body: '#/body',
  administration: '#/administration',
}

export function navigate(href: string) {
  window.location.hash = href
}
