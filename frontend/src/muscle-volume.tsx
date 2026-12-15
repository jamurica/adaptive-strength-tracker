import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Rectangle, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { BarShapeProps, TooltipContentProps } from 'recharts'
import { AnalyticsTabs } from './analytics-nav'
import {
  formatNumber, loadGroupsFor, trainedMuscles, volumeLoadText, volumeSummary, weekLabel, weekRange,
} from './analytics-format'
import type { VolumeMetric } from './analytics-format'
import { chartTheme } from './chart-theme'
import { ChartFigure } from './charts'
import { dateKey } from './dates'
import { useResource } from './hooks'
import { labels, messages } from './messages'
import { links } from './navigation'
import { groupTitle } from './records-format'
import type { MuscleCounts, MuscleVolumeData, MuscleVolumeRow, TrainingWeek } from './types'
import { Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.volume
const metrics: VolumeMetric[] = ['direct_sets', 'weighted_sets']

interface WeekBar {
  label: string
  value: number
  week: TrainingWeek
  counts: MuscleCounts
}

function WeekHeader({ week }: { week: TrainingWeek }) {
  return (
    <th scope="col" title={weekRange(week)}>
      <span className="sr-only">{weekRange(week)}</span>
      <span aria-hidden="true">{weekLabel(week)}</span>
      {!week.complete && <span className="week-open">{copy.inProgress}</span>}
    </th>
  )
}

function VolumeTooltip({ active, payload }: Pick<TooltipContentProps, 'active' | 'payload'>) {
  const bar = payload?.[0]?.payload as WeekBar | undefined
  if (!active || !bar) return null
  return (
    <div className="chart-tooltip">
      <strong>{weekRange(bar.week)}</strong>
      {!bar.week.complete && <span className="muted">{copy.inProgress}</span>}
      <span>{copy.columns.direct_sets}: {formatNumber(bar.counts.direct_sets)}</span>
      <span>{copy.columns.weighted_sets}: {formatNumber(bar.counts.weighted_sets)}</span>
      <span>{copy.columns.sessions}: {bar.counts.sessions}</span>
    </div>
  )
}

function VolumeChart({ row, weeks, metric }: { row: MuscleVolumeRow; weeks: TrainingWeek[]; metric: VolumeMetric }) {
  const bars: WeekBar[] = row.weeks.map((counts, index) => ({
    label: weekLabel(weeks[index]), value: counts[metric], week: weeks[index], counts,
  }))
  const tick = { fill: chartTheme.tick, fontSize: chartTheme.fontSize }
  const color = chartTheme.series[0]
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={bars} margin={{ top: 12, right: 12, bottom: 4, left: 0 }} title={copy.chartLabel(copy.metrics[metric], row.name)}>
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis dataKey="label" stroke={chartTheme.axis} tick={tick} tickLine={false} />
        <YAxis
          width={44} allowDecimals={metric === 'weighted_sets'} tickFormatter={(value: number) => formatNumber(value)}
          stroke={chartTheme.axis} tick={tick} tickLine={false} axisLine={false}
        />
        <Tooltip isAnimationActive={false} cursor={{ fill: '#ffffff0d' }} content={({ active, payload }) => <VolumeTooltip active={active} payload={payload} />} />
        <Bar
          dataKey="value" name={copy.metrics[metric]} maxBarSize={24} isAnimationActive={false}
          // The week in progress is drawn as an outline; the table and summary say so in words.
          shape={(props: BarShapeProps) => {
            const complete = bars[props.index]?.week.complete ?? true
            return (
              <Rectangle
                x={props.x} y={props.y} width={props.width} height={props.height} radius={[4, 4, 0, 0]}
                fill={complete ? color : chartTheme.surface} stroke={color}
                strokeWidth={complete ? 0 : 2} strokeDasharray={complete ? undefined : '4 3'}
              />
            )
          }}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}

function WeekTable({ row, weeks }: { row: MuscleVolumeRow; weeks: TrainingWeek[] }) {
  return (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.weekTableLabel(row.name)}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{copy.columns.week}</th>
            <th scope="col">{copy.columns.direct_sets}</th>
            <th scope="col">{copy.columns.weighted_sets}</th>
            <th scope="col">{copy.columns.sessions}</th>
          </tr>
        </thead>
        <tbody>
          {row.weeks.map((counts, index) => (
            <tr key={weeks[index].week_start}>
              <th scope="row">
                {weekRange(weeks[index])}
                {!weeks[index].complete && <span className="week-open">{copy.inProgress}</span>}
              </th>
              <td>{formatNumber(counts.direct_sets)}</td>
              <td>{formatNumber(counts.weighted_sets)}</td>
              <td>{counts.sessions}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function MuscleDetail({ data, row, metric }: { data: MuscleVolumeData; row: MuscleVolumeRow; metric: VolumeMetric }) {
  const groups = loadGroupsFor(data.load_groups, row.muscle)
  return (
    <section className="panel editor-section records-group" aria-label={copy.chartTitle(row.name)}>
      <h2>{copy.chartTitle(row.name)}</h2>
      <ChartFigure
        label={copy.chartLabel(copy.metrics[metric], row.name)}
        summary={volumeSummary(row, data.weeks, metric)}
        table={<WeekTable row={row} weeks={data.weeks} />}
      >
        <VolumeChart row={row} weeks={data.weeks} metric={metric} />
      </ChartFigure>
      <h3>{copy.loadTitle(row.name)}</h3>
      <p className="hint">{copy.loadHint}</p>
      {groups.length === 0 ? <p className="muted">{copy.noLoadGroups}</p> : (
        <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.loadTableLabel(row.name)}>
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{copy.group}</th>
                {data.weeks.map((week) => <WeekHeader key={week.week_start} week={week} />)}
                <th scope="col">{copy.total}</th>
              </tr>
            </thead>
            <tbody>
              {groups.map(({ group, muscles, weeks, total }) => {
                const share = muscles.find((item) => item.muscle === row.muscle)
                return (
                  <tr key={[group.exercise_id, group.equipment_id, group.loading_convention, group.execution].join('|')}>
                    <th scope="row">
                      <span className="estimate-cell">
                        <a className="text-link" href={links.progress(group.exercise_id)}>{group.exercise_name}</a>
                        <span className="muted">{groupTitle(group)}</span>
                        {share && <span className="muted">{copy.role(labels.muscleRole[share.role], formatNumber(share.weight))}</span>}
                      </span>
                    </th>
                    {weeks.map((item, index) => <td key={data.weeks[index].week_start}>{volumeLoadText(item)}</td>)}
                    <td>{volumeLoadText(total)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function MuscleVolumePage() {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [weeks, setWeeks] = useState('8')
  const [metric, setMetric] = useState<VolumeMetric>('direct_sets')
  const [selected, setSelected] = useState<string | null>(null)
  const resource = useResource<MuscleVolumeData>(
    asOf ? `/analytics/muscle-volume?as_of=${encodeURIComponent(asOf)}&weeks=${weeks}` : null,
  )
  const data = resource.data
  const rows = data ? trainedMuscles(data.muscles) : []
  const current = rows.find((row) => row.muscle === selected) ?? rows[0] ?? null
  const untrained = data ? data.muscles.filter((row) => !rows.includes(row)) : []
  const unassignedTotal = data?.unassigned.weeks.reduce((sum, value) => sum + value, 0) ?? 0

  return (
    <>
      <PageHeader title={copy.title} />
      <AnalyticsTabs current={links.analyticsVolume} />
      <div className="panel history-controls">
        <label>{messages.analytics.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
        <label>{copy.weeks}
          <select value={weeks} onChange={(event) => setWeeks(event.currentTarget.value)}>
            <Options labels={copy.weekOptions} />
          </select>
        </label>
        <div className="segmented" role="group" aria-label={copy.metric}>
          {metrics.map((item) => (
            <button key={item} type="button" aria-pressed={metric === item} onClick={() => setMetric(item)}>
              {copy.metrics[item]}
            </button>
          ))}
        </div>
      </div>
      {!asOf && <p className="muted">{messages.analytics.dateRequired}</p>}
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <p className="muted page-intro">
            {copy.explanation} {messages.analytics.countedSets} {messages.analytics.trainingRules(data.model.version)}
          </p>
          {rows.length === 0 && unassignedTotal === 0 ? <div className="panel empty-state"><p>{copy.empty}</p></div> : (
            <section className="panel editor-section records-group" aria-label={copy.weeklyTitle}>
              <h2>{copy.weeklyTitle}</h2>
              <p className="hint">{copy.selectHint}</p>
              <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel(copy.metrics[metric])}>
                <table className="data-table volume-table">
                  <thead>
                    <tr>
                      <th scope="col">{copy.muscle}</th>
                      {data.weeks.map((week) => <WeekHeader key={week.week_start} week={week} />)}
                      <th scope="col">{copy.total}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={row.muscle} className={row === current ? 'selected-row' : undefined}>
                        <th scope="row">
                          <button
                            type="button" className="text-link" aria-pressed={row === current}
                            onClick={() => setSelected(row.muscle)}
                          >{row.name}</button>
                        </th>
                        {row.weeks.map((counts, index) => (
                          <td key={data.weeks[index].week_start} className={counts[metric] === 0 ? 'muted' : undefined}>
                            {formatNumber(counts[metric])}
                          </td>
                        ))}
                        <td><strong>{formatNumber(row.total[metric])}</strong></td>
                      </tr>
                    ))}
                    {unassignedTotal > 0 && (
                      <tr className="unassigned-row">
                        <th scope="row">{copy.unassigned}</th>
                        {data.unassigned.weeks.map((value, index) => (
                          <td key={data.weeks[index].week_start}>{value}</td>
                        ))}
                        <td><strong>{unassignedTotal}</strong></td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              {unassignedTotal > 0 && (
                <p className="hint">{copy.unassignedHint(data.unassigned.exercises.map((item) => item.exercise_name).join(', '))}</p>
              )}
              {untrained.length > 0 && rows.length > 0 && (
                <p className="hint">{copy.untrained(untrained.map((row) => row.name).join(', '))}</p>
              )}
              {data.excluded.length > 0 && (
                <div className="excluded-notes">
                  <h3>{copy.excludedTitle}</h3>
                  <ul>
                    {data.excluded.map((item) => (
                      <li key={item.reason}>
                        {copy.exclusionCount(
                          item.reason in copy.exclusion
                            ? copy.exclusion[item.reason as keyof typeof copy.exclusion]
                            : messages.records.exclusion[item.reason],
                          item.sets,
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}
          {current && <MuscleDetail data={data} row={current} metric={metric} />}
        </>
      )}
    </>
  )
}
