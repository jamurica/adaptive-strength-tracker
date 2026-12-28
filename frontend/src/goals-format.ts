import { dayNumber } from './analytics-format'
import { formatDate } from './dates'
import { goalLabels, locale, messages } from './messages'
import { loadText } from './progression-format'
import { formatKg } from './records-format'
import type {
  ForecastAt, Gate, GoalForecast, GoalInput, GoalState, GoalType, LoadingConvention, MeasuredSet, NamedComparisonGroup,
  Pace, PastError, ProgressionReason, Stagnation,
} from './types'

const copy = messages.goals
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const oneDecimal = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
const twoDecimals = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })

/** A percentage given in percent units, e.g. 1.25 → "1.3%". */
export function percentText(value: number): string {
  return `${oneDecimal.format(value)}%`
}

/** A weekly pace in percent, with two decimals so that a slow pace is not shown as 0%. */
export function pacePercentText(value: number): string {
  return `${twoDecimals.format(value)}%`
}

/** A signed percentage, e.g. "+1.3%" or "−0.4%". */
export function signedPercent(value: number, format: (value: number) => string = percentText): string {
  const text = format(Math.abs(value))
  if (value > 0) return `+${text}`
  if (value < 0) return `−${text}`
  return text
}

/** A value in the series' unit: kilograms of estimated 1RM, or repetitions. */
export function valueText(value: number, unit: 'kg' | 'reps'): string {
  if (unit === 'kg') return formatKg(value)
  return `${numberFormat.format(value)} ${value === 1 ? 'rep' : 'reps'}`
}

export function signedValue(value: number, unit: 'kg' | 'reps'): string {
  const text = valueText(Math.abs(value), unit)
  if (value > 0) return `+${text}`
  if (value < 0) return `−${text}`
  return text
}

interface TargetFields {
  goal_type: GoalType
  target_load_kg: number | null
  target_repetitions: number
  group: Pick<NamedComparisonGroup, 'loading_convention'>
}

/** "100 kg × 5 reps" or "12 reps at 30 kg per hand", in the group's recorded convention. */
export function goalTarget(goal: TargetFields): string {
  const load = loadText(goal.target_load_kg, goal.group.loading_convention)
  return copy.target[goal.goal_type](load, goal.target_repetitions)
}

/**
 * The remaining difference with its share of the level, or a note when the level is at the target.
 * None once a logged set has reached the goal: the estimated level no longer decides anything.
 */
export function remainingText(
  data: { state: GoalState; required_change: number | null; required_change_pct: number | null; unit: 'kg' | 'reps' },
): string | null {
  if (data.state === 'reached' || data.required_change === null) return null
  if (data.required_change <= 0) return copy.alreadyAbove
  const pct = data.required_change_pct === null ? null : percentText(data.required_change_pct)
  return copy.remainingValue(signedValue(data.required_change, data.unit), pct)
}

export function deadlineText(deadline: string | null): string {
  return deadline ? copy.deadline(formatDate(deadline)) : copy.noDeadline
}

export function measuredSetText(set: MeasuredSet, convention: LoadingConvention): string {
  return copy.setLine(loadText(set.weight_kg, convention), set.repetitions, formatDate(set.performed_on))
}

function n(reason: ProgressionReason, name: string): number {
  const value = reason.params[name]
  return typeof value === 'number' ? value : 0
}

function text(reason: ProgressionReason, name: string): string {
  const value = reason.params[name]
  return value === null || value === undefined ? '' : String(value)
}

/** Why a goal is not (fully) measurable. */
export function reasonText(reason: ProgressionReason): string {
  const t = copy.reasons
  switch (reason.code) {
    case 'unknown_convention': return t.unknown_convention
    case 'assistance_above_body_mass':
      return t.assistance_above_body_mass(formatKg(n(reason, 'assistance_kg')), formatKg(n(reason, 'body_mass_kg')))
    case 'reps_above_estimation_range': return t.reps_above_estimation_range(n(reason, 'repetitions'), n(reason, 'max'))
    case 'no_body_mass': return t.no_body_mass(n(reason, 'max_age_days'))
    case 'deadline_passed': return t.deadline_passed(formatDate(text(reason, 'deadline')))
    case 'few_sessions': return t.few_sessions(n(reason, 'points'), n(reason, 'required'), n(reason, 'days') / 7)
    case 'rep_range_changed': {
      const previous = reason.params.previous_repetitions
      return t.rep_range_changed(
        n(reason, 'points'), n(reason, 'required'), previous === null ? '–' : String(previous), n(reason, 'repetitions'),
      )
    }
    case 'no_recent_session': return t.no_recent_session(n(reason, 'days'))
    default: return t.unknown(reason.code)
  }
}

/**
 * How far the remaining difference may be off, in words. A positive shift means the true difference
 * is larger than shown (P9).
 */
export function spreadText(low: number, high: number): string {
  const t = copy.notes
  if (low >= 0) return t.spreadLarger(percentText(low), percentText(high))
  if (high <= 0) return t.spreadSmaller(percentText(-high), percentText(-low))
  return t.spreadBoth(percentText(-low), percentText(high))
}

/** Notes that do not change measurability. */
export function noteText(reason: ProgressionReason): string {
  const t = copy.notes
  switch (reason.code) {
    case 'low_confidence_series': return t.low_confidence_series
    case 'lighter_sessions': return t.lighter_sessions(n(reason, 'sessions'))
    case 'recent_break': return t.recent_break(n(reason, 'days'), formatDate(text(reason, 'resumed_on')))
    case 'target_outside_rep_range': {
      const low = reason.params.spread_low_pct
      const high = reason.params.spread_high_pct
      const spread = typeof low === 'number' && typeof high === 'number' ? spreadText(low, high) : null
      return t.target_outside_rep_range(n(reason, 'repetitions'), n(reason, 'range_low'), n(reason, 'range_high'), spread)
    }
    case 'faster_than_history':
      return t.faster_than_history(
        pacePercentText(n(reason, 'required_pct')), pacePercentText(n(reason, 'fastest_pct')), n(reason, 'windows'),
        formatDate(text(reason, 'first_origin')),
      )
    default: return t.unknown(reason.code)
  }
}

export function paceReasonText(reason: ProgressionReason): string {
  if (reason.code === 'short_span') return copy.pace.short_span(n(reason, 'span_days'), n(reason, 'required'))
  return copy.pace.few_points(n(reason, 'points'), n(reason, 'required'), n(reason, 'days') / 7)
}

export function forecastReasonText(reason: ProgressionReason): string {
  const t = copy.forecastReasons
  switch (reason.code) {
    case 'no_points': return t.no_points
    case 'beyond_longest_horizon':
      return t.beyond_longest_horizon(n(reason, 'longest_days'), formatDate(text(reason, 'last_on')), n(reason, 'days_from_last'))
    case 'single_session': return t.single_session(formatDate(text(reason, 'last_on')))
    case 'trend_not_validated': return t.trend_not_validated
    case 'goal_not_measurable': return t.goal_not_measurable
    case 'no_trend': return t.no_trend
    case 'beyond_evaluated_horizons': return t.beyond_evaluated_horizons(n(reason, 'longest_days'))
    case 'gate_no_evidence': return t.gate_no_evidence(n(reason, 'horizon'))
    case 'gate_not_passed': return t.gate_not_passed(n(reason, 'horizon'))
    default: return t.unknown(reason.code)
  }
}

/** "+1.25 kg a week (+1%)". */
export function paceText(pace: Pace, unit: 'kg' | 'reps'): string {
  const pct = pace.pct_per_week === null ? null : signedPercent(pace.pct_per_week, pacePercentText)
  return copy.paceValue(signedValue(pace.per_week, unit), pct)
}

/** "37.5 kg" when both ends are equal, else "36.9–37.5 kg". */
function rangeText(low: number | null, high: number | null): string {
  if (low === null || high === null) return '–'
  if (formatKg(low) === formatKg(high)) return formatKg(low)
  return `${numberFormat.format(low)}–${formatKg(high)}`
}

/** The band that decides a change: the usual variation, never below the configured floor. */
function decisiveBand(item: Stagnation): number {
  return Math.max(item.noise_band_pct ?? 0, item.noise_floor_pct ?? 0)
}

/** The facts behind a stagnation state, never advice. */
export function stagnationText(item: Stagnation): string {
  const t = copy.stagnationText
  const low = item.low_confidence ? ` ${t.lowConfidence}` : ''
  switch (item.state) {
    case 'stalled':
      return t.stalled(item.sessions_since_best ?? 0, item.last_best_on ? formatDate(item.last_best_on) : '–',
        rangeText(item.value_low_kg, item.value_high_kg)) + low
    case 'lower':
      return t.lower(percentText(Math.abs(item.change_pct ?? 0)), percentText(decisiveBand(item))) + low
    case 'not_stalled':
      if (item.not_stalled_by === 'recent_best') return t.recent_best(item.sessions_since_best ?? 0) + low
      if (item.not_stalled_by === 'level_rise') {
        return t.level_rise(percentText(item.change_pct ?? 0), percentText(decisiveBand(item))) + low
      }
      return t.not_stalled + low
    default:
      switch (item.reason) {
        case 'inconsistent_history':
          return t.inconsistent_history(percentText(item.noise_band_pct ?? 0), percentText(item.noise_limit_pct ?? 0))
        case 'after_break': return t.after_break(item.resumed_on ? formatDate(item.resumed_on) : '–')
        case 'rep_range_changed': return t.rep_range_changed
        case 'no_recent_session': return t.no_recent_session
        case 'no_estimate': return t.no_estimate
        case 'no_level_before': return t.no_level_before
        default: return t.few_sessions
      }
  }
}

/** The one line for "Why this target": only for a stalled group (D10) or a lower estimate. */
export function stagnationLine(item: Stagnation | undefined): string | null {
  if (item?.state === 'lower') return stagnationText(item)
  if (item?.state !== 'stalled') return null
  return copy.stagnationText.line(stagnationText(item))
}

/** Null for a lower estimate, which is only a fact. */
export function stagnationLabel(item: Stagnation): string | null {
  return goalLabels.stagnation[item.state]
}

/** The line of a goal in the list: the label, or the fact alone when there is none. */
export function stagnationSummary(item: Stagnation): string {
  const label = stagnationLabel(item)
  return label === null ? stagnationText(item) : copy.stagnationText.line(label)
}

/** The same on the page of the goal, as a heading and its text. */
export function stagnationFact(item: Stagnation): { heading: string; text: string } {
  const label = stagnationLabel(item)
  const text = stagnationText(item)
  return label === null
    ? { heading: copy.lowerEstimate, text }
    : { heading: copy.stagnation, text: `${label}: ${text}` }
}

export function pastErrorText(error: PastError | null): string {
  if (!error) return copy.forecastTable.none
  return copy.forecastTable.errorValue(
    percentText(error.median_pct), percentText(error.p80_pct), error.forecasts, error.groups,
  )
}

export function forecastDateText(item: ForecastAt): string {
  const date = formatDate(item.on)
  return item.is_deadline ? copy.forecastTable.deadline(date) : copy.forecastTable.inWeeks(date, Math.round(item.days_ahead / 7))
}

export function gateResult(gate: Gate): string {
  if (gate.passes) return copy.gateTable.passes
  return gate.evidence ? copy.gateTable.notPassed : copy.gateTable.noEvidence
}

/** One point of the goal chart, in days since the epoch. */
export interface GoalChartPoint {
  day: number
  points?: number
  outside?: number
  low?: number
  noChange?: number
  trend?: number
  required?: number
  band?: [number, number]
}

/**
 * The chart's data: sessions split by how they enter the forecast, the no-change line from the last
 * session to the last forecast date, the pace line where it passed the gate, the required pace to the
 * deadline, and past forecast error at the forecast dates as a band around the no-change line.
 */
export function goalChartData(data: GoalForecast): GoalChartPoint[] {
  const byDay = new Map<number, GoalChartPoint>()
  const at = (key: string) => {
    const day = dayNumber(key)
    const found = byDay.get(day) ?? { day }
    byDay.set(day, found)
    return found
  }
  for (const point of data.series) {
    const entry = at(point.performed_on)
    if (!point.in_range) entry.outside = point.value
    else if (point.low_confidence) entry.low = point.value
    else entry.points = point.value
  }
  const shown = data.forecasts.filter((item) => item.no_change !== null)
  const lastSession = data.series.filter((point) => point.in_range).at(-1)
  if (data.level !== null && lastSession && shown.length > 0) {
    at(lastSession.performed_on).noChange = data.level
    for (const item of shown) {
      const entry = at(item.on)
      entry.noChange = item.no_change ?? undefined
      const error = item.no_change_error
      if (error && item.no_change !== null) {
        const spread = (item.no_change * error.p80_pct) / 100
        entry.band = [item.no_change - spread, item.no_change + spread]
      }
    }
  }
  if (data.trend_line) {
    at(data.trend_line.start_on).trend = data.trend_line.start_value
    at(data.trend_line.end_on).trend = data.trend_line.end_value
  }
  if (data.level !== null && data.target_value !== null && data.goal.deadline && data.required_pace) {
    at(data.as_of).required = data.level
    at(data.goal.deadline).required = data.target_value
  }
  return [...byDay.values()].sort((a, b) => a.day - b.day)
}

export function chartSummary(data: GoalForecast): string {
  const points = data.series
  if (points.length === 0) return copy.chart.noPoints
  const level = data.level === null ? null : valueText(data.level, data.unit)
  const target = data.target_value === null ? null : valueText(data.target_value, data.unit)
  return copy.chart.summary(
    points.length, formatDate(points[0].performed_on), formatDate(points[points.length - 1].performed_on), level, target,
  )
}

/** The form's state: strings as typed. */
export interface GoalFormState {
  exercise_id: string
  group: string
  goal_type: GoalType
  load: string
  repetitions: string
  deadline: string
  priority: string
  planned: string
  notes: string
}

export interface GroupChoice {
  key: string
  group: NamedComparisonGroup
}

export function groupChoiceKey(group: Pick<NamedComparisonGroup, 'equipment_id' | 'loading_convention' | 'execution'>): string {
  return [group.equipment_id ?? '', group.loading_convention, group.execution].join('|')
}

/** The request body for a form state, or null while it is incomplete. The server checks the rest. */
export function goalInput(state: GoalFormState, groups: GroupChoice[]): GoalInput | null {
  const choice = groups.find((item) => item.key === state.group)
  const repetitions = Number(state.repetitions)
  if (!choice || !state.exercise_id || !Number.isInteger(repetitions) || repetitions < 1) return null
  const bodyweight = choice.group.loading_convention === 'bodyweight'
  const load = state.load.trim() === '' ? null : Number(state.load)
  if (!bodyweight && (load === null || Number.isNaN(load))) return null
  const planned = state.planned.trim() === '' ? null : Number(state.planned)
  return {
    exercise_id: state.exercise_id,
    equipment_id: choice.group.equipment_id,
    loading_convention: choice.group.loading_convention,
    execution: choice.group.execution,
    goal_type: bodyweight ? 'reps_at_load' : state.goal_type,
    target_load_kg: bodyweight ? null : load,
    target_repetitions: repetitions,
    deadline: state.deadline || null,
    priority: Number(state.priority) || 2,
    planned_sessions_per_week: planned !== null && Number.isInteger(planned) ? planned : null,
    notes: state.notes.trim() || null,
  }
}
