import { useState } from 'react'
import {
  Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import type { TooltipContentProps } from 'recharts'
import { dayDomain, dayKey, dayNumber, dayTickFormat, dayTicks } from './analytics-format'
import { write } from './api'
import { chartTheme } from './chart-theme'
import { ChartFigure, LegendKey, Marker } from './charts'
import type { MarkerStyle } from './charts'
import { dateKey, formatDate } from './dates'
import {
  BestMeasuredLine, GoalForm, MeasurabilityBadge, MeasurabilityDetails, StateBadge,
} from './goals'
import {
  chartSummary, deadlineText, forecastDateText, forecastReasonText, gateResult, goalChartData, goalTarget,
  measuredSetText, paceReasonText, paceText, pastErrorText, percentText, remainingText, signedPercent, signedValue,
  stagnationLabel, stagnationText, valueText,
} from './goals-format'
import type { GoalChartPoint } from './goals-format'
import { useAction, useResource } from './hooks'
import { goalLabels, messages } from './messages'
import { links, navigate } from './navigation'
import { formatKg, groupTitle } from './records-format'
import type { ForecastSnapshot, GoalForecast, GoalSummary } from './types'
import { Dialog, Feedback, PageHeader, ResourceFeedback } from './ui'

const copy = messages.goals
const chart = copy.chart

type SeriesKey = 'points' | 'low' | 'outside' | 'noChange' | 'trend' | 'required'

/**
 * Besides color, every line differs in dash and marker: sessions are hollow circles (estimates),
 * low-confidence ones hollow diamonds, sessions outside the range small grey circles; the no-change
 * line is dotted, the pace line solid and the required pace long-dashed.
 */
const styles: Record<SeriesKey, MarkerStyle & { dash?: string; line: boolean }> = {
  points: { color: chartTheme.series[1], shape: 'circle', filled: false, line: true },
  low: { color: chartTheme.series[1], shape: 'diamond', filled: false, line: false },
  outside: { color: chartTheme.axis, shape: 'circle', filled: false, line: false },
  noChange: { color: chartTheme.series[0], shape: 'diamond', filled: true, dash: '2 4', line: true },
  trend: { color: chartTheme.series[2], shape: 'circle', filled: true, line: true },
  required: { color: chartTheme.tick, shape: 'circle', filled: true, dash: '9 5', line: true },
}
const targetColor = '#e4e9e3'

function presentKeys(points: GoalChartPoint[]): SeriesKey[] {
  const keys: SeriesKey[] = ['points', 'low', 'outside', 'noChange', 'trend', 'required']
  return keys.filter((key) => points.some((point) => point[key] !== undefined))
}

function Legend({ keys, data, hasBand }: { keys: SeriesKey[]; data: GoalForecast; hasBand: boolean }) {
  return (
    <ul className="chart-legend" aria-label={chart.legend}>
      {keys.map((key) => (
        <li key={key}><LegendKey style={styles[key]} dash={styles[key].line ? styles[key].dash : '0 40'} />{chart.series[key]}</li>
      ))}
      {data.target_value !== null && (
        <li><LegendKey style={{ color: targetColor, shape: 'circle', filled: true }} dash="8 4" />{chart.series.target}</li>
      )}
      {hasBand && <li><span className="legend-band" aria-hidden="true" />{chart.series.band}</li>}
    </ul>
  )
}

function GoalTooltip({ active, payload, unit }: Pick<TooltipContentProps, 'active' | 'payload'> & { unit: 'kg' | 'reps' }) {
  const point = payload?.[0]?.payload as GoalChartPoint | undefined
  if (!active || !point) return null
  const keys = (['points', 'low', 'outside', 'noChange', 'trend', 'required'] as SeriesKey[])
    .filter((key) => point[key] !== undefined)
  return (
    <div className="chart-tooltip">
      <strong>{formatDate(dayKey(point.day))}</strong>
      <ul>
        {keys.map((key) => (
          <li key={key}>
            <LegendKey style={styles[key]} dash={styles[key].dash} />
            <span><span className="muted">{chart.series[key]}</span> {valueText(point[key] as number, unit)}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function GoalChart({ data, points, label }: { data: GoalForecast; points: GoalChartPoint[]; label: string }) {
  const keys = presentKeys(points)
  const deadline = data.goal.deadline ? dayNumber(data.goal.deadline) : null
  const spanned = deadline === null ? points : [...points, { day: deadline }]
  const domain = dayDomain(spanned)
  const tickFormat = dayTickFormat(domain)
  const tick = { fill: chartTheme.tick, fontSize: chartTheme.fontSize }
  return (
    <ResponsiveContainer width="100%" height={320}>
      <ComposedChart data={points} margin={{ top: 16, right: 16, bottom: 4, left: 0 }} title={label}>
        <CartesianGrid vertical={false} stroke={chartTheme.grid} />
        <XAxis
          dataKey="day" type="number" domain={domain} ticks={dayTicks(spanned)} padding={{ left: 16, right: 16 }}
          tickFormatter={(day: number) => formatDate(dayKey(day), tickFormat)}
          stroke={chartTheme.axis} tick={tick} tickLine={false}
        />
        <YAxis
          width={70} domain={['auto', 'auto']} stroke={chartTheme.axis} tick={tick} tickLine={false} axisLine={false}
          tickFormatter={(value: number) => valueText(Math.round(value * 10) / 10, data.unit)}
        />
        <Tooltip isAnimationActive={false} cursor={{ stroke: chartTheme.axis, strokeWidth: 1 }}
          content={({ active, payload }) => <GoalTooltip active={active} payload={payload} unit={data.unit} />} />
        <Area dataKey="band" stroke="none" fill={chartTheme.series[0]} fillOpacity={0.16} connectNulls isAnimationActive={false} />
        {data.target_value !== null && (
          <ReferenceLine y={data.target_value} stroke={targetColor} strokeDasharray="8 4" ifOverflow="extendDomain" />
        )}
        {deadline !== null && (
          <ReferenceLine x={deadline} stroke={chartTheme.tick} strokeDasharray="3 3"
            label={{ value: chart.deadline, fill: chartTheme.tick, fontSize: chartTheme.fontSize, position: 'insideTopRight' }} />
        )}
        {keys.map((key) => {
          const style = styles[key]
          return (
            <Line
              key={key} dataKey={key} name={chart.series[key]} type="linear" connectNulls isAnimationActive={false}
              stroke={style.line ? style.color : 'none'} strokeWidth={2} strokeDasharray={style.dash}
              dot={(props) => <Marker key={`${key}-${props.index}`} cx={props.cx} cy={props.cy} style={style}
                radius={key === 'outside' ? 3.5 : 4.5} />}
              activeDot={(props) => <Marker cx={props.cx} cy={props.cy} style={style} radius={6} />}
            />
          )
        })}
      </ComposedChart>
    </ResponsiveContainer>
  )
}

function SessionTable({ data, label }: { data: GoalForecast; label: string }) {
  return (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={label}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{chart.columns.date}</th>
            <th scope="col">{chart.columns.value}</th>
            <th scope="col">{chart.columns.reps}</th>
            <th scope="col">{chart.columns.note}</th>
          </tr>
        </thead>
        <tbody>
          {data.series.map((point) => (
            <tr key={point.performed_on}>
              <th scope="row"><time dateTime={point.performed_on}>{formatDate(point.performed_on)}</time></th>
              <td>{valueText(point.value, data.unit)}</td>
              <td>{point.repetitions ?? '–'}</td>
              <td>{[!point.in_range && chart.outsideNote, point.low_confidence && chart.lowNote].filter(Boolean).join(', ') || '–'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ForecastTable({ data }: { data: GoalForecast }) {
  const t = copy.forecastTable
  return (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={t.label}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{t.date}</th>
            <th scope="col">{t.noChange}</th>
            <th scope="col">{t.trend}</th>
            <th scope="col">{t.error}</th>
            <th scope="col">{t.why}</th>
          </tr>
        </thead>
        <tbody>
          {data.forecasts.map((item) => (
            <tr key={item.on}>
              <th scope="row">{forecastDateText(item)}</th>
              <td>{item.no_change === null ? t.none : valueText(item.no_change, data.unit)}</td>
              <td>{item.trend === null ? t.none : valueText(item.trend, data.unit)}</td>
              <td className="wrap">
                {item.trend_error ? (
                  <>
                    <span className="cell-line">{t.noChange}: {pastErrorText(item.no_change_error)}</span>
                    <span className="cell-line">{t.trend}: {pastErrorText(item.trend_error)}</span>
                  </>
                ) : pastErrorText(item.no_change_error)}
              </td>
              <td className="wrap">{item.reasons.map(forecastReasonText).join(' ') || t.none}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function GateTable({ data }: { data: GoalForecast }) {
  const t = copy.gateTable
  return (
    <div className="table-scroll" role="region" tabIndex={0} aria-label={t.label}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">{t.horizon}</th>
            <th scope="col">{t.forecasts}</th>
            <th scope="col">{t.groups}</th>
            <th scope="col">{t.dates}</th>
            <th scope="col">{t.skill}</th>
            <th scope="col">{t.result}</th>
            <th scope="col">{t.perGroup}</th>
          </tr>
        </thead>
        <tbody>
          {data.gates.map((gate) => (
            <tr key={gate.horizon}>
              <th scope="row">{t.days(gate.horizon)}</th>
              <td>{gate.forecasts}</td>
              <td>{gate.groups_with_minimum} / {gate.groups}</td>
              <td>{gate.target_dates}</td>
              <td>{gate.skill === null ? '–' : signedPercent(gate.skill * 100)}
                {' · '}{gate.skill_median === null ? '–' : signedPercent(gate.skill_median * 100)}</td>
              <td>{gateResult(gate)}</td>
              <td className="wrap">{gate.per_group.map((item) => `${item.group.exercise_name} ${item.forecasts}`).join(', ') || '–'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Facts({ data }: { data: GoalForecast }) {
  const convention = data.goal.group.loading_convention
  const estimated = data.unit === 'kg'
  const remaining = remainingText(data)
  // A logged set reached the goal, so the pace and sessions still needed no longer apply.
  const reached = data.state === 'reached'
  return (
    <dl className="goal-facts">
      <div>
        <dt>{copy.best}</dt>
        <dd><BestMeasuredLine data={data} convention={convention} /></dd>
      </div>
      <div>
        <dt>{copy.level}</dt>
        <dd>{data.level === null ? copy.noLevel : copy.levelValue(valueText(data.level, data.unit), estimated, data.level_points)}</dd>
        {data.target_value !== null && <dd className="muted">{copy.targetValue(valueText(data.target_value, data.unit), estimated)}</dd>}
        {data.body_mass_kg !== null && <dd className="muted">{copy.detail.bodyMass(formatKg(data.body_mass_kg))}</dd>}
        {data.target_load_kg !== null && convention !== 'total' && convention !== 'per_hand' && convention !== 'per_side' && (
          <dd className="muted">{copy.detail.effectiveTarget(formatKg(data.target_load_kg))}</dd>
        )}
      </div>
      {remaining && <div><dt>{copy.remaining}</dt><dd>{remaining}</dd></div>}
      {!reached && (
        <div>
          <dt>{copy.requiredPace}</dt>
          <dd>{data.required_pace ? paceText(data.required_pace, data.unit) : copy.noDeadlinePace}</dd>
        </div>
      )}
      <div>
        <dt>{copy.observedPace}</dt>
        <dd>{data.observed_pace ? paceText(data.observed_pace, data.unit) : copy.noPace}</dd>
        {data.pace_reasons.map((item) => <dd key={item.code} className="muted">{paceReasonText(item)}</dd>)}
        {data.fastest_pace?.pct_per_week != null && (
          <dd className="muted">
            {copy.fastestPace}: {paceText(data.fastest_pace, data.unit)}, {copy.fastestWindows(
              data.fastest_pace.windows, formatDate(data.fastest_pace.first_origin), formatDate(data.fastest_pace.last_origin),
            )}.
            {!data.fastest_pace.comparable && <> {copy.fastestNotComparable(
              data.fastest_pace.windows, data.gate_rules.fastest_windows, data.gate_rules.fastest_span_days,
            )}</>}
          </dd>
        )}
      </div>
      {!reached && <div>
        <dt>{copy.schedule}</dt>
        {data.schedule ? (
          <>
            <dd>{copy.scheduleLine(
              data.schedule.days_left, String(data.schedule.rhythm_days), data.schedule.sessions_left, data.schedule.rhythm_default,
            )}</dd>
            {data.schedule.change_per_session !== null && data.schedule.change_per_session > 0 && (
              <dd className="muted">{copy.perSession(valueText(data.schedule.change_per_session, data.unit))}</dd>
            )}
            {data.schedule.planned_sessions_left !== null && (
              <dd className="muted">{copy.plannedLine(
                data.schedule.planned_sessions_left,
                data.schedule.change_per_planned_session !== null && data.schedule.change_per_planned_session > 0
                  ? valueText(data.schedule.change_per_planned_session, data.unit) : null,
              )}</dd>
            )}
          </>
        ) : <dd>{copy.noSchedule}</dd>}
      </div>}
      <div>
        <dt>{copy.stagnation}</dt>
        <dd>{[stagnationLabel(data.stagnation), stagnationText(data.stagnation)].filter(Boolean).join(': ')}</dd>
      </div>
    </dl>
  )
}

function Snapshots({ goalId, asOf, notify }: { goalId: string; asOf: string; notify: (text: string) => void }) {
  const path = `/goals/${encodeURIComponent(goalId)}/forecast-snapshots`
  const list = useResource<ForecastSnapshot[]>(path)
  const save = useAction()
  const d = copy.detail
  return (
    <section className="panel editor-section" aria-label={d.snapshots}>
      <h2>{d.snapshots}</h2>
      <p className="muted">{d.snapshotsIntro}</p>
      <button type="button" className="button secondary" disabled={save.pending || !asOf}
        onClick={() => void save.run(() => write<ForecastSnapshot>(path, 'POST', { as_of: asOf }), () => {
          notify(d.snapshotSaved)
          list.refresh()
        })}>{d.saveSnapshot}</button>
      <Feedback text={save.error} error />
      <ResourceFeedback {...list} />
      {list.data && list.data.length === 0 && <p className="muted">{d.noSnapshots}</p>}
      {list.data && list.data.length > 0 && (
        <ul className="snapshot-list">
          {list.data.map((item) => {
            const content = item.snapshot
            const atDeadline = content.forecasts.find((entry) => entry.is_deadline)?.no_change ?? null
            return (
              <li key={item.id}>{d.snapshotLine(
                formatDate(item.generated_on), item.version,
                content.level === null ? '–' : valueText(content.level, content.unit),
                atDeadline === null ? null : valueText(atDeadline, content.unit),
              )}</li>
            )
          })}
        </ul>
      )}
    </section>
  )
}

export function GoalPage({ goalId, notify }: { goalId: string; notify: (text: string) => void }) {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [editing, setEditing] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const id = encodeURIComponent(goalId)
  const resource = useResource<GoalForecast>(asOf ? `/goals/${id}/forecast?as_of=${encodeURIComponent(asOf)}` : null)
  const action = useAction()
  const data = resource.data
  const goal = data?.goal
  const name = goal?.group.exercise_name ?? ''
  const d = copy.detail

  function setStatus(status: 'active' | 'abandoned') {
    if (!goal) return
    const body = {
      exercise_id: goal.group.exercise_id,
      equipment_id: goal.group.equipment_id,
      loading_convention: goal.group.loading_convention,
      execution: goal.group.execution,
      goal_type: goal.goal_type,
      target_load_kg: goal.target_load_kg,
      target_repetitions: goal.target_repetitions,
      deadline: goal.deadline,
      priority: goal.priority,
      planned_sessions_per_week: goal.planned_sessions_per_week,
      notes: goal.notes,
      status,
      revision: goal.revision,
    }
    void action.run(() => write<GoalSummary>(`/goals/${id}`, 'PUT', body), () => {
      notify(status === 'abandoned' ? copy.abandoned : copy.resumed)
      resource.refresh()
    })
  }

  const points = data ? goalChartData(data) : []
  const hasBand = points.some((point) => point.band !== undefined)
  return (
    <div className="goal-page-wrapper">
      <PageHeader title={goal ? d.title(name) : d.loading}>
        {goal && !editing && <button type="button" className="button secondary" onClick={() => setEditing(true)}>{copy.edit}</button>}
        {goal && (
          <button type="button" className="button secondary" disabled={action.pending}
            onClick={() => setStatus(goal.status === 'active' ? 'abandoned' : 'active')}>
            {goal.status === 'active' ? copy.abandon : copy.resume}
          </button>
        )}
        {goal && <button type="button" className="button danger" onClick={() => setDeleting(true)}>{copy.delete}</button>}
        <a className="button secondary" href={links.goals}>{copy.back}</a>
      </PageHeader>
      <div className="panel history-controls">
        <label>{copy.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
      </div>
      <Feedback text={action.error} error />
      {!asOf && <p className="muted">{copy.dateRequired}</p>}
      <ResourceFeedback {...resource} />
      {deleting && goal && (
        <Dialog title={copy.delete} onClose={() => setDeleting(false)} busy={action.pending}>
          <p>{copy.deleteConfirm(name)}</p>
          <div className="actions">
            <button type="button" className="button danger" disabled={action.pending} onClick={() => {
              void action.run(() => write<void>(`/goals/${id}`, 'DELETE'), () => {
                notify(copy.deleted)
                navigate(links.goals)
              })
            }}>{copy.delete}</button>
            <button type="button" className="button secondary" onClick={() => setDeleting(false)}>{copy.form.cancel}</button>
          </div>
        </Dialog>
      )}
      {editing && goal && (
        <GoalForm goal={goal} asOf={asOf} onCancel={() => setEditing(false)} onSaved={() => {
          setEditing(false)
          notify(copy.saved)
          resource.refresh()
        }} />
      )}
      {data && goal && (
        <>
          <section className="panel editor-section goal-page" aria-label={d.summary}>
            <h2>{d.summary}</h2>
            <p className="muted">{groupTitle(goal.group)} · {copy.priority(goalLabels.priority[goal.priority])}</p>
            <p><strong>{goalTarget(goal)}</strong> · {deadlineText(goal.deadline)}</p>
            <p><StateBadge value={data.state} /> <MeasurabilityBadge value={data.measurability} /></p>
            {data.reached_on && (
              <p>{copy.reachedOn(formatDate(data.reached_on), data.reached_late)}
                {data.reached_by && <span className="muted"> ({measuredSetText(data.reached_by, goal.group.loading_convention)})</span>}
              </p>
            )}
            <MeasurabilityDetails data={data} />
            <Facts data={data} />
            {goal.notes && <p className="muted">{goal.notes}</p>}
          </section>
          <section className="panel editor-section goal-page" aria-label={chart.label(name)}>
            {data.series.length === 0 ? <p className="muted">{chart.noPoints}</p> : (
              <ChartFigure
                label={chart.label(name)}
                summary={chartSummary(data)}
                legend={<Legend keys={presentKeys(points)} data={data} hasBand={hasBand} />}
                table={<SessionTable data={data} label={chart.tableLabel(name)} />}
              >
                <GoalChart data={data} points={points} label={chart.label(name)} />
              </ChartFigure>
            )}
          </section>
          <section className="panel editor-section goal-page" aria-label={d.forecasts}>
            <h2>{d.forecasts}</h2>
            <p className="muted">{d.forecastsIntro}</p>
            <ForecastTable data={data} />
            <details className="editor-details">
              <summary>{d.gates}</summary>
              <p className="muted">{d.gatesIntro(
                data.gate_rules.forecasts, data.gate_rules.groups, data.gate_rules.group_forecasts,
                data.gate_rules.target_dates, percentText(data.gate_rules.skill * 100), data.gate_rules.target_window_days,
              )}</p>
              <p className="muted">{d.gateClass[data.gate_class]}</p>
              <GateTable data={data} />
            </details>
          </section>
          <section className="panel editor-section goal-page" aria-label={d.effectiveness}>
            <h2>{d.effectiveness}</h2>
            {data.effectiveness.shown && data.effectiveness.start ? (
              <>
                <p>{d.effectivenessLine(
                  data.effectiveness.evaluated, data.effectiveness.followed, data.effectiveness.met_when_followed,
                  data.effectiveness.level_change === null ? null
                    : `${signedValue(data.effectiveness.level_change, data.unit)}${data.effectiveness.level_change_pct === null ? '' : ` (${signedPercent(data.effectiveness.level_change_pct)})`}`,
                  formatDate(data.effectiveness.start),
                )}</p>
                <p className="hint">{d.effectivenessNote}</p>
              </>
            ) : <p className="muted">{d.effectivenessFew(data.effectiveness.evaluated, data.effectiveness.required)}</p>}
          </section>
          <Snapshots goalId={goal.id} asOf={asOf} notify={notify} />
          <p className="muted page-intro">{d.rules(data.version, data.strength_version)}</p>
        </>
      )}
    </div>
  )
}
