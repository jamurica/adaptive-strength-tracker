import { HeartPulse, NotebookPen, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Bar, BarChart, CartesianGrid, Rectangle, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { BarShapeProps } from 'recharts'
import { formatNumber } from './analytics-format'
import { write } from './api'
import { CardioFields } from './cardio-fields'
import type { CardioValues } from './cardio-fields'
import { distanceText, durationText, paceText, valuesText } from './cardio-format'
import { chartTheme } from './chart-theme'
import { ChartFigure } from './charts'
import { addDays, dateKey, formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { links } from './navigation'
import type { CardioBest, CardioEntry, CardioKind, CardioSummary, CardioWeek } from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.cardio
/** The newest entries; a button shows the rest. */
const SHOWN = 20

function EntryDialog({ existing, onClose, onSave }: {
  existing?: CardioEntry
  onClose: () => void
  onSave: (entry: CardioEntry) => void
}) {
  const [date, setDate] = useState(existing?.performed_on ?? dateKey(new Date()))
  const [values, setValues] = useState<CardioValues>({
    kind: existing?.kind ?? 'run', duration_s: existing?.duration_s ?? null, distance_m: existing?.distance_m ?? null,
  })
  const [notes, setNotes] = useState(existing?.notes ?? '')
  const [validation, setValidation] = useState<string | null>(null)
  const action = useAction()

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (values.duration_s === null && values.distance_m === null) {
      setValidation(copy.required)
      return
    }
    setValidation(null)
    const payload = { ...values, performed_on: date, notes: notes.trim() || null }
    void action.run(
      () => existing ? write<CardioEntry>(`/cardio/${existing.id}`, 'PUT', payload) : write<CardioEntry>('/cardio', 'POST', payload),
      onSave,
    )
  }

  return (
    <Dialog title={existing ? copy.edit : copy.add} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={save}>
        <fieldset className="field-grid" disabled={action.pending}>
          <label className="full-width">{copy.fields.date}
            <input type="date" required max={dateKey(new Date())} value={date} onChange={(event) => setDate(event.currentTarget.value)} />
          </label>
          <div className="full-width"><CardioFields values={values} onChange={setValues} /></div>
          <p className="hint full-width">{copy.either}</p>
          <label className="full-width">{copy.fields.notes}
            <textarea rows={2} maxLength={2000} value={notes} onChange={(event) => setNotes(event.currentTarget.value)} />
          </label>
        </fieldset>
        <Feedback text={validation ?? action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={action.pending}>{action.pending ? messages.saving : copy.save}</button>
        </div>
      </form>
    </Dialog>
  )
}

function DeleteDialog({ entry, onClose, onDelete }: { entry: CardioEntry; onClose: () => void; onDelete: () => void }) {
  const action = useAction()
  return (
    <Dialog title={copy.delete} onClose={onClose} busy={action.pending}>
      <p className="muted">{copy.deleteWarning(entryName(entry))}</p>
      <Feedback text={action.error} error />
      <div className="actions end">
        <button className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
        <button className="button danger" disabled={action.pending}
          onClick={() => void action.run(() => write<void>(`/cardio/${entry.id}`, 'DELETE'), onDelete)}>
          {copy.delete}
        </button>
      </div>
    </Dialog>
  )
}

function entryName(entry: CardioEntry): string {
  return copy.entryName(labels.cardioKind[entry.kind], formatDate(entry.performed_on))
}

type Measure = 'duration_s' | 'distance_m'

const measures = {
  duration_s: { scale: 60, color: chartTheme.series[0], text: durationText, missing: 'without_duration', ...copy.charts.duration },
  distance_m: { scale: 1000, color: chartTheme.series[2], text: (metres: number) => distanceText(metres, null), missing: 'without_distance', ...copy.charts.distance },
} as const

function weekLabel(week: CardioWeek) {
  return formatDate(week.week_start, { month: 'short', day: 'numeric' })
}

function WeekTooltip({ week, measure }: { week: CardioWeek; measure: Measure }) {
  const { text, title, missing } = measures[measure]
  return (
    <div className="chart-tooltip">
      <strong>{copy.weekRange(weekLabel(week), formatDate(addDays(week.week_start, 6), { month: 'short', day: 'numeric' }))}</strong>
      <span>{title}: {text(week[measure])}</span>
      <span>{copy.entries(week.entries)}</span>
      {week[missing] > 0 && <span className="muted">{measures[measure].missingNote(week[missing])}</span>}
    </div>
  )
}

/** One measure, one chart: the time and the distance have no common scale. */
function WeekChart({ weeks, measure }: { weeks: CardioWeek[]; measure: Measure }) {
  const { scale, color, title, axis, text, missing, missingNote } = measures[measure]
  const bars = weeks.map((week) => ({ label: weekLabel(week), value: week[measure] / scale, week }))
  const tick = { fill: chartTheme.tick, fontSize: chartTheme.fontSize }
  const total = weeks.reduce((sum, week) => sum + week[measure], 0)
  const left = weeks.reduce((sum, week) => sum + week[missing], 0)
  return (
    <section className="panel cardio-chart" aria-label={title}>
      <h2>{title}</h2>
      <ChartFigure label={title} summary={[copy.chartSummary(text(total), axis), left > 0 && missingNote(left)].filter(Boolean).join(' ')}
        table={(
          <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel(title)}>
            <table className="data-table">
              <thead><tr><th scope="col">{copy.week}</th><th scope="col">{title}</th><th scope="col">{copy.count}</th></tr></thead>
              <tbody>
                {weeks.map((week) => (
                  <tr key={week.week_start}>
                    <th scope="row">{formatDate(week.week_start)}</th>
                    <td>{week.entries > week[missing] ? text(week[measure]) : '—'}</td>
                    <td>{week.entries}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={bars} margin={{ top: 12, right: 12, bottom: 4, left: 0 }} title={title}>
            <CartesianGrid vertical={false} stroke={chartTheme.grid} />
            <XAxis dataKey="label" stroke={chartTheme.axis} tick={tick} tickLine={false} />
            <YAxis width={44} tickFormatter={(value: number) => formatNumber(value)} stroke={chartTheme.axis} tick={tick} tickLine={false} axisLine={false} />
            <Tooltip isAnimationActive={false} cursor={{ fill: '#ffffff0d' }} content={({ active, payload }) => {
              const bar = payload?.[0]?.payload as (typeof bars)[number] | undefined
              return active && bar ? <WeekTooltip week={bar.week} measure={measure} /> : null
            }} />
            <Bar dataKey="value" name={title} maxBarSize={24} isAnimationActive={false}
              // The week in progress is an outline, as in the volume chart. The summary says so in words.
              shape={(props: BarShapeProps) => {
                const open = props.index === bars.length - 1
                return (
                  <Rectangle x={props.x} y={props.y} width={props.width} height={props.height} radius={[4, 4, 0, 0]}
                    fill={open ? chartTheme.surface : color} stroke={color} strokeWidth={open ? 2 : 0} strokeDasharray={open ? '4 3' : undefined} />
                )
              }} />
          </BarChart>
        </ResponsiveContainer>
      </ChartFigure>
    </section>
  )
}

function Best({ best }: { best: CardioBest }) {
  const { longest, fastest, kind } = best
  return (
    <li className="panel collection-card">
      <div className="panel-heading"><h3>{labels.cardioKind[kind]}</h3><span className="muted">{copy.entries(best.entries)}</span></div>
      <dl className="description-list">
        <div>
          <dt>{copy.longest}</dt>
          <dd><strong>{best.longest_by === 'distance' ? distanceText(longest.distance_m ?? 0, kind) : durationText(longest.duration_s ?? 0)}</strong>
            {' '}<span className="muted">{formatDate(longest.performed_on)}</span></dd>
        </div>
        <div>
          <dt>{copy.fastest}</dt>
          <dd>{fastest?.pace ? (
            <><strong>{paceText(fastest.pace)}</strong>{' '}<span className="muted">{copy.fastestOf(distanceText(fastest.distance_m ?? 0, kind), formatDate(fastest.performed_on))}</span></>
          ) : <span className="muted">{copy.noFastest}</span>}</dd>
        </div>
      </dl>
    </li>
  )
}

export function CardioPage({ notify }: { notify: (message: string) => void }) {
  const [kind, setKind] = useState<CardioKind | ''>('')
  const [all, setAll] = useState(false)
  const [editing, setEditing] = useState<CardioEntry | 'new' | null>(null)
  const [deleting, setDeleting] = useState<CardioEntry | null>(null)
  const entries = useResource<CardioEntry[]>('/cardio')
  const summary = useResource<CardioSummary>(`/cardio/summary?as_of=${dateKey(new Date())}${kind && `&kind=${kind}`}`)
  const chosen = entries.data?.filter((entry) => !kind || entry.kind === kind) ?? []
  const refresh = () => { entries.refresh(); summary.refresh() }

  return (
    <>
      <PageHeader title={copy.title}>
        <a className="button secondary" href={links.notebookImport}><NotebookPen size={17} aria-hidden="true" />{messages.notebook.title}</a>
        <button className="button primary" onClick={() => setEditing('new')}><Plus size={18} aria-hidden="true" />{copy.add}</button>
      </PageHeader>
      <p className="muted page-intro">{copy.intro}</p>
      <ResourceFeedback {...entries} />
      {entries.data?.length === 0 && (
        <div className="panel empty-state"><HeartPulse size={26} aria-hidden="true" /><p>{copy.empty}</p></div>
      )}
      {Boolean(entries.data?.length) && (
        <>
          <div className="panel history-controls">
            <label>{copy.fields.kind}
              <select value={kind} onChange={(event) => setKind(event.currentTarget.value as CardioKind | '')}>
                <option value="">{copy.allKinds}</option>
                <Options labels={labels.cardioKind} />
              </select>
            </label>
          </div>
          {!entries.pending && <ResourceFeedback {...summary} />}
          {summary.data && (
            <>
              <div className="cardio-charts">
                <WeekChart weeks={summary.data.weeks} measure="duration_s" />
                <WeekChart weeks={summary.data.weeks} measure="distance_m" />
              </div>
              <section className="cardio-section" aria-labelledby="cardio-bests">
                <h2 id="cardio-bests">{copy.bests}</h2>
                <p className="hint">{copy.bestsHint}</p>
                <ul className="collection-grid">
                  {summary.data.bests.filter((best) => !kind || best.kind === kind).map((best) => <Best key={best.kind} best={best} />)}
                </ul>
              </section>
            </>
          )}
          <section className="panel cardio-section" aria-labelledby="cardio-entries">
            <h2 id="cardio-entries">{copy.list}</h2>
            {chosen.length === 0 && <p className="muted">{copy.noneOfKind}</p>}
            <ul className="cardio-list">
              {(all ? chosen : chosen.slice(0, SHOWN)).map((entry) => (
                <li key={entry.id}>
                  <div>
                    <p><strong>{labels.cardioKind[entry.kind]}</strong>{' '}<time className="muted" dateTime={entry.performed_on}>{formatDate(entry.performed_on)}</time></p>
                    <p>{valuesText(entry, entry.kind)}</p>
                    {entry.notes && <p className="muted">{entry.notes}</p>}
                  </div>
                  <div className="actions">
                    <button className="icon-button" aria-label={copy.editLabel(entryName(entry))} onClick={() => setEditing(entry)}>
                      <Pencil size={17} aria-hidden="true" />
                    </button>
                    <button className="icon-button" aria-label={copy.deleteLabel(entryName(entry))} onClick={() => setDeleting(entry)}>
                      <Trash2 size={17} aria-hidden="true" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
            {!all && chosen.length > SHOWN && (
              <button className="button secondary" onClick={() => setAll(true)}>{copy.showAll(chosen.length)}</button>
            )}
          </section>
        </>
      )}
      {editing && (
        <EntryDialog existing={editing === 'new' ? undefined : editing} onClose={() => setEditing(null)} onSave={(entry) => {
          notify(copy.saved(entryName(entry)))
          setEditing(null)
          refresh()
        }} />
      )}
      {deleting && (
        <DeleteDialog entry={deleting} onClose={() => setDeleting(null)} onDelete={() => {
          notify(copy.deleted(entryName(deleting)))
          setDeleting(null)
          refresh()
        }} />
      )}
    </>
  )
}
