import { describe, expect, it } from 'vitest'
import { ApiError } from '../src/api'
import type { Workout, WorkoutInput } from '../src/types'
import { saveTarget, saveWorkout } from '../src/workout-save'
import type { FormApi } from '../src/workout-save'

const input = (repetitions = 8): WorkoutInput => ({
  title: 'Synthetic session', performed_on: '2026-12-25', status: 'completed', notes: null, readiness: null,
  exercises: [{
    id: 'entry-1', exercise_id: 'bench', equipment_id: null, original_name: 'Bench', loading_convention: 'total',
    execution: 'bilateral', notes: null, discomfort: null,
    sets: [{ id: 'set-1', set_type: 'working', status: 'completed', weight_kg: 80, repetitions, rir: null, muscular_failure: null, notes: null }],
  }],
})

/** Revisions, taken identities and answers that get lost, as far as they matter here. */
class ScriptedServer implements FormApi {
  readonly workouts = new Map<string, Workout>()
  readonly requests: string[] = []
  /** The next requests: `lost` stores and does not answer, `down` does nothing. */
  readonly script: ('lost' | 'down')[] = []

  private answer(name: string, id: string, body: WorkoutInput, revision: number): Promise<Workout> {
    this.requests.push(name)
    const step = this.script.shift()
    if (step === 'down') return Promise.reject(new TypeError('Failed to fetch'))
    const known = this.workouts.get(id)
    if ((known?.revision ?? 0) !== revision) return Promise.reject(new ApiError('Conflict', 409))
    const workout = { ...structuredClone(body), id, revision: revision + 1 } as Workout
    this.workouts.set(id, workout)
    return step === 'lost' ? Promise.reject(new ApiError('', 500)) : Promise.resolve(workout)
  }

  create = ({ id, ...body }: WorkoutInput & { id: string }) => this.answer('create', id, body, 0)
  update = (id: string, { revision, ...body }: WorkoutInput & { revision: number; new_ids: true }) =>
    this.answer('update', id, body, revision)

  read = (id: string) => {
    const workout = this.workouts.get(id)
    return workout ? Promise.resolve(workout) : Promise.reject(new ApiError('Not found', 404))
  }
}

describe('saving the workout form', () => {
  it('recognizes a workout stored by an attempt whose answer was lost', async () => {
    const server = new ScriptedServer()
    const target = saveTarget()
    server.script.push('lost')
    await expect(saveWorkout(target, input(), server)).rejects.toThrow()
    await expect(saveWorkout(target, input(), server)).resolves.toMatchObject({ id: target.id, revision: 1 })
    expect(server.workouts.size).toBe(1)
    expect(server.requests).toEqual(['create', 'create'])
  })

  it('continues with the entries made since, also when answers are lost again', async () => {
    const server = new ScriptedServer()
    const target = saveTarget()
    server.script.push('lost')
    await expect(saveWorkout(target, input(8), server)).rejects.toThrow()
    server.script.push('down')
    await expect(saveWorkout(target, input(9), server)).rejects.toThrow('Failed to fetch')
    // The refused creation is followed by a change, whose answer is lost too.
    const refused = saveWorkout(target, input(9), { ...server, update: (id, body) => {
      server.script.push('lost')
      return server.update(id, body)
    } } as FormApi)
    await expect(refused).rejects.toThrow()
    const saved = await saveWorkout(target, input(10), server)
    expect(saved.exercises[0].sets[0].repetitions).toBe(10)
    expect(server.workouts.size).toBe(1)
  })

  it('does not overwrite a version from elsewhere', async () => {
    const server = new ScriptedServer()
    const workout = await server.create({ ...input(), id: 'w-1' })
    const target = saveTarget(workout)
    await server.update('w-1', { ...input(5), revision: 1, new_ids: true })
    await expect(saveWorkout(target, input(9), server)).rejects.toMatchObject({ status: 409 })
    server.script.push('down')
    await expect(saveWorkout(target, input(9), server)).rejects.toThrow()
    await expect(saveWorkout(target, input(9), server)).rejects.toMatchObject({ status: 409 })
    expect(server.workouts.get('w-1')!.exercises[0].sets[0].repetitions).toBe(5)
  })

  it('reports a refusal that has nothing to do with a repeated attempt', async () => {
    const server = new ScriptedServer()
    server.create = () => Promise.reject(new ApiError('Equipment not found.', 404))
    await expect(saveWorkout(saveTarget(), input(), server)).rejects.toThrow('Equipment not found.')
  })
})
