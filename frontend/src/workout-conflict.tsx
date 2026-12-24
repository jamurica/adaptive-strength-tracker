import { messages } from './messages'
import { differentFields, exerciseLines, loadingLine, momentText } from './train-format'
import type { Workout } from './types'
import { compareVersions, contentOf, differentOrder, takeDevice, takeServer } from './workout-log'
import type { DeviceWorkout, LoggedExercise } from './workout-log'
import { workoutStore } from './workout-store'
import { workoutSender } from './workout-sync'

const copy = messages.train.conflict

function Version({ title, entry, other }: { title: string; entry: LoggedExercise | null; other: LoggedExercise | null }) {
  const loading = entry && loadingLine(entry, other)
  return (
    <div>
      <h4>{title}</h4>
      {loading && <p>{loading}</p>}
      {entry ? <ul>{exerciseLines(entry).map((line, index) => <li key={index}>{line}</li>)}</ul> : <p className="muted">{copy.absent}</p>}
    </div>
  )
}

function Comparison({ doc, server }: { doc: DeviceWorkout; server: Workout }) {
  const fields = differentFields(doc.content, server)
  const rows = compareVersions(doc.content, contentOf(server))
  const same = rows.filter((row) => !row.different)
  const now = new Date()
  return (
    <>
      <p className="muted">
        {copy.device}: {copy.changedAt(momentText(doc.saved_at, now))} · {copy.server}:{' '}
        {copy.changedAt(momentText(server.updated_at, now))}
      </p>
      {differentOrder(doc.content, contentOf(server)) && <p>{copy.order}</p>}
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
            <Version title={copy.device} entry={row.device} other={row.server} />
            <Version title={copy.server} entry={row.server} other={row.device} />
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
  const keepServer = () => {
    workoutStore.update(doc.id, (current) => takeServer(current, server, new Date().toISOString()))
    // The question may have waited, and the server may have moved on in the meantime.
    workoutSender.refresh(doc.id)
  }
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
