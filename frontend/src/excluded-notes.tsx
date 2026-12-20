import { messages } from './messages'
import type { Exclusion } from './types'

const copy = messages.volume

/** Why sets were not counted toward volume, with the number of sets. Nothing when all count. */
export function ExcludedNotes({ excluded }: { excluded: Exclusion[] }) {
  if (excluded.length === 0) return null
  return (
    <div className="excluded-notes">
      <h3>{copy.excludedTitle}</h3>
      <ul>
        {excluded.map((item) => (
          <li key={item.reason}>
            {copy.exclusionCount(
              item.reason in copy.exclusion
                ? copy.exclusion[item.reason as keyof typeof copy.exclusion]
                : messages.records.exclusion[item.reason],
              item.sets,
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
