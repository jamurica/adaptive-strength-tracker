import { labels, locale, messages } from './messages'
import type { ComparisonGroup, Exclusion, ExclusionReason, PersonalRecord, RecordMetric, RecordUnit, SetStrength } from './types'

const copy = messages.records
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })

export function formatKg(value: number): string {
  return copy.kg(numberFormat.format(value))
}

const ratioFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 3 })

export function formatRecordValue(value: number, unit: RecordUnit): string {
  if (unit === 'reps') return copy.reps(numberFormat.format(value), value)
  if (unit === 'ratio') return copy.ratio(ratioFormat.format(value))
  return formatKg(value)
}

const headlineMetrics: RecordMetric[] = ['weight', 'weight_at_reps', 'reps_at_weight', 'raw_e1rm']

/**
 * The records worth a line after a workout. Volumes, ratios and the second estimate follow from the
 * same sets and stay on the page of the exercise, and so does a load that the heaviest one repeats.
 */
export function headlineRecords(records: PersonalRecord[]): PersonalRecord[] {
  const heaviest = records.find((record) => record.metric === 'weight')?.value
  return headlineMetrics.flatMap((metric) => records.filter((record) => record.metric === metric && record.previous !== null
    && !(metric === 'weight_at_reps' && record.value === heaviest)))
}

/** Identifies a comparison group within one exercise. */
export function groupKey(group: ComparisonGroup): string {
  return [group.equipment_id ?? '', group.loading_convention, group.execution].join('|')
}

/** Equipment, loading convention and execution, e.g. "Rack barbell · Total load · Bilateral". */
export function groupTitle(group: ComparisonGroup): string {
  return [
    group.equipment_name ?? copy.noEquipment,
    labels.convention[group.loading_convention],
    labels.execution[group.execution],
  ].join(' · ')
}

/** An exclusion line. With a recorded load, a missing body mass only blocks relative strength. */
export function exclusionLabel(item: Exclusion, group: ComparisonGroup): string {
  const label = item.reason === 'no_body_mass' && group.load_basis === 'recorded'
    ? copy.noBodyMassRecorded
    : copy.exclusion[item.reason]
  return copy.exclusionCount(label, item.sets)
}

/** Row label. Repetition records name the recorded weight as it was logged in the group. */
export function recordLabel(record: PersonalRecord, group: ComparisonGroup): string {
  if (record.metric === 'reps_at_weight') {
    if (record.at_weight_kg === null) return copy.repsAtBodyweight
    const load = formatKg(record.at_weight_kg)
    if (group.loading_convention === 'added') return copy.repsWithAdded(load)
    if (group.loading_convention === 'assistance') return copy.repsWithAssistance(load)
    return copy.repsAt(load)
  }
  if (record.metric === 'weight_at_reps') return copy.loadFor(record.at_repetitions ?? 0)
  return copy.metric[record.metric]
}

export type EstimateKind = 'raw' | 'rir_adjusted'

// Per-set notes that leave an estimate empty, in the order they are explained.
const blockers: Record<EstimateKind, ExclusionReason[]> = {
  raw: ['no_body_mass', 'non_positive_load', 'above_estimation_range'],
  rir_adjusted: [
    'no_body_mass', 'non_positive_load', 'missing_rir', 'above_estimation_range', 'adjusted_above_estimation_range',
  ],
}

/** Why a set has no raw or RIR-adjusted estimate, or null when the estimate exists. */
export function missingEstimateReason(
  set: SetStrength, kind: EstimateKind, group: ComparisonGroup,
): ExclusionReason | null {
  if (set[kind] !== null) return null
  return blockers[kind].find((reason) => set.notes.includes(reason)
    // With a recorded load, a missing body mass blocks only relative strength.
    && !(reason === 'no_body_mass' && group.load_basis === 'recorded')) ?? null
}

export function estimateGapText(reason: ExclusionReason, limit: number): string {
  switch (reason) {
    case 'above_estimation_range':
      return copy.aboveRange(limit)
    case 'adjusted_above_estimation_range':
      return copy.adjustedAboveRange(limit)
    case 'no_body_mass':
    case 'non_positive_load':
    case 'missing_rir':
      return copy.estimateGap[reason]
    default:
      return copy.noEstimate
  }
}

/** A note for an improvement that comes only from a change in body mass (DECISIONS 030). */
export function bodyMassOnlyNote(record: PersonalRecord): string | null {
  const before = record.previous?.body_mass_kg ?? null
  const after = record.holders[0]?.body_mass_kg ?? null
  if (!record.improvement_from_body_mass_only || before === null || after === null) return null
  return copy.bodyMassOnly(formatKg(before), formatKg(after))
}
