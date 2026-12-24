import { useAction } from './hooks'
import { links, navigate } from './navigation'
import type { DeviceWorkout } from './workout-log'
import { loadContext } from './workout-start'
import type { StartContext } from './workout-start'
import { workoutStore } from './workout-store'

/** Builds a workout on this device and opens it. Nothing is sent before its first entry. */
export function useStartWorkout() {
  const action = useAction()

  /** An empty workout needs nothing from the server, so its `load` may do without an answer. */
  function start(build: (context: StartContext) => DeviceWorkout | Promise<DeviceWorkout>, load = loadContext) {
    void action.run(async () => {
      const context = await load(workoutStore)
      const doc = { ...await build(context), log: context.log }
      const started = doc.proposal_id && workoutStore.all().find((item) => item.proposal_id === doc.proposal_id)
      if (started) return started.id
      workoutStore.put(doc)
      // Asks the browser not to clear the entries when space runs low. A refusal changes nothing.
      void navigator.storage?.persist?.().catch(() => false)
      return doc.id
    }, (id) => navigate(links.trainWorkout(id)))
  }

  return { pending: action.pending, error: action.error, start }
}
