import { useState } from 'react'
import { AnalyticsTabs } from './analytics-nav'
import { differenceText as difference, formatNumber, presetPeriods, withSessions } from './analytics-format'
import { dateKey, formatDate } from './dates'
import { useResource } from './hooks'
import { messages } from './messages'
import { links } from './navigation'
import { formatKg, groupTitle } from './records-format'
import type { AnalysisPeriod, GroupComparison, PeriodComparisonData, SessionPoint } from './types'
import { Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.compare
const none = messages.analytics.none
// Difference texts shown muted: a value is missing rather than computed.
const missing = new Set<string>([messages.analytics.insufficient, messages.analytics.noData, none])

type Preset = keyof typeof copy.presets
type Periods = ReturnType<typeof presetPeriods>

interface Row {
  label: string
  a: string
  b: string
  difference: string
}

function ComparisonTable({ label, rows }: { label: string; rows: Row[] }) {
  return (
    // Focusable so keyboard users can scroll the table on narrow screens.
    <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel(label)}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{copy.columns.metric}</th>
            <th scope="col">{copy.columns.a}</th>
            <th scope="col">{copy.columns.b}</th>
            <th scope="col">{copy.columns.difference}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.label}>
              <th scope="row">{row.label}</th>
              <td>{row.a}</td>
              <td>{row.b}</td>
              <td className={missing.has(row.difference) ? 'muted' : undefined}>{row.difference}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function best(point: SessionPoint | null, sessions: number) {
  return withSessions(point ? formatKg(point.value_kg) : none, sessions)
}

function groupRows({ group, a, b, difference: change }: GroupComparison): Row[] {
  const rows: Row[] = [
    {
      label: copy.rows.sets_per_week,
      a: withSessions(formatNumber(a.sets_per_week), a.sessions),
      b: withSessions(formatNumber(b.sets_per_week), b.sessions),
      difference: difference(change.sets_per_week, 'count'),
    },
    {
      label: copy.rows.volume_load_per_week,
      a: a.volume_load_per_week_kg === null
        ? messages.analytics.noDataWithout(a.sets_without_load)
        : withSessions(formatKg(a.volume_load_per_week_kg), a.sessions),
      b: b.volume_load_per_week_kg === null
        ? messages.analytics.noDataWithout(b.sets_without_load)
        : withSessions(formatKg(b.volume_load_per_week_kg), b.sessions),
      difference: difference(change.volume_load_per_week_kg, 'kg'),
    },
  ]
  // Best load is omitted for the bodyweight convention, where it would follow body mass.
  if (group.loading_convention !== 'bodyweight') {
    rows.push({
      label: copy.rows.best_load,
      a: best(a.best_load, a.load_sessions),
      b: best(b.best_load, b.load_sessions),
      difference: difference(change.best_load_kg, 'kg'),
    })
  }
  rows.push(
    {
      label: copy.rows.best_raw_e1rm,
      a: best(a.best_raw_e1rm, a.raw_sessions),
      b: best(b.best_raw_e1rm, b.raw_sessions),
      difference: difference(change.best_raw_e1rm_kg, 'kg'),
    },
    {
      label: copy.rows.best_rir_adjusted_e1rm,
      a: best(a.best_rir_adjusted_e1rm, a.adjusted_sessions),
      b: best(b.best_rir_adjusted_e1rm, b.adjusted_sessions),
      difference: difference(change.best_rir_adjusted_e1rm_kg, 'kg'),
    },
  )
  return rows
}

function periodText(name: string, period: AnalysisPeriod) {
  return copy.period(name, formatDate(period.start), formatDate(period.end), period.days)
}

function Results({ data }: { data: PeriodComparisonData }) {
  const { totals } = data
  const totalRows: Row[] = [
    {
      label: copy.rows.sessions_per_week,
      a: withSessions(formatNumber(totals.a.sessions_per_week), totals.a.sessions),
      b: withSessions(formatNumber(totals.b.sessions_per_week), totals.b.sessions),
      difference: difference(totals.difference.sessions_per_week, 'count'),
    },
    {
      label: copy.rows.sets_per_week,
      a: withSessions(formatNumber(totals.a.sets_per_week), totals.a.sessions),
      b: withSessions(formatNumber(totals.b.sets_per_week), totals.b.sessions),
      difference: difference(totals.difference.sets_per_week, 'count'),
    },
    { label: copy.rows.sets, a: String(totals.a.sets), b: String(totals.b.sets), difference: none },
    {
      label: copy.rows.unassigned_sets, a: String(totals.a.unassigned_sets), b: String(totals.b.unassigned_sets), difference: none,
    },
  ]
  const muscles = data.muscles.filter((item) => item.a.sessions + item.b.sessions > 0)
  return (
    <>
      <p className="muted page-intro">
        {copy.explanation(data.model.min_sessions_for_bests)} {messages.analytics.countedSets}{' '}
        {messages.analytics.rules(data.model.version, data.strength_model.version)}
      </p>
      <ul className="period-list">
        <li>{periodText(copy.a, data.a)}</li>
        <li>{periodText(copy.b, data.b)}</li>
      </ul>
      <section className="panel editor-section records-group" aria-label={copy.totalsTitle}>
        <h2>{copy.totalsTitle}</h2>
        <ComparisonTable label={copy.totalsTitle} rows={totalRows} />
      </section>
      <section className="panel editor-section records-group" aria-label={copy.groupsTitle}>
        <h2>{copy.groupsTitle}</h2>
        <p className="hint">{copy.bestNote(data.model.min_sessions_for_bests)}</p>
        {data.groups.length === 0 && <p className="muted">{copy.noGroups}</p>}
        {data.groups.map((item) => {
          const title = copy.groupTitle(item.group.exercise_name, groupTitle(item.group))
          return (
            <div className="comparison-group" key={[item.group.exercise_id, groupTitle(item.group)].join('|')}>
              <h3><a className="text-link" href={links.progress(item.group.exercise_id)}>{title}</a></h3>
              <ComparisonTable label={title} rows={groupRows(item)} />
            </div>
          )
        })}
      </section>
      <section className="panel editor-section records-group" aria-label={copy.musclesTitle}>
        <h2>{copy.musclesTitle}</h2>
        {muscles.length === 0 ? <p className="muted">{copy.noMuscles}</p> : (
          <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel(copy.musclesTitle)}>
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col" rowSpan={2}>{messages.volume.muscle}</th>
                  <th scope="colgroup" colSpan={3}>{copy.rows.direct_sets_per_week}</th>
                  <th scope="colgroup" colSpan={3}>{copy.rows.weighted_sets_per_week}</th>
                </tr>
                <tr>
                  {['direct', 'weighted'].flatMap((kind) => [
                    <th scope="col" key={`${kind}-a`}>{copy.columns.a}</th>,
                    <th scope="col" key={`${kind}-b`}>{copy.columns.b}</th>,
                    <th scope="col" key={`${kind}-d`}>{copy.columns.difference}</th>,
                  ])}
                </tr>
              </thead>
              <tbody>
                {muscles.map((item) => (
                  <tr key={item.muscle}>
                    <th scope="row">{item.name}</th>
                    <td>{withSessions(formatNumber(item.a.direct_sets_per_week), item.a.sessions)}</td>
                    <td>{withSessions(formatNumber(item.b.direct_sets_per_week), item.b.sessions)}</td>
                    <td>{difference(item.difference.direct_sets_per_week, 'count')}</td>
                    <td>{withSessions(formatNumber(item.a.weighted_sets_per_week), item.a.sessions)}</td>
                    <td>{withSessions(formatNumber(item.b.weighted_sets_per_week), item.b.sessions)}</td>
                    <td>{difference(item.difference.weighted_sets_per_week, 'count')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

export function PeriodComparisonPage() {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [preset, setPreset] = useState<Preset>('4')
  const [custom, setCustom] = useState<Periods>(() => presetPeriods(dateKey(new Date()), 4))
  const periods = preset === 'custom' ? custom : asOf ? presetPeriods(asOf, Number(preset)) : null
  const complete = periods && Object.values(periods).every(Boolean)
  const resource = useResource<PeriodComparisonData>(
    complete ? `/analytics/period-comparison?${new URLSearchParams(periods).toString()}` : null,
  )
  const dateField = (key: keyof Periods, label: string) => (
    <label key={key}>{label}
      <input
        type="date" required value={custom[key]}
        onChange={(event) => {
          const value = event.currentTarget.value
          setCustom((previous) => ({ ...previous, [key]: value }))
        }}
      />
    </label>
  )

  return (
    <>
      <PageHeader title={copy.title} />
      <AnalyticsTabs current={links.analyticsCompare} />
      <div className="panel history-controls">
        <label>{copy.preset}
          <select
            value={preset}
            onChange={(event) => {
              const value = event.currentTarget.value as Preset
              // Custom dates start from the periods shown so far.
              if (value === 'custom' && periods) setCustom(periods)
              setPreset(value)
            }}
          >
            <Options labels={copy.presets} />
          </select>
        </label>
        {preset === 'custom' ? (
          <>
            {dateField('a_start', copy.aStart)}
            {dateField('a_end', copy.aEnd)}
            {dateField('b_start', copy.bStart)}
            {dateField('b_end', copy.bEnd)}
          </>
        ) : (
          <label>{messages.analytics.asOf}
            <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
          </label>
        )}
      </div>
      {!complete && <p className="muted">{messages.analytics.dateRequired}</p>}
      <ResourceFeedback {...resource} />
      {resource.data && <Results data={resource.data} />}
    </>
  )
}
