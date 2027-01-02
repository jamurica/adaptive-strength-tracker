import { links } from '../navigation'
import { addresses, copy } from './copy'

/** Always in sight: what this is, where AST comes from, and three places to begin. */
export function DemoBar({ goal, month }: { goal: string; month: string }) {
  return (
    <aside className="demo-bar" aria-label={copy.bar}>
      <p>{copy.data} <a href={addresses.repository} target="_blank" rel="noreferrer">{copy.repository}</a></p>
      <p>
        {copy.look}{' '}
        <a href={links.nextWorkout}>{copy.nextWorkout}</a>{' · '}
        <a href={links.goal(goal)}>{copy.goal}</a>{' · '}
        <a href={links.month(month)}>{copy.month}</a>
      </p>
    </aside>
  )
}

/** Instead of an error: what the demo cannot do, and where it can be done. */
export function DemoNote({ text }: { text: string }) {
  return (
    <div className="demo-note" role="status">
      <p>{text}</p>
      <p className="actions">
        <a className="button secondary small" href={addresses.install} target="_blank" rel="noreferrer">{copy.install}</a>
        {text !== copy.notSaved && (
          <button type="button" className="button secondary small" onClick={() => window.location.reload()}>{copy.openAgain}</button>
        )}
      </p>
    </div>
  )
}
