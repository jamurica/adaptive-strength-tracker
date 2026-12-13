import { Copy, Download, Pencil, Plus, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { csvExportUrl, uploadCsv, write } from './api'
import { calendarDays, dateKey, firstOfMonth, formatDate, shiftMonth } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { links, navigate } from './navigation'
import type { TransferResult, Workout, WorkoutStatus, WorkoutSummary } from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.historyPage

function ImportDialog({
  onClose, onImport,
}: {
  onClose: () => void
  onImport: (result: TransferResult) => void
}) {
  const [file, setFile] = useState<File | null>(null)
  const action = useAction()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (file) void action.run(() => uploadCsv<TransferResult>(file), onImport)
  }

  return (
    <Dialog title={copy.importCsv} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={submit}>
        <p className="muted">{copy.csvHelp}</p>
        <label>
          {copy.csvFile}
          <input type="file" accept=".csv,text/csv" required disabled={action.pending}
            onChange={(event) => setFile(event.currentTarget.files?.[0] ?? null)} />
        </label>
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={!file || action.pending}>
            {action.pending ? messages.saving : copy.importCsv}
          </button>
        </div>
      </form>
    </Dialog>
  )
}

function DeleteDialog({
  workout, onClose, onDelete,
}: {
  workout: WorkoutSummary
  onClose: () => void
  onDelete: () => void
}) {
  const action = useAction()
  return (
    <Dialog title={messages.deleteWorkout} onClose={onClose} busy={action.pending}>
      <p className="muted">{copy.deleteWarning(workout.title)}</p>
      <Feedback text={action.error} error />
      <div className="actions end">
        <button className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
        <button className="button danger" disabled={action.pending}
          onClick={() => void action.run(() => write<void>(`/workouts/${workout.id}`, 'DELETE'), onDelete)}>
          {messages.deleteWorkout}
        </button>
      </div>
    </Dialog>
  )
}

function Calendar({
  date, workouts, selected, onMove, onSelect,
}: {
  date: Date
  workouts: WorkoutSummary[]
  selected: string
  onMove: (direction: number) => void
  onSelect: (date: string) => void
}) {
  const counts = new Map<string, number>()
  for (const workout of workouts) {
    counts.set(workout.performed_on, (counts.get(workout.performed_on) ?? 0) + 1)
  }
  const monday = new Date(2024, 0, 1, 12)
  const currentDate = dateKey(new Date())
  return (
    <section className="panel calendar-panel">
      <header className="panel-heading">
        <h2>{formatDate(dateKey(date), { month: 'long', year: 'numeric' })}</h2>
        <div className="actions">
          <button className="button secondary small" onClick={() => onMove(-1)}>{copy.previousMonth}</button>
          <button className="button secondary small" onClick={() => onMove(1)}>{copy.nextMonth}</button>
        </div>
      </header>
      <div className="calendar-grid">
        {Array.from({ length: 7 }, (_, index) => {
          const weekday = dateKey(new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + index, 12))
          return <span key={weekday} className="calendar-weekday">{formatDate(weekday, { weekday: 'short' })}</span>
        })}
        {calendarDays(date).map((day, index) => {
          if (day === null) return <span key={`blank-${index}`} aria-hidden="true" />
          const key = dateKey(day)
          const count = counts.get(key) ?? 0
          return (
            <button type="button" key={key} className={`calendar-day ${count ? 'has-workout' : ''}`}
              aria-current={key === currentDate ? 'date' : undefined}
              aria-label={copy.dayLabel(formatDate(key, { dateStyle: 'full' }), count)}
              aria-pressed={key === selected} onClick={() => onSelect(key === selected ? '' : key)}>
              <span>{day.getDate()}</span>
              {count > 0 && <span className="calendar-count" aria-hidden="true">{count}</span>}
            </button>
          )
        })}
      </div>
      {selected && <button className="text-link" onClick={() => onSelect('')}>{copy.allDays}</button>}
    </section>
  )
}

export function TrainingHistory({ notify }: { notify: (message: string) => void }) {
  const workouts = useResource<WorkoutSummary[]>('/workouts')
  const action = useAction()
  const [status, setStatus] = useState<WorkoutStatus | ''>('')
  const [from, setFrom] = useState('')
  const [through, setThrough] = useState('')
  const [view, setView] = useState<'list' | 'calendar'>('list')
  const [date, setDate] = useState(() => firstOfMonth(new Date()))
  const [selected, setSelected] = useState('')
  const [importing, setImporting] = useState(false)
  const [deleting, setDeleting] = useState<WorkoutSummary | null>(null)

  const matchingStatus = (workouts.data ?? []).filter((row) => !status || row.status === status)
  const visible = matchingStatus.filter(({ performed_on: day }) => view === 'calendar'
    ? selected ? day === selected : day.startsWith(dateKey(date).slice(0, 7))
    : (!from || day >= from) && (!through || day <= through))

  return (
    <>
      <PageHeader title={messages.trainingHistory}>
        <button className="button secondary" onClick={() => setImporting(true)}><Upload size={17} aria-hidden="true" />{copy.importCsv}</button>
        <a className="button secondary" href={csvExportUrl} download><Download size={17} aria-hidden="true" />{copy.exportCsv}</a>
        <a className="button primary" href={links.workoutNew}><Plus size={18} aria-hidden="true" />{messages.startWorkout}</a>
      </PageHeader>
      <ResourceFeedback {...workouts} />
      <Feedback text={action.error} error />
      {workouts.data && (
        <>
          <div className="panel history-controls">
            <div className="segmented" role="group" aria-label={copy.view}>
              <button aria-pressed={view === 'list'} onClick={() => setView('list')}>{copy.list}</button>
              <button aria-pressed={view === 'calendar'} onClick={() => setView('calendar')}>{copy.calendar}</button>
            </div>
            <label>
              {copy.status}
              <select value={status} onChange={(event) => setStatus(event.currentTarget.value as WorkoutStatus | '')}>
                <option value="">{copy.allStatuses}</option>
                <Options labels={labels.workoutStatus} />
              </select>
            </label>
            {view === 'list' && (
              <>
                <label>{copy.from}<input type="date" value={from} max={through || undefined} onChange={(event) => setFrom(event.currentTarget.value)} /></label>
                <label>{copy.through}<input type="date" value={through} min={from || undefined} onChange={(event) => setThrough(event.currentTarget.value)} /></label>
              </>
            )}
          </div>
          {view === 'calendar' && (
            <Calendar date={date} workouts={matchingStatus} selected={selected} onSelect={setSelected}
              onMove={(direction) => { setDate(shiftMonth(date, direction)); setSelected('') }} />
          )}
          {visible.length === 0 ? (
            <div className="panel empty-state">
              <p>{workouts.data.length > 0 ? copy.empty : copy.noHistory}</p>
            </div>
          ) : (
            <ul className="history-list">
              {visible.map((row) => (
                <li className="panel history-row" key={row.id}>
                  <div>
                    <div className="history-row-title">
                      <h2><a href={links.workout(row.id)}>{row.title}</a></h2>
                      <span className={`status-pill ${row.status}`}>{labels.workoutStatus[row.status]}</span>
                    </div>
                    <div className="metadata">
                      <time dateTime={row.performed_on}>{formatDate(row.performed_on)}</time>
                      <span>{copy.exerciseCount(row.exercise_count)}</span>
                      <span>{copy.setCount(row.set_count)}</span>
                    </div>
                    {row.discomfort.length > 0 && (
                      <ul className="metadata discomfort-list">
                        {row.discomfort.map((item, index) => (
                          <li key={index}>{copy.discomfort(item.exercise_name, item.discomfort)}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  <div className="actions">
                    <a className="button secondary small" href={links.workout(row.id)}><Pencil size={15} aria-hidden="true" />{copy.edit}</a>
                    <button className="button secondary small" disabled={action.pending}
                      onClick={() => void action.run(
                        () => write<Workout>(`/workouts/${row.id}/copy`, 'POST', { performed_on: dateKey(new Date()) }),
                        (duplicate) => navigate(links.workout(duplicate.id)),
                      )}><Copy size={15} aria-hidden="true" />{copy.copy}</button>
                    <button className="button subtle small" onClick={() => setDeleting(row)}><Trash2 size={15} aria-hidden="true" />{copy.delete}</button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      {importing && <ImportDialog onClose={() => setImporting(false)} onImport={(result) => {
        setImporting(false)
        workouts.refresh()
        notify(copy.imported(result.created, result.skipped))
      }} />}
      {deleting && <DeleteDialog workout={deleting} onClose={() => setDeleting(null)} onDelete={() => {
        notify(copy.deleted(deleting.title))
        setDeleting(null)
        workouts.refresh()
      }} />}
    </>
  )
}
