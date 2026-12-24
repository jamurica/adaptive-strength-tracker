import { messages } from './messages'
import { differentFields, exerciseLines, timeText } from './train-format'
import { formatDate, dateKey } from './dates'
import type { Workout } from './types'
import { compareVersions, contentOf, takeDevice, takeServer } from './workout-log'
import type { DeviceWorkout, LoggedExercise } from './workout-log'
import { workoutStore } from './workout-store'
import { workoutSender } from './workout-sync'

const copy = messages.train.conflict

function Version({ title, entry }: { title: string; entry: LoggedExercise | null }) {
  return (
    <div>
      <h4>{title}</h4>
      {entry ? <ul>{exerciseLines(entry).map((line, index) => <li key={index}>{line}</li>)}</ul> : <p className="muted">{copy.absent}</p>}
    </div>
  )
}

function Comparison({ doc, server }: { doc: DeviceWorkout; server: Workout }) {
  const fields = differentFields(doc.content, server)
  const rows = compareVersions(doc.content, contentOf(server))
  const same = rows.filter((row) => !row.different)
  const changed = new Date(server.updated_at)
  return (
    <>
      <p className="muted">
        {copy.device}: {copy.changedAt(timeText(doc.saved_at))} · {copy.server}:{' '}
        {copy.changedAt(`${formatDate(dateKey(changed))}, ${timeText(server.updated_at)}`)}
      </p>
      {fields.length > 0 && (
        <table className="data-table version-fields">
          <thead><tr><td /><th scope="col">{copy.device}</th><th scope="col">{copy.server}</th></tr></thead>
          <tbody>
            {fields.map((row) => <tr key={row.name}><th scope="row">{row.name}</th><td>{row.device}</td><td>{row.server}</td></tr>)}
          </tbody>
        </table>
      )}
      {rows.filter((row) => row.different).map((row, index) => (
        <section key={index} className="version-row" aria-label={row.name}>
          <h3>{row.name} <span className="action-badge" data-tone="recalibrate">{copy.different}</span></h3>
          <div className="version-columns">
            <Version title={copy.device} entry={row.device} />
            <Version title={copy.server} entry={row.server} />
          </div>
        </section>
      ))}
      {same.length > 0 && <p className="muted">{copy.same}: {same.map((row) => row.name).join(', ')}</p>}
    </>
  )
}

/** Both versions and the question which one to keep. Nothing is written before the answer. */
export function ConflictPanel({ doc }: { doc: DeviceWorkout }) {
  if (!doc.conflict) return null
  const { server } = doc.conflict
  const keepDevice = () => {
    workoutStore.update(doc.id, takeDevice)
    workoutSender.sendAll(true)
  }
  const keepServer = () => workoutStore.update(doc.id, (current) => takeServer(current, server, new Date().toISOString()))
  return (
    <section className="panel version-panel" aria-label={copy.title}>
      <h2>{copy.title}</h2>
      <p>{server ? copy.intro : copy.deleted}</p>
      {server && <Comparison doc={doc} server={server} />}
      <div className="actions">
        <button type="button" className="button primary" onClick={keepDevice}>{server ? copy.keepDevice : copy.keepDeleted}</button>
        <button type="button" className="button secondary" onClick={keepServer}>{server ? copy.keepServer : copy.dropDevice}</button>
      </div>
      {server && <p className="hint">{copy.hint}</p>}
    </section>
  )
}
