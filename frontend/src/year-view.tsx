import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, MouseEvent, PointerEvent } from 'react'
import { formatNumber } from './analytics-format'
import { formatDate } from './dates'
import { useResource } from './hooks'
import { weekLine } from './lighter-week-format'
import { messages } from './messages'
import { monthName } from './month-format'
import { links } from './navigation'
import type { YearData } from './types'
import { ResourceFeedback } from './ui'
import { dayAfterKey, dayText, levelOf, levelText, monthPlaces, neighbourYears, setLevels, today, yearCells } from './year-format'
import type { YearCell } from './year-format'

const copy = messages.year
/** January 1, 2024 was a Monday. */
const weekdays = Array.from({ length: 7 }, (_, index) => formatDate(`2024-01-0${index + 1}`, { weekday: 'short' }))
const place = (week: number, weekday: number) => ({ '--week': week, '--weekday': weekday + 1 }) as CSSProperties

/** What a cell looks like, also in the legend: filled for strength, a dot for cardio, dashed in a lighter week. */
function Mark({ level, cardio, lighter }: { level: number | null; cardio?: boolean; lighter?: boolean }) {
  return <span className="year-mark" data-level={level ?? undefined} data-cardio={cardio || undefined} data-lighter={lighter || undefined} aria-hidden="true" />
}

function Legend() {
  return (
    <ul className="year-legend" aria-label={copy.legend}>
      <li><Mark level={2} />{copy.strength}</li>
      <li><Mark level={null} cardio />{copy.cardio}</li>
      <li><Mark level={2} cardio />{copy.both}</li>
      <li><Mark level={null} lighter />{copy.lighter}</li>
      <li className="year-legend-sets">{copy.setsOfDay}
        <span><Mark level={0} />0</span>
        {setLevels.map((item, index) => <span key={item.from}><Mark level={index + 1} />{levelText(item)}</span>)}
      </li>
    </ul>
  )
}

function Grid({ data, cells }: { data: YearData; cells: YearCell[] }) {
  const open = cells.filter((cell) => !cell.later)
  const [shown, setShown] = useState<string | null>(null)
  const grid = useRef<HTMLDivElement>(null)
  // A first tap says what a day has, as the pointer of a mouse does. The next one opens the day.
  const firstTap = useRef(false)
  // One stop of the Tab key for the whole year. The arrow keys go on from there.
  const stop = shown ?? data.days.at(-1)?.day ?? open.at(-1)?.day
  const current = cells.find((cell) => cell.day === shown)

  const dayOf = (target: EventTarget) => target instanceof Element ? target.closest<HTMLElement>('[data-day]')?.dataset.day ?? null : null

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const day = dayOf(event.target)
    if (day === null || event.altKey || event.ctrlKey || event.metaKey) return
    const across = Number(getComputedStyle(event.currentTarget).getPropertyValue('--across'))
    const next = dayAfterKey(event.key, day, across, open[0].day, open.at(-1)!.day)
    if (next === null) return
    event.preventDefault()
    grid.current?.querySelector<HTMLElement>(`[data-day="${next}"]`)?.focus()
  }

  function onPointerDown(event: PointerEvent) {
    firstTap.current = event.pointerType === 'touch' && dayOf(event.target) !== shown
  }

  function onClick(event: MouseEvent) {
    const day = dayOf(event.target)
    if (day === null || !firstTap.current) return
    firstTap.current = false
    event.preventDefault()
    setShown(day)
  }

  return (
    <>
      <p className="year-day">
        {current ? <>{dayText(current)} <a className="text-link" href={links.historyDay(current.day)}>{copy.openDay}</a></> : copy.pick}
      </p>
      <div className="year-grid" role="group" aria-label={copy.gridLabel(data.year)} ref={grid} onKeyDown={onKeyDown} onPointerDown={onPointerDown} onClick={onClick}
        onPointerOver={(event) => { const day = event.pointerType === 'mouse' ? dayOf(event.target) : null; if (day) setShown(day) }}
        onFocus={(event) => { const day = dayOf(event.target); if (day && !firstTap.current) setShown(day) }}>
        {weekdays.map((name, index) => <span key={name} className="year-weekday" style={place(0, index)} aria-hidden="true">{name}</span>)}
        {monthPlaces(cells).map(({ month, week }) => <span key={month} className="year-month" style={place(week, 0)} aria-hidden="true">{month}</span>)}
        {cells.map((cell) => {
          const mark = <Mark level={levelOf(cell.data)} cardio={!!cell.data?.cardio} lighter={cell.lighter} />
          return cell.later
            ? <span key={cell.day} className="year-cell" data-later="true" style={place(cell.week, cell.weekday)}>{mark}</span>
            : (
              <a key={cell.day} className="year-cell" href={links.historyDay(cell.day)} data-day={cell.day} data-shown={cell.day === shown || undefined} style={place(cell.week, cell.weekday)}
                tabIndex={cell.day === stop ? 0 : -1} aria-label={dayText(cell)} aria-current={cell.day === today() ? 'date' : undefined}>{mark}</a>
            )
        })}
      </div>
    </>
  )
}

function Months({ data }: { data: YearData }) {
  return (
    <details>
      <summary>{copy.months}</summary>
      <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.months}>
        <table className="data-table">
          <thead><tr><th scope="col">{messages.month.choose}</th>{facts.map((key) => <th key={key} scope="col">{copy.facts[key]}</th>)}</tr></thead>
          <tbody>
            {data.months.map((item) => (
              <tr key={item.month}>
                <th scope="row"><a className="text-link" href={links.month(item.month)}>{monthName(item.month)}</a></th>
                {facts.map((key) => <td key={key}>{formatNumber(item[key])}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

const facts = ['workouts', 'weeks', 'sets', 'cardio'] as const

/** A year with one cell for each day. Every number is that of Month summary. */
export function YearView({ year }: { year: string | null }) {
  const resource = useResource<YearData>(`/analytics/year?${new URLSearchParams({ as_of: today(), ...(year !== null && { year }) })}`)
  // The year before stays until the next one is there, so the page does not jump.
  const data = resource.latest
  const { before, after } = data ? neighbourYears(data) : { before: null, after: null }
  return (
    <>
      <ResourceFeedback {...resource} />
      {data && (
        <section className="panel year-panel" aria-labelledby="year-title">
          <header className="panel-heading">
            <h2 id="year-title">{data.until.endsWith('-12-31') ? data.year : copy.soFar(data.year)}</h2>
            <div className="actions">
              {before && <a className="button secondary small" href={links.year(String(before))}><ChevronLeft size={16} aria-hidden="true" />{before}</a>}
              {after && <a className="button secondary small" href={links.year(String(after))}>{after}<ChevronRight size={16} aria-hidden="true" /></a>}
            </div>
          </header>
          {data.days.length === 0 && <p>{copy.empty(data.year)}</p>}
          <Legend />
          <Grid key={data.year} data={data} cells={yearCells(data)} />
          <dl className="year-facts">
            {facts.map((key) => <div key={key}><dt>{copy.facts[key]}</dt><dd>{formatNumber(data.totals[key])}</dd></div>)}
          </dl>
          {data.lighter_weeks.length > 0 && (
            <section aria-labelledby="year-lighter">
              <h3 id="year-lighter">{messages.lighterWeek.name}</h3>
              <ul className="month-others">{data.lighter_weeks.map((week) => <li key={week.id}>{weekLine(week)}</li>)}</ul>
            </section>
          )}
          <Months data={data} />
          <p className="hint">{copy.rules}</p>
        </section>
      )}
    </>
  )
}
