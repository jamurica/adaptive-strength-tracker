import { useResource } from './hooks'
import type { CountedWorkout, PlanProgress } from './types'

/** The server answers for so many workouts at once. */
const MOST = 200

/** What the plan that is on makes of the workouts just saved. Without such a plan there is nothing. */
export function useCounted(ids: string[]) {
  const progress = useResource<PlanProgress | null>('/plans/progress')
  const plan = progress.latest
  const asked = ids.slice(0, MOST)
  const query = new URLSearchParams(asked.map((id) => ['workout', id]))
  const counted = useResource<CountedWorkout[]>(plan && ids.length ? `/plans/${encodeURIComponent(plan.plan_id)}/workouts?${query}` : null)
  return { plan, asked, counted: counted.latest, failed: progress.error ? progress : counted.error ? counted : null, refresh: counted.refresh }
}
