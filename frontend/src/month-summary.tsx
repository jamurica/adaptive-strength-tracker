import { ChevronLeft, ChevronRight, Printer } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import { differenceText, formatNumber } from './analytics-format'
import { dateKey, formatDate } from './dates'
import { useResource } from './hooks'
import { weekLine } from './lighter-week-format'
import { labels, messages } from './messages'
import {
  PRINTED_EXERCISES, SHOWN_CHANGES, cardioTotalsText, changeText, exerciseRecords, logStartText, monthChoices, monthName,
  noComparisonText, otherEstimates, percentText, periodName, printSize, shiftedMonth, shortMonth, spreadText,
} from './month-format'
import { links, navigate } from './navigation'
import { formatKg, formatRecordValue, groupKey, groupTitle, recordLabel } from './records-format'
import type { ComparisonGroup, MonthSummaryData, PersonalRecord } from './types'
import { PageHeader, ResourceFeedback } from './ui'

const copy = messages.month
/** Equipment of two gyms can have the same name, so the key has its ID. */
const rowKey = (group: ComparisonGroup & { exercise_id: string }) => `${group.exercise_id}|${groupKey(group)}`

interface Row {
  key: string
  label: ReactNode
  /** This month, the month before and, where there is one, the change. */
  values: ReactNode[]
}

function MonthTable({ label, columns, rows }: { label: string; columns: string[]; rows: Row[] }) {
  return (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel(label)}>
      <table className="data-table">
        <thead><tr>{columns.map((column) => <th scope="col" key={column}>{column}</th>)}</tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{row.label}</th>
              {row.values.map((value, index) => <td key={index}>{value}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="panel month-section" aria-label={title}>
      <h2>{title}</h2>
      {hint && <p className="hint">{hint}</p>}
      {children}
    </section>
  )
}

function recordText(record: PersonalRecord, group: ComparisonGroup) {
  return messages.result.record(recordLabel(record, group), formatRecordValue(record.value, record.unit),
    formatRecordValue(record.previous!.value, record.unit), formatDate(record.previous!.performed_on))
}

function Records({ data }: { data: MonthSummaryData }) {
  const exercises = exerciseRecords(data)
  return (
    <Section title={copy.records} hint={copy.recordsHint}>
      {exercises.length === 0 ? <p className="muted">{copy.noRecords}</p> : (
        <ul className="month-records">
          {exercises.map(({ group, records: [main, ...others] }, index) => (
            <li key={rowKey(group)} className={index < PRINTED_EXERCISES ? undefined : 'not-printed'}>
              <a className="text-link" href={links.records(group.exercise_id)}>{group.exercise_name}</a>
              <span className="muted"> {groupTitle(group)}</span>
              <p>{recordText(main, group)}</p>
              {others.length > 0 && (
                <details>
                  <summary>{copy.moreRecords(others.length)}</summary>
                  <ul>
                    {others.map((record) => (
                      <li key={`${record.metric}-${record.at_weight_kg}-${record.at_repetitions}`}>{recordText(record, group)}</li>
                    ))}
                  </ul>
                </details>
              )}
            </li>
          ))}
        </ul>
      )}
      {exercises.length > PRINTED_EXERCISES && (
        <p className="print-only">{copy.notPrinted(exercises.length - PRINTED_EXERCISES)}</p>
      )}
    </Section>
  )
}

function TwoLines({ value, note }: { value: string; note: string }) {
  return <>{value}<span className="muted month-group">{note}</span></>
}

function Estimates({ data, columns }: { data: NonNullable<MonthSummaryData['estimates']>; columns: string[] }) {
  const others = otherEstimates(data)
  return (
    <Section title={copy.estimates} hint={copy.estimatesHint}>
      {data.changes.length === 0 ? <p className="muted">{copy.noChanges}</p> : (
        <MonthTable label={copy.estimates} columns={[copy.exercise, ...columns, copy.change, copy.spread]}
          rows={data.changes.slice(0, SHOWN_CHANGES).map((item) => ({
            key: rowKey(item.group),
            label: <>
              <a className="text-link" href={links.progress(item.group.exercise_id)}>{item.group.exercise_name}</a>
              <span className="muted month-group">{groupTitle(item.group)}</span>
            </>,
            values: [
              <TwoLines value={formatKg(item.current.value_kg)} note={copy.workoutsBehind(item.current_sessions)} />,
              <TwoLines value={formatKg(item.previous.value_kg)} note={copy.workoutsBehind(item.previous_sessions)} />,
              <TwoLines value={differenceText(item.difference, 'kg')} note={percentText(item.change_pct)} />,
              spreadText(item.spread_pct),
            ],
          }))} />
      )}
      {others.length > 0 && <ul className="month-others">{others.map((text) => <li key={text}>{text}</li>)}</ul>}
    </Section>
  )
}

function Plan({ plan, month, columns: [current, previous] }: { plan: NonNullable<MonthSummaryData['plan']>; month: string; columns: string[] }) {
  // In the month in which the plan was made there is nothing to stand beside it.
  const compared = plan.created_on.slice(0, 7) < month
  return (
    <Section title={copy.plan} hint={copy.planHint(plan.plan_name)}>
      {plan.modules.length > 0 && (
        <MonthTable label={copy.plan} columns={[copy.module, current, ...(compared ? [previous] : [])]}
          rows={plan.modules.map((item) => ({
            key: item.label,
            label: copy.moduleName(item.label, item.name),
            values: [String(item.current), ...(item.previous !== null ? [String(item.previous)] : [])],
          }))} />
      )}
      {!compared && <p className="hint">{copy.planSince(formatDate(plan.created_on))}</p>}
      {plan.outside > 0 && <p>{copy.outside(plan.outside)}</p>}
      {plan.unclear > 0 && <p>{copy.unclear(plan.unclear)}</p>}
    </Section>
  )
}

function Summary({ data }: { data: MonthSummaryData }) {
  const columns = [periodName(data.current, data.finished), periodName(data.previous, data.finished)]
  const compared = data.comparable ? [...columns, copy.change] : columns
  const pair = (current: number, previous: number, difference: string) =>
    [formatNumber(current), formatNumber(previous), ...(data.comparable ? [difference] : [])]
  const { recorded: now, previous_recorded: before } = data
  const share = (key: 'sleep' | 'energy' | 'soreness' | 'complete') =>
    [copy.of(now[key], now.workouts), copy.of(before[key], before.workouts)]
  const notes = [noComparisonText(data), logStartText(data)].filter((text) => text !== null)
  const lighter = [...data.lighter_weeks, ...data.previous_lighter_weeks.filter((week) =>
    !data.lighter_weeks.some((other) => other.id === week.id))]
  const nothing = data.workouts.current === 0 && data.workouts.previous === 0
  return (
    <>
      {data.workouts.current === 0 && <p className="month-note">{copy.noWorkout(monthName(data.month))}</p>}
      {!nothing && notes.map((text) => <p className="month-note" key={text}>{text}</p>)}
      <div className="month-columns">
        {!nothing && (
          <div>
            <Section title={copy.training} hint={copy.trainingHint}>
              <MonthTable label={copy.training} columns={[copy.count, ...compared]}
                rows={(['workouts', 'weeks', 'sets'] as const).map((key) => ({
                  key, label: copy.rows[key], values: pair(data[key].current, data[key].previous, changeText(data[key].difference)),
                }))} />
            </Section>
            {data.sets.current > 0 && (
              <Section title={copy.muscles} hint={copy.musclesHint}>
                <MonthTable label={copy.muscles} columns={[messages.volume.muscle, ...compared]}
                  rows={data.muscles.map((item) => ({
                    key: item.muscle,
                    label: item.name,
                    values: [
                      copy.muscleSets(formatNumber(item.current_weighted_sets), item.current_direct_sets),
                      copy.muscleSets(formatNumber(item.previous_weighted_sets), item.previous_direct_sets),
                      ...(data.comparable ? [changeText(item.difference)] : []),
                    ],
                  }))} />
                {data.unassigned_sets > 0 && <p className="hint">{copy.unassigned(data.unassigned_sets)}</p>}
              </Section>
            )}
            {data.plan && <Plan plan={data.plan} month={data.month} columns={columns} />}
            {lighter.length > 0 && (
              <Section title={messages.lighterWeek.name}>
                <ul className="month-others">{lighter.map((week) => <li key={week.id}>{weekLine(week)}</li>)}</ul>
              </Section>
            )}
            <Section title={copy.recorded}>
              <MonthTable label={copy.recorded} columns={[copy.count, ...columns]} rows={[
                { key: 'rir', label: copy.rows.rir, values: [copy.of(now.with_rir, now.working_sets), copy.of(before.with_rir, before.working_sets)] },
                { key: 'sleep', label: copy.rows.sleep, values: share('sleep') },
                { key: 'energy', label: copy.rows.energy, values: share('energy') },
                { key: 'soreness', label: copy.rows.soreness, values: share('soreness') },
                { key: 'complete', label: copy.rows.complete, values: share('complete') },
              ]} />
            </Section>
          </div>
        )}
        <div>
          {data.workouts.current > 0 && <Records data={data} />}
          {data.workouts.current > 0 && data.estimates && <Estimates data={data.estimates} columns={[shortMonth(data.current), shortMonth(data.previous)]} />}
          {data.cardio.length > 0 && (
            <Section title={messages.cardio.title}>
              <MonthTable label={messages.cardio.title} columns={[messages.cardio.fields.kind, ...columns]}
                rows={data.cardio.map((item) => ({
                  key: item.kind, label: labels.cardioKind[item.kind],
                  values: [cardioTotalsText(item.current, item.kind), cardioTotalsText(item.previous, item.kind)],
                }))} />
            </Section>
          )}
        </div>
      </div>
      <p className="hint month-rules">{copy.rules(data.model.version, data.strength_model.version)}</p>
    </>
  )
}

/** One month beside the month before, on the screen and on one printed page. */
export function MonthSummaryPage({ month }: { month: string | null }) {
  const query = new URLSearchParams({ as_of: dateKey(new Date()), ...(month !== null && { month }) })
  const resource = useResource<MonthSummaryData>(`/analytics/month?${query.toString()}`)
  // The month before stays until the next one is there, so its buttons and the choice keep the focus.
  const data = resource.latest
  const earlier = useRef<HTMLAnchorElement>(null)
  const later = useRef<HTMLAnchorElement>(null)
  const used = useRef(false)
  useEffect(() => {
    if (!used.current) return
    used.current = false
    // At the first and the last month the button that was used is gone, and its neighbour takes over.
    if (document.activeElement === document.body) (earlier.current ?? later.current)?.focus()
  }, [data])
  const follow = () => { used.current = true }
  const before = data && data.first_month !== null && data.first_month < data.month ? shiftedMonth(data.month, -1) : null
  const after = data && data.month < data.latest_month ? shiftedMonth(data.month, 1) : null
  return (
    <div className={`month-page ${data ? printSize(data) : ''}`}>
      <PageHeader title={data ? copy.titleOf(monthName(data.month), data.finished) : copy.title}>
        {before && <a ref={earlier} className="button secondary" onClick={follow} href={links.month(before)}><ChevronLeft size={18} aria-hidden="true" />{monthName(before)}</a>}
        {after && <a ref={later} className="button secondary" onClick={follow} href={links.month(after)}>{monthName(after)}<ChevronRight size={18} aria-hidden="true" /></a>}
        {data && (
          <button type="button" className="button secondary" onClick={() => window.print()}>
            <Printer size={18} aria-hidden="true" />{copy.print}
          </button>
        )}
      </PageHeader>
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <label className="month-choice">{copy.choose}
            <select value={month ?? data.month} onChange={(event) => navigate(links.month(event.currentTarget.value))}>
              {monthChoices(data).map((item) => <option key={item} value={item}>{monthName(item)}</option>)}
            </select>
          </label>
          <Summary key={data.month} data={data} />
        </>
      )}
    </div>
  )
}
