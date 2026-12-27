import { Feather } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { addDays, formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { lastDayFrom, nextFirstDay, weekLine, weekOf, weekSummary } from './lighter-week-format'
import { messages } from './messages'
import { links } from './navigation'
import type { LighterWeek, LighterWeeks } from './types'
import { Dialog, Feedback, ResourceFeedback } from './ui'

const copy = messages.lighterWeek
const PATH = '/lighter-weeks'
const weekPath = (week: LighterWeek, action = '') => `${PATH}/${encodeURIComponent(week.id)}${action}`

/** The first and the last day of a week, both of which belong to it. */
function DaysDialog({ week, onClose, onSaved }: { week: LighterWeek; onClose: () => void; onSaved: () => void }) {
  const [first, setFirst] = useState(week.starts_on)
  const [last, setLast] = useState(week.ends_on)
  const action = useAction()

  function submit(event: FormEvent) {
    event.preventDefault()
    void action.run(() => write<LighterWeeks>(weekPath(week), 'PUT', { starts_on: first, ends_on: last }), onSaved)
  }

  return (
    <Dialog title={copy.change} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={submit}>
        <fieldset className="field-grid" disabled={action.pending}>
          <label>{copy.firstDay}
            <input type="date" required autoFocus value={first} onChange={(event) => {
              const day = event.currentTarget.value
              // The week moves with its first day and keeps its length.
              if (day && first && last >= first) setLast(addDays(day, (Date.parse(last) - Date.parse(first)) / 86_400_000))
              setFirst(day)
            }} />
          </label>
          <label>{copy.lastDay}
            <input type="date" required value={last} min={first || undefined} max={first ? lastDayFrom(first) : undefined}
              onChange={(event) => setLast(event.currentTarget.value)} />
          </label>
        </fieldset>
        <p className="hint">{copy.daysHint}</p>
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" disabled={action.pending} onClick={onClose}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={action.pending}>{action.pending ? messages.saving : copy.save}</button>
        </div>
      </form>
    </Dialog>
  )
}

function StartForm({ data, pending, onStart }: { data: LighterWeeks; pending: boolean; onStart: (first: string) => void }) {
  const [first, setFirst] = useState(() => nextFirstDay(data))
  return (
    <form className="lighter-start" onSubmit={(event) => { event.preventDefault(); onStart(first) }}>
      <label>{copy.firstDay}
        <input type="date" required value={first} aria-describedby="lighter-until" disabled={pending}
          onChange={(event) => setFirst(event.currentTarget.value)} />
      </label>
      <button type="submit" className="button secondary" disabled={pending || !first}>{copy.start}</button>
      <span id="lighter-until" className="hint">{first && copy.sevenDays(formatDate(lastDayFrom(first)))}</span>
    </form>
  )
}

/** The owner's lighter weeks on Next workout: to switch one on, to end it, and to correct or undo it. */
export function LighterWeekControl({ notify, onChanged }: { notify: (text: string) => void; onChanged: () => void }) {
  const resource = useResource<LighterWeeks>(PATH)
  const [editing, setEditing] = useState<LighterWeek | null>(null)
  const action = useAction()
  const summary = useRef<HTMLElement>(null)
  const refocus = useRef(false)
  const data = resource.latest
  const busy = action.pending || resource.pending
  // The button of a week that is gone takes the focus with it. The way back in is the summary.
  useEffect(() => {
    if (busy || !refocus.current) return
    refocus.current = false
    if (document.activeElement === document.body) summary.current?.focus()
  }, [busy])

  if (!data) return resource.error === null ? null : <ResourceFeedback {...resource} />
  const running = data.weeks.some((week) => week.state === 'current')

  function done(text: string) {
    notify(text)
    refocus.current = true
    resource.refresh()
    onChanged()
  }

  function row(week: LighterWeek) {
    const line = weekLine(week)
    return (
      <li key={week.id}>
        <span className="settings-name">
          <span><strong>{line}</strong>{copy.state[week.state] && ` · ${copy.state[week.state]}`}</span>
          {week.can_end && week.keeps_today && <span className="hint">{copy.endHint}</span>}
        </span>
        <span className="actions">
          {week.can_end && (
            <button type="button" className="button secondary small" disabled={busy}
              onClick={() => void action.run(() => write<LighterWeeks>(weekPath(week, '/end'), 'POST'), () => done(copy.ended))}>
              {copy.end}
            </button>
          )}
          <button type="button" className="button subtle small" disabled={busy} aria-label={copy.changeLabel(line)}
            onClick={() => setEditing(week)}>{copy.change}</button>
          <button type="button" className="button subtle small" disabled={busy} aria-label={copy.undoLabel(line)}
            onClick={() => void action.run(() => write<void>(weekPath(week), 'DELETE'), () => done(copy.undone))}>{copy.undo}</button>
        </span>
      </li>
    )
  }

  return (
    <details className="plan-gym lighter-week" data-on={running || undefined}>
      <summary ref={summary}><Feather size={16} aria-hidden="true" />{weekSummary(data)}</summary>
      <div className="lighter-body">
        {data.weeks.length > 0 && <ul className="settings-list" aria-label={copy.weeks}>{data.weeks.map(row)}</ul>}
        <p className="muted">
          {copy.intro} {copy.after}{' '}
          {copy.shares(data.load_percent, data.sets_percent)} <a className="text-link" href={links.settings}>{messages.settings.title}</a>.
        </p>
        <StartForm key={nextFirstDay(data)} data={data} pending={busy} onStart={(first) => {
          void action.run(() => write<LighterWeeks>(PATH, 'POST', { starts_on: first }),
            () => done(copy.started(formatDate(first), formatDate(lastDayFrom(first)))))
        }} />
        <Feedback text={action.error} error />
      </div>
      {editing && (
        <DaysDialog week={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); done(copy.changed) }} />
      )}
    </details>
  )
}

/** Where ordinary targets are shown on a day of a lighter week, so that nobody takes them for the lighter ones. */
export function OrdinaryTargetsNote({ day }: { day: string }) {
  const { latest } = useResource<LighterWeeks>(PATH)
  const week = latest && weekOf(latest, day)
  return week ? <p className="lighter-note"><Feather size={18} aria-hidden="true" />{copy.ordinaryTargets(formatDate(week.ends_on))}</p> : null
}
