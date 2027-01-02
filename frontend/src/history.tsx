import { CalendarRange, Copy, Download, NotebookPen, Pencil, Plus, Timer, Trash2, Upload } from 'lucide-react'
import { Suspense, lazy, useState } from 'react'
import { csvExportUrl, write } from './api'
import { valuesText } from './cardio-format'
import { CsvImportDialog } from './csv-import'
import { calendarDays, dateKey, firstOfMonth, formatDate, fromDateKey, shiftMonth } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { links, navigate } from './navigation'
import type { CardioEntry, Workout, WorkoutStatus, WorkoutSummary } from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'
import { WorkoutResult } from './workout-result'

const copy = messages.historyPage
// The year is looked at now and then.
const YearView = lazy(() => import('./year-view').then((module) => ({ default: module.YearView })))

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
  const year = dateKey(date).slice(0, 4)
  return (
    <section className="panel calendar-panel">
      <header className="panel-heading">
        <h2>{formatDate(dateKey(date), { month: 'long', year: 'numeric' })}</h2>
        <div className="actions">
          <button className="button secondary small" onClick={() => onMove(-1)}>{copy.previousMonth}</button>
          <button className="button secondary small" onClick={() => onMove(1)}>{copy.nextMonth}</button>
          {/* A month ahead can have a planned workout, but its year has nothing to show before it begins. */}
          {year <= currentDate.slice(0, 4) && <a className="button secondary small" href={links.year(year)}>{copy.allOfYear(year)}</a>}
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

/** The cardio of a day. It stands beside the workouts, which the calendar already lists. */
function DayCardio({ day }: { day: string }) {
  const entries = useResource<CardioEntry[]>('/cardio')
  const mine = (entries.data ?? []).filter((entry) => entry.performed_on === day)
  return (
    <>
      <ResourceFeedback {...entries} />
      {mine.length > 0 && (
        <section className="panel day-cardio" aria-labelledby="day-cardio-title">
          <h2 id="day-cardio-title"><a href={links.cardio}>{messages.cardio.title}</a></h2>
          <ul>
            {mine.map((entry) => <li key={entry.id}><strong>{labels.cardioKind[entry.kind]}</strong> {valuesText(entry, entry.kind)}</li>)}
          </ul>
        </section>
      )}
    </>
  )
}

type HistoryView = 'list' | 'calendar' | 'year'

/**
 * `saved` lists the workouts that were just completed or imported: their results come first. `day` is
 * chosen in the calendar, and `year` is the one of the view "year", or the newest with data.
 */
export function TrainingHistory({ notify, saved = [], view: opened = 'list', day = '', year }: {
  notify: (message: string) => void
  saved?: string[]
  view?: HistoryView
  day?: string
  year?: string
}) {
  const workouts = useResource<WorkoutSummary[]>('/workouts')
  const action = useAction()
  const [status, setStatus] = useState<WorkoutStatus | ''>('')
  const [from, setFrom] = useState('')
  const [through, setThrough] = useState('')
  const [view, setView] = useState(opened)
  const [date, setDate] = useState(() => firstOfMonth(day ? fromDateKey(day) : new Date()))
  const [selected, setSelected] = useState(day)
  const [importing, setImporting] = useState(false)
  const [deleting, setDeleting] = useState<WorkoutSummary | null>(null)

  // A result of a workout deleted in the list below would say what is not true any more.
  const known = workouts.latest
  const shown = known ? saved.filter((id) => known.some((row) => row.id === id)) : saved
  const matchingStatus = (workouts.data ?? []).filter((row) => !status || row.status === status)
  const visible = matchingStatus.filter(({ performed_on: day }) => view === 'calendar'
    ? selected ? day === selected : day.startsWith(dateKey(date).slice(0, 7))
    : (!from || day >= from) && (!through || day <= through))

  /** A year has its own address, so the Back button comes back to it from a day. */
  function show(next: HistoryView) {
    if (next === view) return
    if (next === 'year') navigate(links.year())
    else if (view === 'year') navigate(next === 'list' ? links.history : links.historyCalendar)
    else setView(next)
  }

  return (
    <>
      <PageHeader title={messages.trainingHistory}>
        <a className="button secondary" href={links.month()}><CalendarRange size={17} aria-hidden="true" />{messages.month.title}</a>
        <a className="button secondary" href={links.notebookImport}><NotebookPen size={17} aria-hidden="true" />{copy.importNotebook}</a>
        <button className="button secondary" onClick={() => setImporting(true)}><Upload size={17} aria-hidden="true" />{copy.importCsv}</button>
        <a className="button secondary" href={csvExportUrl('workouts')} download><Download size={17} aria-hidden="true" />{copy.exportCsv}</a>
        <a className="button primary" href={links.workoutNew}><Plus size={18} aria-hidden="true" />{messages.enterWorkout}</a>
      </PageHeader>
      <p className="hint">{copy.csvWithoutCardio}{' '}<a className="text-link" href={links.settings}>{messages.settings.data.title}</a></p>
      {shown.length > 0 && <WorkoutResult key={shown.join()} ids={shown} />}
      <ResourceFeedback {...workouts} />
      <Feedback text={action.error} error />
      {workouts.data && (
        <>
          <div className="panel history-controls">
            <div className="segmented" role="group" aria-label={copy.view}>
              {(['list', 'calendar', 'year'] as const).map((item) => <button key={item} aria-pressed={view === item} onClick={() => show(item)}>{copy[item]}</button>)}
            </div>
            {view !== 'year' && (
              <label>
                {copy.status}
                <select value={status} onChange={(event) => setStatus(event.currentTarget.value as WorkoutStatus | '')}>
                  <option value="">{copy.allStatuses}</option>
                  <Options labels={labels.workoutStatus} />
                </select>
              </label>
            )}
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
          {view === 'year' && <Suspense fallback={<p className="loading" role="status">{messages.loading}</p>}><YearView year={year ?? null} /></Suspense>}
          {view === 'calendar' && selected && <DayCardio day={selected} />}
          {view === 'year' ? null : visible.length === 0 ? (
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
                    {row.status === 'draft' && (
                      <a className="button secondary small" href={links.trainWorkout(row.id)}><Timer size={15} aria-hidden="true" />{messages.train.title}</a>
                    )}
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
      {importing && <CsvImportDialog kind="workouts" title={copy.importCsv} help={copy.csvHelp} fileLabel={copy.csvFile}
        onClose={() => setImporting(false)} onImport={(result) => {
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
