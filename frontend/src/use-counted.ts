import { useResource } from './hooks'
import type { CountedWorkout, PlanProgress } from './types'

/** What the plan that is on makes of the workouts just saved. Without such a plan there is nothing. */
export function useCounted(ids: string[]) {
  const progress = useResource<PlanProgress | null>('/plans/progress')
  const plan = progress.latest
  const asked = new URLSearchParams(ids.map((id) => ['workout', id]))
  const counted = useResource<CountedWorkout[]>(plan && ids.length ? `/plans/${encodeURIComponent(plan.plan_id)}/workouts?${asked}` : null)
  return { plan, counted: counted.latest, failed: progress.error ? progress : counted.error ? counted : null, refresh: counted.refresh }
}
