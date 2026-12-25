import { useId } from 'react'
import type { GroupNote } from './comparison-groups'
import type { GymOption } from './gym-equipment'
import { messages } from './messages'
import type { Equipment } from './types'

const copy = messages.gym

function equipmentName(item: Equipment): string {
  return item.gym_name ? `${item.name} · ${item.gym_name}` : item.name
}

/** The equipment to choose from. That of the chosen gym comes first. */
export function EquipmentOptions({ equipment, gym }: { equipment: Equipment[]; gym: GymOption | null }) {
  const here = gym ? equipment.filter((item) => item.gym_id === gym.id) : []
  const options = (items: Equipment[], name = equipmentName) => items.map((item) => <option key={item.id} value={item.id}>{name(item)}</option>)
  if (!gym || !here.length) return <>{options(equipment)}</>
  const others = equipment.filter((item) => item.gym_id !== gym.id)
  return (
    <>
      <optgroup label={gym.name}>{options(here, (item) => item.name)}</optgroup>
      {others.length > 0 && <optgroup label={copy.otherEquipment}>{options(others)}</optgroup>}
    </>
  )
}

/** The only equipment used at the gym, when it is not filled in. It waits for nobody. */
export function EquipmentOffer({ name, date, moves, onUse }: {
  name: string
  date: string
  /** Why it is not filled in: the exercise would go to another comparison group. */
  moves: boolean
  onUse: () => void
}) {
  return (
    <div className="equipment-offer">
      <p>{copy.usedHere(name, date)}{moves && ` ${copy.otherGroup}`}</p>
      <button type="button" className="button secondary small" onClick={onUse}>{copy.use(name)}</button>
    </div>
  )
}

/** Always on the page, so that a screen reader says a new text. */
export function ComparisonNote({ id, note }: { id?: string; note: GroupNote | null }) {
  return <p id={id} role="status" className={`comparison-note ${note?.starts ? 'starts' : ''}`}>{note?.text}</p>
}

/** Asked when several pieces of equipment were used for an exercise at the gym. `value` is the answer so far. */
export function EquipmentQuestion({ question, options, value, autoFocus = false, onAnswer }: {
  question: string
  options: { id: string; text: string }[]
  value?: string | null
  autoFocus?: boolean
  onAnswer: (id: string | null) => void
}) {
  const headingId = useId()
  const answers: { id: string | null; text: string }[] = [...options, { id: null, text: copy.noEquipment }]
  return (
    <div className={`equipment-question ${value === undefined ? 'unanswered' : ''}`} role="group" aria-labelledby={headingId}>
      <p id={headingId}>{question}</p>
      <div className="actions">
        {answers.map(({ id, text }, index) => (
          <button key={id ?? ''} type="button" className="button secondary small" autoFocus={autoFocus && index === 0}
            aria-pressed={value === undefined ? undefined : value === id} onClick={() => onAnswer(id)}>{text}</button>
        ))}
      </div>
    </div>
  )
}
