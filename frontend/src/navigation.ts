export const links = {
  dashboard: '#/',
  history: '#/history',
  workoutNew: '#/workouts/new',
  workout: (id: string) => `#/workouts/${encodeURIComponent(id)}`,
  library: '#/exercises',
  equipment: '#/equipment',
  body: '#/body',
  administration: '#/administration',
}

export function navigate(href: string) {
  window.location.hash = href
}
