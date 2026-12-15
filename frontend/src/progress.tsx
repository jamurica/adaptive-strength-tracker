import { useState } from 'react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { TooltipContentProps } from 'recharts'
import {
  dayDomain, dayKey, dayTickFormat, dayTicks, estimateDetail, pointDetail, presentSeries, strengthPoints,
  strengthSummary,
} from './analytics-format'
import type { StrengthPoint, StrengthSeries } from './analytics-format'
import { chartTheme } from './chart-theme'
import { ChartFigure, LegendKey, Marker } from './charts'
import type { MarkerStyle } from './charts'
import { dateKey, formatDate } from './dates'
import { useResource } from './hooks'
import { messages } from './messages'
import { links } from './navigation'
import { exclusionLabel, formatKg, groupKey, groupTitle } from './records-format'
import type { RecordWindow, SessionBest, SessionBestsData, SessionPoint } from './types'
import { Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.progress

/**
 * Measured and estimated values differ in three channels besides color: line style (solid or
 * dashed), marker fill (filled or hollow) and, between the two estimates, marker shape and dash.
 */
const seriesStyles: Record<StrengthSeries, MarkerStyle & { dash?: string }> = {
  best_load: { color: chartTheme.series[0], shape: 'circle', filled: true },
  best_raw_e1rm: { color: chartTheme.series[1], shape: 'circle', filled: false, dash: '6 4' },
  best_rir_adjusted_e1rm: { color: chartTheme.series[2], shape: 'diamond', filled: false, dash: '2 3' },
}

/**
 * Drawing order. With RIR 0 the raw and RIR-adjusted estimates are equal, so the smaller raw circle
 * is drawn inside the larger adjusted diamond and both stay visible. Measured load is drawn last.
 */
const drawOrder: StrengthSeries[] = ['best_rir_adjusted_e1rm', 'best_raw_e1rm', 'best_load']

function StrengthLegend({ series }: { series: StrengthSeries[] }) {
  return (
    <ul className="chart-legend" aria-label={copy.legend}>
      {series.map((key) => (
        <li key={key}>
          <LegendKey style={seriesStyles[key]} dash={seriesStyles[key].dash} />
          {copy.series[key]}
        </li>
      ))}
    </ul>
  )
}

function PointText({ point }: { point: SessionPoint | null }) {
  if (!point) return <span className="muted">{messages.records.none}</span>
  const detail = pointDetail(point)
  const estimate = estimateDetail(point)
  return (
    <span className="estimate-cell">
      <strong>{formatKg(point.value_kg)}</strong>
      {detail && <span className="muted">{detail}</span>}
      {estimate && <span className="muted">{estimate}</span>}
    </span>
  )
}

function StrengthTooltip({ active, payload, series }: Pick<TooltipContentProps, 'active' | 'payload'> & {
  series: StrengthSeries[]
}) {
  const point = payload?.[0]?.payload as StrengthPoint | undefined
  if (!active || !point) return null
  const session = point.session
  return (
    <div className="chart-tooltip">
      <strong>{formatDate(session.performed_on)}</strong>
      <span className="muted">{copy.columns.sets}: {session.counted_sets}</span>
      <ul>
        {series.filter((key) => session[key] !== null).map((key) => (
          <li key={key}>
            <LegendKey style={seriesStyles[key]} dash={seriesStyles[key].dash} />
            <span>
              <span className="muted">{copy.series[key]}</span>
              <PointText point={session[key]} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function StrengthChart({ sessions, series, label }: { sessions: SessionBest[]; series: StrengthSeries[]; label: string }) {
  const points = strengthPoints(sessions)
  const domain = dayDomain(points)
  const tickFormat = dayTickFormat(domain)
  const tick = { fill: chartTheme.tick, fontSize: chartTheme.fontSize }
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={points} margin={{ top: 12, right: 12, bottom: 4, left: 0 }} title={label}>
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="day" type="number" domain={domain} ticks={dayTicks(points)} padding={{ left: 16, right: 16 }}
          tickFormatter={(day: number) => formatDate(dayKey(day), tickFormat)}
          stroke={chartTheme.axis} tick={tick} tickLine={false}
        />
        <YAxis
          width={64} domain={['auto', 'auto']} tickFormatter={(value: number) => formatKg(value)}
          stroke={chartTheme.axis} tick={tick} tickLine={false} axisLine={false}
        />
        <Tooltip
          isAnimationActive={false} cursor={{ stroke: chartTheme.axis, strokeWidth: 1 }}
          content={({ active, payload }) => <StrengthTooltip active={active} payload={payload} series={series} />}
        />
        {drawOrder.filter((key) => series.includes(key)).map((key) => {
          const style = seriesStyles[key]
          return (
            <Line
              key={key} dataKey={key} name={copy.series[key]} type="linear" connectNulls isAnimationActive={false}
              stroke={style.color} strokeWidth={2} strokeDasharray={style.dash}
              strokeLinejoin="round" strokeLinecap="round"
              dot={(props) => <Marker key={`${key}-${props.index}`} cx={props.cx} cy={props.cy} style={style} />}
              activeDot={(props) => <Marker cx={props.cx} cy={props.cy} style={style} radius={6} />}
            />
          )
        })}
      </LineChart>
    </ResponsiveContainer>
  )
}

function SessionTable({ sessions, series, label }: { sessions: SessionBest[]; series: StrengthSeries[]; label: string }) {
  return (
    // Focusable so keyboard users can scroll the table on narrow screens.
    <div className="table-scroll" role="region" tabIndex={0} aria-label={label}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{copy.columns.date}</th>
            <th scope="col">{copy.columns.sets}</th>
            {series.map((key) => <th scope="col" key={key}>{copy.columns[key]}</th>)}
          </tr>
        </thead>
        <tbody>
          {sessions.map((session) => (
            <tr key={session.workout_id}>
              <th scope="row"><time dateTime={session.performed_on}>{formatDate(session.performed_on)}</time></th>
              <td>{session.counted_sets}</td>
              {series.map((key) => <td key={key}><PointText point={session[key]} /></td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function ProgressPage({ exerciseId }: { exerciseId: string }) {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [period, setPeriod] = useState<RecordWindow>('all')
  const id = encodeURIComponent(exerciseId)
  const query = `as_of=${encodeURIComponent(asOf)}&window=${period}`
  const resource = useResource<SessionBestsData>(asOf ? `/exercises/${id}/session-bests?${query}` : null)
  const data = resource.data

  return (
    <>
      <PageHeader title={data ? copy.title(data.exercise_name) : copy.loadingTitle}>
        <a className="button secondary" href={links.records(exerciseId)}>{copy.records}</a>
        <a className="button secondary" href={links.library}>{messages.records.backToLibrary}</a>
      </PageHeader>
      <div className="panel history-controls">
        <label>{messages.records.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
        <label>{messages.records.window}
          <select value={period} onChange={(event) => setPeriod(event.currentTarget.value as RecordWindow)}>
            <Options labels={messages.records.windows} />
          </select>
        </label>
      </div>
      {!asOf && <p className="muted">{messages.records.dateRequired}</p>}
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <p className="muted page-intro">
            {copy.explanation(data.model.version, data.training_model.version)}{' '}
            {messages.records.bodyMassPolicy(data.model.body_mass_max_age_days)}
          </p>
          {data.groups.length === 0 && <div className="panel empty-state"><p>{copy.empty}</p></div>}
          {data.groups.map(({ group, sessions, excluded }) => {
            const title = groupTitle(group)
            const series = presentSeries(sessions)
            return (
              <section className="panel editor-section records-group" key={groupKey(group)} aria-label={title}>
                <h2>{title}</h2>
                {group.load_basis === 'effective' && <p className="hint">{messages.records.effectiveLoad}</p>}
                {group.loading_convention === 'bodyweight' && <p className="hint">{copy.bodyweightNote}</p>}
                {series.length === 0 ? <p className="muted">{copy.noPoints}</p> : (
                  <ChartFigure
                    label={copy.chartLabel(title)}
                    summary={strengthSummary(sessions)}
                    legend={<StrengthLegend series={series} />}
                    table={<SessionTable sessions={sessions} series={series} label={copy.tableLabel(title)} />}
                  >
                    <StrengthChart sessions={sessions} series={series} label={copy.chartLabel(title)} />
                  </ChartFigure>
                )}
                {excluded.length > 0 && (
                  <div className="excluded-notes">
                    <h3>{copy.excludedTitle}</h3>
                    <p className="hint">{copy.excludedNote}</p>
                    <ul>{excluded.map((item) => <li key={item.reason}>{exclusionLabel(item, group)}</li>)}</ul>
                  </div>
                )}
              </section>
            )
          })}
        </>
      )}
    </>
  )
}
