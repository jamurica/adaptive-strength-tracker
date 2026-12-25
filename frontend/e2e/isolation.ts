import type { APIRequestContext, TestInfo } from '@playwright/test'

/**
 * All projects, retries and repeats (`--repeat-each`) of one run share one test database. A slot is
 * a number that no other execution of the same test in that run has, so names, dates and years
 * derived from it never collide.
 */
export function runSlot(testInfo: TestInfo): number {
  const projects = testInfo.config.projects.map((project) => project.name)
  const attempts = testInfo.project.retries + 1
  return (testInfo.repeatEachIndex * attempts + testInfo.retry) * projects.length
    + projects.indexOf(testInfo.project.name)
}

/** A readable, unique suffix for synthetic names: project, repeat and attempt. */
export function runLabel(testInfo: TestInfo): string {
  return `${testInfo.project.name} ${testInfo.repeatEachIndex + 1}-${testInfo.retry + 1}`
}

/**
 * An exercise of its own for one test, with a name that can be a line of a notebook. What other tests
 * record, such as later entries without equipment, then changes neither its suggestions nor its records.
 */
export async function ownExercise(request: APIRequestContext, testInfo: TestInfo, use: string) {
  const name = `Synthetic ${use} ${testInfo.project.name} ${String.fromCharCode(65 + runSlot(testInfo))}`
  const response = await request.post('/api/v1/exercises', {
    data: { canonical_name: name, loading_convention: 'total', execution: 'bilateral' },
  })
  if (response.status() !== 201) throw new Error(`${name}: ${response.status()} ${await response.text()}`)
  return { name, id: (await response.json() as { id: string }).id }
}

/** Deletes workouts of a test that would be a history for the tests after it, such as a load filled in on the workout screen. */
export async function removeWorkouts(request: APIRequestContext, mine: (workout: { title: string; performed_on: string }) => boolean) {
  const all = await (await request.get('/api/v1/workouts')).json() as { id: string; title: string; performed_on: string }[]
  for (const workout of all.filter(mine)) await request.delete(`/api/v1/workouts/${workout.id}`)
}
