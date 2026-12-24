import { CloudOff } from 'lucide-react'
import { useEffect, useSyncExternalStore } from 'react'
import { messages } from './messages'
import { links } from './navigation'
import { isUnsent } from './workout-log'
import { useDeviceWorkouts } from './workout-store'
import { workoutSender } from './workout-sync'

const copy = messages.train

/** Sends waiting workouts on every page, and says when one is not on the server. */
export function WorkoutNotice({ hidden }: { hidden: boolean }) {
  useEffect(() => workoutSender.start(window), [])
  const docs = useDeviceWorkouts()
  // Something that is being sent right now is not worth a message.
  const waiting = useSyncExternalStore(workoutSender.subscribe, () => docs.filter((doc) => {
    const state = workoutSender.stateOf(doc.id)
    return !doc.conflict && isUnsent(doc) && (state === 'waiting' || typeof state === 'object')
  }).map((doc) => doc.id).join())
  const asked = docs.filter((doc) => doc.conflict)
  const ids = waiting ? waiting.split(',') : []
  if (hidden || (asked.length === 0 && ids.length === 0)) return null
  const [only] = asked.length ? asked.map((doc) => doc.id) : ids
  const single = (asked.length || ids.length) === 1
  return (
    <div className="workout-notice" role="status">
      <CloudOff size={18} aria-hidden="true" />
      <span>{asked.length ? copy.question : copy.waiting(ids.length)}</span>
      <a className="text-link" href={single ? links.trainWorkout(only) : links.train}>{copy.show}</a>
    </div>
  )
}
