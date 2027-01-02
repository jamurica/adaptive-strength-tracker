import type { BodyRegion, BodyView } from './body-shapes'

export type EquipmentType =
  | 'barbell' | 'dumbbell' | 'kettlebell' | 'machine' | 'cable'
  | 'bodyweight' | 'band' | 'other' | 'unknown'
export type LoadingConvention =
  | 'total' | 'per_hand' | 'per_side' | 'bodyweight' | 'added' | 'assistance' | 'unknown'
export type Execution = 'bilateral' | 'unilateral' | 'unknown'
export type Mechanics = 'compound' | 'isolation' | 'unknown'
export type WorkoutStatus = 'draft' | 'completed'
export type SetStatus = 'planned' | 'completed' | 'failed'
export type SetType = 'warm_up' | 'working' | 'back_off' | 'drop' | 'amrap' | 'failed_attempt'
export type MuscleRole = 'primary' | 'secondary'
export type MuscleGroup = 'chest' | 'shoulders' | 'arms' | 'core' | 'back' | 'hips' | 'legs' | 'neck'
export type MuscleView = 'front' | 'back' | 'both'

export interface Muscle {
  slug: string
  name: string
  group: MuscleGroup
  view: MuscleView
}

/** Weight is a heuristic volume-accounting coefficient. Null applies the role default. */
export interface MuscleAssignmentInput {
  muscle: string
  role: MuscleRole
  weight: number | null
}

export interface MuscleAssignment {
  muscle: string
  name: string
  group: MuscleGroup
  role: MuscleRole
  weight: number
}

export interface UnmappedMuscleLabel {
  label: string
  role: MuscleRole
  reason: 'ambiguous' | 'unrecognized' | 'duplicate'
}

export interface ExerciseMetadata {
  canonical_name: string
  category: string
  movement_pattern: string
  equipment_type: EquipmentType
  mechanics: Mechanics
  execution: Execution
  loading_convention: LoadingConvention
  description: string | null
}

export interface ExerciseInput extends ExerciseMetadata {
  muscles: MuscleAssignmentInput[]
}

export interface Exercise extends ExerciseMetadata {
  id: string
  aliases: { id: string; name: string }[]
  status: 'active' | 'pending'
  source: string
  muscles: MuscleAssignment[]
  unmapped_muscle_labels: UnmappedMuscleLabel[]
  /** In the list of the library: whether the owner has a workout with it. */
  logged?: boolean
  /** In the list of the library: whether it came with a later version of the catalog. Then it goes after the others that fit. */
  added_later?: boolean
}

export interface ExerciseMusclesUpdate {
  muscles: MuscleAssignmentInput[]
  unmapped_muscle_labels: Pick<UnmappedMuscleLabel, 'label' | 'role'>[]
}

export interface ExerciseRequest {
  id: string
  exercise_id: string
  original_name: string
  status: 'pending' | 'approved' | 'merged'
  resolved_exercise_id: string | null
  created_at: string
  resolved_at: string | null
}

export interface EquipmentInput {
  name: string
  gym_name: string | null
  manufacturer: string | null
  model: string | null
  equipment_type: EquipmentType
  mechanical_ratio: number | null
  load_increment_kg: number | null
  available_loads_kg: number[]
  loading_convention: LoadingConvention
  execution: Execution
}

export interface Equipment extends EquipmentInput {
  id: string
  gym_id: string | null
}

/** What was used for an exercise at a gym, the last used first. `equipment_id` can be filled in without asking. */
export interface EquipmentSuggestion {
  exercise_id: string
  gym_id: string
  equipment_id: string | null
  used: { equipment_id: string; last_used_on: string }[]
}

/** How many entries of finished workouts one comparison group has. */
export interface ComparisonGroupEntries {
  exercise_id: string
  equipment_id: string | null
  loading_convention: LoadingConvention
  execution: Execution
  entries: number
  last_used_on: string
}

export interface EquipmentHistory {
  groups: ComparisonGroupEntries[]
  suggestions: EquipmentSuggestion[]
}

export interface SetInput {
  id?: string
  set_type: SetType
  status: SetStatus
  weight_kg: number | null
  repetitions: number
  rir: number | null
  muscular_failure: boolean | null
  notes: string | null
}

export interface WorkoutExerciseInput {
  id?: string
  exercise_id: string
  equipment_id: string | null
  original_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  notes: string | null
  /** Discomfort during this exercise, 0–5. Null means not recorded, which differs from 0. */
  discomfort: number | null
  sets: SetInput[]
}

export interface Readiness {
  sleep_hours: number | null
  energy: number | null
  mood: number | null
  soreness: number | null
  discomfort: number | null
}

export interface WorkoutInput {
  title: string
  performed_on: string
  status: WorkoutStatus
  notes: string | null
  readiness: Readiness | null
  exercises: WorkoutExerciseInput[]
}

interface WorkoutExercise extends WorkoutExerciseInput {
  id: string
  exercise_name: string
  equipment_name: string | null
  sets: (SetInput & { id: string })[]
}

export interface Workout extends WorkoutInput {
  id: string
  revision: number
  created_at: string
  updated_at: string
  exercises: WorkoutExercise[]
}

/** Issue codes of the notebook notation parser (`ast_app.notation.issues.IssueCode`). */
export const notationIssueCodes = [
  'empty_entry', 'unrecognized_text', 'unbalanced_parenthesis', 'empty_parentheses', 'mark_without_set',
  'weight_without_repetitions', 'weight_missing', 'weight_for_bodyweight', 'plus_requires_assistance',
  'plus_on_repetitions', 'ambiguous_multiplication', 'ambiguous_decimal_comma', 'invalid_repetitions',
  'zero_repetitions', 'many_repetitions', 'number_out_of_range', 'invalid_rir', 'invalid_count',
  'count_with_effort', 'conflicting_marks',
  'exercise_before_date', 'invalid_date', 'future_date', 'date_line_with_sets', 'year_rollover',
  'sets_without_exercise', 'name_without_sets', 'line_without_sets', 'name_too_long', 'sets_in_name',
  'workout_without_exercises', 'stray_brace', 'nested_superset', 'unclosed_superset', 'superset_without_brace',
  'invalid_sleep', 'invalid_energy', 'invalid_soreness', 'unrecognized_readiness', 'readiness_text',
  'repeated_readiness', 'readiness_before_date', 'date_line_with_readiness', 'readiness_of_cardio',
] as const
export type NotationIssueCode = typeof notationIssueCodes[number]

export interface NotationIssue {
  code: NotationIssueCode
  severity: 'error' | 'warning'
  message: string
  token: string
  start: number
  end: number
  line: number | null
  column: number | null
}

/** A set read from notation, ready for the workout editor. */
export interface ParsedSet extends Omit<SetInput, 'id'> {
  start: number
  end: number
}

export interface NotationSetsResult {
  sets: ParsedSet[]
  issues: NotationIssue[]
  has_errors: boolean
}

export type NameMatch = 'personal_alias' | 'catalog' | 'uncertain' | 'unrecognized'

/** A choice for one notebook name: an exercise, or a new provisional exercise. */
export interface NotebookNameChoice {
  name: string
  exercise_id?: string
  new?: boolean
  remember: boolean
}

/** Equipment and loading for one name at one gym. An absent field keeps the suggestion. */
export interface NotebookEquipmentChoice {
  name: string
  gym: string | null
  equipment_id?: string | null
  loading_convention?: LoadingConvention
  execution?: Execution
}

export interface NotebookWorkoutChoice {
  index: number
  performed_on?: string
  title?: string
  include?: boolean
  /** Null means no gym. Left out, the date line or the choice for the whole text counts. */
  gym_id?: string | null
}

export interface NotebookInput {
  text: string
  year: number
  today: string
  gym_id: string | null
  names: NotebookNameChoice[]
  equipment: NotebookEquipmentChoice[]
  workouts: NotebookWorkoutChoice[]
  cardio: NotebookCardioChoice[]
}

export type CardioKind = 'pool' | 'run' | 'treadmill' | 'bike' | 'elliptical' | 'other'

/** Seconds for 100 metres or for a kilometre, or kilometres per hour. */
export interface CardioPace {
  value: number
  unit: 'per_100_m' | 'per_km' | 'km_per_hour'
}

export interface CardioEntry {
  id: string
  performed_on: string
  kind: CardioKind
  duration_s: number | null
  distance_m: number | null
  notes: string | null
  original_text: string | null
  pace: CardioPace | null
}

export interface CardioTotals {
  entries: number
  duration_s: number
  distance_m: number
  /** Entries that the sums cannot count. */
  without_duration: number
  without_distance: number
}

export interface CardioWeek extends CardioTotals {
  week_start: string
}

export interface CardioBest {
  kind: CardioKind
  entries: number
  longest: CardioEntry
  longest_by: 'distance' | 'duration'
  fastest: CardioEntry | null
}

export interface CardioSummary {
  weeks: CardioWeek[]
  bests: CardioBest[]
}

/** The values of one cardio line. A time or distance given here, also null, answers its question. */
export interface NotebookCardioChoice {
  index: number
  include?: boolean
  performed_on?: string
  kind?: CardioKind
  duration_s?: number | null
  distance_m?: number | null
}

export type NotebookCardioQuestion =
  | 'kind_unclear' | 'no_values' | 'unread_number' | 'several_values' | 'time_without_unit' | 'metres_or_minutes'
  | 'pace_differs' | 'unlikely_speed'

export interface NotebookCardioPreview {
  index: number
  line: number
  text: string
  performed_on: string | null
  kind: CardioKind | null
  duration_s: number | null
  distance_m: number | null
  pace: CardioPace | null
  note: string | null
  include: boolean
  duplicate: 'existing' | 'paste' | null
  question: NotebookCardioQuestion | null
  readings: { duration_s: number | null; distance_m: number | null; pace: CardioPace | null }[]
  issues: NotationIssue[]
}

export interface NotebookName {
  key: string
  name: string
  match: NameMatch
  matched_exercise_id: string | null
  matched_exercise_name: string | null
  exercise_id: string | null
  exercise_name: string | null
  new: boolean
  remember: boolean
  resolved: boolean
  candidates: { id: string; name: string; status: 'active' | 'pending' }[]
  exercises: number
}

export interface NotebookEquipmentGroup {
  name: string
  key: string
  gym: string | null
  gym_id: string | null
  exercise_id: string | null
  equipment_id: string | null
  equipment_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  suggested: boolean
  /** Several were used at this gym, and none is chosen yet. */
  ask: boolean
  used: { id: string; name: string; last_used_on: string }[]
}

export interface NotebookExercisePreview {
  line: number
  original_name: string
  key: string
  exercise_id: string | null
  exercise_name: string | null
  equipment_id: string | null
  equipment_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  notes: string | null
  drop_set: boolean
  superset: number | null
  sets: ParsedSet[]
  issues: NotationIssue[]
}

export interface NotebookWorkoutPreview {
  index: number
  line: number
  written_on: string | null
  performed_on: string | null
  title: string
  default_title: string
  gym: string | null
  gym_id: string | null
  /** What the date line says after the date: a gym, or something else. */
  written_gym: string | null
  include: boolean
  duplicate: 'existing' | 'paste' | null
  /** Stored workouts on this date, when this one is not a duplicate of one of them. */
  same_date: number
  /** Sleep, energy and soreness from the readiness line. Null when none was read. */
  readiness: Readiness | null
  exercises: NotebookExercisePreview[]
  issues: NotationIssue[]
}

export interface NotebookSummary {
  workouts: number
  included: number
  exercises: number
  sets: number
  errors: number
  warnings: number
  unresolved_names: number
  equipment_questions: number
  same_date: number
  cardio: number
  cardio_included: number
  cardio_questions: number
}

export interface NotebookPreview {
  workouts: NotebookWorkoutPreview[]
  cardio: NotebookCardioPreview[]
  names: NotebookName[]
  equipment: NotebookEquipmentGroup[]
  issues: NotationIssue[]
  /** The year before, when it would bring a date after today back into the past. Only an offer. */
  suggested_year: number | null
  summary: NotebookSummary
  can_import: boolean
}

export interface NotebookImportResult {
  workouts: number
  skipped: number
  exercises: number
  sets: number
  new_exercises: number
  remembered_names: number
  working_sets_without_rir: number
  workout_ids: string[]
  cardio: number
  cardio_skipped: number
}

export interface WorkoutSummary {
  id: string
  title: string
  performed_on: string
  status: WorkoutStatus
  exercise_count: number
  set_count: number
  discomfort: { exercise_name: string; discomfort: number }[]
}

export interface DashboardData {
  completed_workouts: number
  draft_workouts: number
  logged_sets: number
  recent_workouts: WorkoutSummary[]
  weekly_activity: {
    week_start: string
    workouts: number
    cardio: number
    cardio_duration_s: number
    cardio_distance_m: number
  }[]
}

export interface TransferResult {
  created: number
  skipped: number
}

export const circumferenceFields = [
  'neck_cm', 'chest_cm', 'waist_cm', 'hips_cm', 'arm_cm', 'thigh_cm', 'calf_cm',
] as const
export type CircumferenceField = (typeof circumferenceFields)[number]

export type BodyMeasurementInput = {
  measured_on: string
  body_mass_kg: number | null
  notes: string | null
} & Record<CircumferenceField, number | null>

export type BodyMeasurement = BodyMeasurementInput & {
  id: string
  created_at: string
  updated_at: string
}

export type RecordWindow = 'all' | '30' | '90' | '365'
export type RecordMetric =
  | 'weight' | 'single' | 'raw_e1rm' | 'rir_adjusted_e1rm' | 'reps_at_weight' | 'weight_at_reps'
  | 'set_volume' | 'workout_exercise_volume' | 'relative_strength'
export type RecordKind = 'measured' | 'estimated'
export type RecordUnit = 'kg' | 'reps' | 'ratio'
/** The first four exclude a set. The others are per-set notes; one set can carry several. */
export type ExclusionReason =
  | 'warm_up' | 'failed_attempt' | 'not_completed' | 'unknown_convention' | 'no_body_mass'
  | 'non_positive_load' | 'above_estimation_range' | 'adjusted_above_estimation_range' | 'missing_rir'

export interface StrengthModel {
  version: string
  formulas: string[]
  ensemble: string
  normal_max_effective_reps: number
  low_confidence_max_effective_reps: number
  body_mass_max_age_days: number
}

/** Sets are compared only within one group: exercise, equipment, loading convention, execution. */
export interface ComparisonGroup {
  exercise_id: string
  equipment_id: string | null
  equipment_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  load_basis: 'recorded' | 'effective'
}

/** Model output, never a measurement. Model divergence is not a confidence interval. */
export interface E1RMEstimate {
  load_kg: number
  effective_repetitions: number
  epley_kg: number
  brzycki_kg: number
  ensemble_kg: number
  model_divergence_kg: number
  confidence: 'normal' | 'low'
}

export interface RecordHolder {
  workout_id: string
  performed_on: string
  set_ids: string[]
  value: number
  recorded_weight_kg: number | null
  repetitions: number | null
  body_mass_kg: number | null
  estimate: E1RMEstimate | null
}

export interface PersonalRecord {
  metric: RecordMetric
  kind: RecordKind
  unit: RecordUnit
  at_weight_kg: number | null
  at_repetitions: number | null
  value: number
  performed_on: string
  previous: { value: number; performed_on: string; body_mass_kg: number | null } | null
  /** Rounded value minus rounded previous value. */
  improvement: number | null
  /** The same recorded weight and repetitions gave more only because body mass changed. */
  improvement_from_body_mass_only: boolean
  holders: RecordHolder[]
}

/** The records that one workout set by improving an earlier result, and still holds. */
export interface WorkoutRecords {
  workout_id: string
  title: string
  performed_on: string
  exercises: { exercise_name: string; group: ComparisonGroup; first_time: boolean; records: PersonalRecord[] }[]
}

export interface Exclusion {
  reason: ExclusionReason
  sets: number
}

interface AnalysisHeader {
  exercise_id: string
  exercise_name: string
  as_of: string
  window: RecordWindow
  window_start: string | null
  model: StrengthModel
}

export interface RecordsData extends AnalysisHeader {
  groups: { group: ComparisonGroup; records: PersonalRecord[]; excluded: Exclusion[] }[]
}

export interface SetStrength {
  workout_id: string
  set_id: string
  performed_on: string
  recorded_weight_kg: number | null
  load_kg: number | null
  body_mass_kg: number | null
  repetitions: number
  rir: number | null
  raw: E1RMEstimate | null
  rir_adjusted: E1RMEstimate | null
  notes: ExclusionReason[]
}

export interface StrengthData extends AnalysisHeader {
  groups: { group: ComparisonGroup; sets: SetStrength[]; excluded: Exclusion[] }[]
}

/** Training analytics rules (`ast-training-v2`), reported next to the strength model. */
export interface TrainingModel {
  version: string
  /** Sessions with a best needed in each period before two bests are compared (bests only). */
  min_sessions_for_bests: number
  min_period_days: number
  max_period_days: number
  max_weeks: number
}

/** One session best: `measured` for load, `estimated` for e1RM, which is model output. */
export interface SessionPoint {
  kind: RecordKind
  value_kg: number
  performed_on: string
  workout_id: string
  /** The first set on a tie. */
  set_id: string
  recorded_weight_kg: number | null
  repetitions: number | null
  body_mass_kg: number | null
  estimate: E1RMEstimate | null
}

/** One workout within one comparison group. Only normal-confidence estimates are session bests. */
export interface SessionBest {
  workout_id: string
  performed_on: string
  counted_sets: number
  best_load: SessionPoint | null
  best_raw_e1rm: SessionPoint | null
  best_rir_adjusted_e1rm: SessionPoint | null
}

export interface SessionBestsData extends AnalysisHeader {
  training_model: TrainingModel
  /** Sessions are oldest first. */
  groups: { group: ComparisonGroup; sessions: SessionBest[]; excluded: Exclusion[] }[]
}

/** Comparison group with the exercise name, used where groups of several exercises are listed. */
export interface NamedComparisonGroup extends ComparisonGroup {
  exercise_name: string
}

/** Monday to Sunday. `complete` is false for the week of `as_of` before its Sunday. */
export interface TrainingWeek {
  week_start: string
  week_end: string
  complete: boolean
}

export interface MuscleCounts {
  direct_sets: number
  /** Sum of heuristic accounting weights, not measured activation. */
  weighted_sets: number
  sessions: number
}

export interface MuscleVolumeRow {
  muscle: string
  name: string
  group: MuscleGroup
  view: MuscleView
  /** Aligned with `MuscleVolumeData.weeks`. */
  weeks: MuscleCounts[]
  total: MuscleCounts
}

/** Volume load is per comparison group only and never summed across groups or into a muscle. */
export interface LoadTotals {
  sets: number
  sessions: number
  sets_without_load: number
  /** Null when a counted set lacks a positive comparable load; 0 when there are no sets. */
  volume_load_kg: number | null
}

export interface LoadGroup {
  group: NamedComparisonGroup
  muscles: { muscle: string; role: MuscleRole; weight: number }[]
  weeks: LoadTotals[]
  total: LoadTotals
}

export interface MuscleVolumeData {
  as_of: string
  model: TrainingModel
  weeks: TrainingWeek[]
  muscles: MuscleVolumeRow[]
  unassigned: { weeks: number[]; exercises: { exercise_id: string; exercise_name: string }[] }
  load_groups: LoadGroup[]
  excluded: Exclusion[]
}

export type VolumeLevel = 'none' | 'low' | 'moderate' | 'high'
export type MapPeriodKind = '7' | 'week' | '28'

/** Map rules (`ast-muscle-map-v2`): thresholds in weighted sets per week and the RIR limit. */
export interface MapRules {
  version: string
  moderate_from: number
  high_above: number
  effort_rir_limit: number
}

/** Counted sets by recorded RIR. The parts add up to the region's sets and never change its level. */
export interface EffortSplit {
  within_limit: number
  above_limit: number
  not_recorded: number
}

export interface MapRegion {
  region: BodyRegion
  views: BodyView[]
  level: VolumeLevel
  sets: number
  sessions: number
  /** Each set adds the largest weight of its muscles in the region. */
  weighted_sets: number
  weighted_sets_per_week: number
  effort: EffortSplit
  /** Per muscle; these do not add up to the region's value. */
  muscles: (MuscleCounts & { muscle: string; name: string })[]
  /** Largest contribution first; these add up to the region's weighted sets. */
  exercises: { exercise_id: string; exercise_name: string; sets: number; weighted_sets: number }[]
}

/** `complete` is false only for a current week before its Sunday. */
export interface MapPeriod {
  kind: MapPeriodKind
  start: string
  end: string
  days: number
  complete: boolean
}

export interface MuscleMapData {
  as_of: string
  period: MapPeriod
  model: TrainingModel
  map_rules: MapRules
  /** Every region, in display order. */
  regions: MapRegion[]
  unassigned: { sets: number; exercises: { exercise_id: string; exercise_name: string }[] }
  excluded: Exclusion[]
}

export interface AnalysisPeriod {
  start: string
  end: string
  days: number
}

/**
 * Later minus earlier period. Descriptive only: no significance test and no implied cause.
 * `insufficient_data`: a best with too few sessions. `no_data`: a volume load that is unknown.
 */
export interface Difference {
  value: number | null
  status: 'ok' | 'insufficient_data' | 'no_data'
}

export interface GroupPeriod {
  sessions: number
  sets: number
  sets_per_week: number
  sets_without_load: number
  volume_load_kg: number | null
  volume_load_per_week_kg: number | null
  best_load: SessionPoint | null
  load_sessions: number
  best_raw_e1rm: SessionPoint | null
  raw_sessions: number
  best_rir_adjusted_e1rm: SessionPoint | null
  adjusted_sessions: number
}

export interface GroupComparison {
  group: NamedComparisonGroup
  a: GroupPeriod
  b: GroupPeriod
  difference: {
    sets_per_week: Difference
    volume_load_per_week_kg: Difference
    best_load_kg: Difference
    best_raw_e1rm_kg: Difference
    best_rir_adjusted_e1rm_kg: Difference
  }
}

export interface MusclePeriod {
  sessions: number
  direct_sets: number
  weighted_sets: number
  direct_sets_per_week: number
  weighted_sets_per_week: number
}

export interface MuscleComparison {
  muscle: string
  name: string
  group: MuscleGroup
  a: MusclePeriod
  b: MusclePeriod
  difference: { direct_sets_per_week: Difference; weighted_sets_per_week: Difference }
}

export interface TotalsPeriod {
  sessions: number
  sets: number
  sessions_per_week: number
  sets_per_week: number
  unassigned_sets: number
}

export interface PeriodComparisonData {
  a: AnalysisPeriod
  b: AnalysisPeriod
  model: TrainingModel
  strength_model: StrengthModel
  totals: {
    a: TotalsPeriod
    b: TotalsPeriod
    difference: { sessions_per_week: Difference; sets_per_week: Difference }
  }
  groups: GroupComparison[]
  muscles: MuscleComparison[]
}

export interface CountTile {
  previous: number
  current: number
  difference: Difference
}

/** Two counts of a month summary. The difference is null unless the months can be compared. */
export interface MonthCount {
  previous: number
  current: number
  difference: Difference | null
}

/** How much was written down beside the weights and repetitions. */
export interface MonthRecorded {
  working_sets: number
  with_rir: number
  workouts: number
  sleep: number
  energy: number
  soreness: number
  /** Workouts with all three. */
  complete: number
}

export interface YearTotals {
  workouts: number
  weeks: number
  sets: number
  cardio: number
}

/** A day with a completed workout or a cardio entry. */
export interface YearDay {
  day: string
  workouts: number
  /** Counted sets of all workouts of the day. */
  sets: number
  cardio: number
}

export interface YearData {
  year: number
  /** The last day that is shown: today, or the end of an earlier year. */
  until: string
  /** The years with a workout or cardio, oldest first. */
  years: number[]
  days: YearDay[]
  totals: YearTotals
  months: (YearTotals & { month: string })[]
  lighter_weeks: LighterWeek[]
}

export interface MonthSummaryData {
  month: string
  latest_month: string
  /** The month of the first workout or cardio entry. */
  first_month: string | null
  finished: boolean
  previous: AnalysisPeriod
  current: AnalysisPeriod
  /** Finished, with a workout in both months. */
  comparable: boolean
  /** The day of the first workout when it cuts one of the two months short. */
  log_starts_on: string | null
  model: TrainingModel
  strength_model: StrengthModel
  workouts: MonthCount
  weeks: MonthCount
  sets: MonthCount
  unassigned_sets: number
  muscles: {
    muscle: string
    name: string
    previous_direct_sets: number
    current_direct_sets: number
    previous_weighted_sets: number
    current_weighted_sets: number
    difference: Difference | null
  }[]
  records: { group: NamedComparisonGroup; records: PersonalRecord[] }[]
  /** Null while the month is not over. */
  estimates: {
    changes: {
      group: NamedComparisonGroup
      previous: SessionPoint
      previous_sessions: number
      current: SessionPoint
      current_sessions: number
      difference: Difference
      change_pct: number
      spread_pct: number
    }[]
    within_spread: number
    body_mass_only: number
    few_sessions: number
    spread_unknown: number
  } | null
  cardio: { kind: CardioKind; previous: CardioTotals; current: CardioTotals }[]
  plan: {
    plan_name: string
    created_on: string
    /** `previous` is null when the plan was made after the month before. */
    modules: { label: string; name: string | null; previous: number | null; current: number }[]
    outside: number
    unclear: number
  } | null
  lighter_weeks: LighterWeek[]
  previous_lighter_weeks: LighterWeek[]
  recorded: MonthRecorded
  previous_recorded: MonthRecorded
}

export interface TrainingOverviewData {
  as_of: string
  previous: AnalysisPeriod
  current: AnalysisPeriod
  model: TrainingModel
  strength_model: StrengthModel
  sessions: CountTile
  sets: CountTile
  top_muscles: { muscle: string; name: string; direct_sets: number; weighted_sets: number }[]
  recent: { group: NamedComparisonGroup; sessions: number; session: SessionBest }[]
}

// V0.3 next-session targets (rules ast-progression-v6, METHODOLOGY "V0.3 adaptive progression").
export type ProgressionAction =
  | 'unavailable' | 'insufficient_data' | 'hold_discomfort' | 'recalibrate_break' | 'recalibrate'
  | 'hold_effort' | 'increase_load' | 'top_no_load' | 'decrease_load' | 'hold_decline'
  | 'hold_single_weaker' | 'increase_reps' | 'hold_after_gap'
export type RangeSource = 'user' | 'exercise_default' | 'default'
export type RecommendationStatus = 'open' | 'evaluated' | 'superseded'
export type OutcomeDecision = 'followed' | 'modified' | 'not_followed'
export type OutcomeResult = 'met' | 'partly_met' | 'missed' | 'not_comparable'

/** A step of the explanation. The client renders the code; no text comes from the server. */
export interface ProgressionReason {
  code: string
  params: Record<string, number | string | boolean | null>
}

export interface WarmUp {
  load_kg: number
  repetitions: number
}

/** `load_kg` is the recorded value of the convention (per hand, added, assistance); null: bodyweight. */
export interface ProgressionTarget {
  load_kg: number | null
  sets: number
  rep_low: number
  rep_high: number
  target_reps: number
  target_rir: number
  warm_ups: WarmUp[]
}

export interface RepRangeUsed {
  low: number
  high: number
  source: RangeSource
  /** The training profile sets the range. */
  from_profile: boolean
}

export interface ProgressionSet {
  set_type: SetType
  status: SetStatus
  weight_kg: number | null
  repetitions: number
  rir: number | null
  muscular_failure: boolean | null
}

export interface LastSession {
  workout_id: string
  workout_title: string | null
  performed_on: string
  position: number
  working_load_kg: number | null
  discomfort: number | null
  sets: ProgressionSet[]
}

export interface GroupRhythm {
  gaps: number[]
  rhythm_days: number
  gap_after_days: number
  break_after_days: number
  active_until_days: number
  days_since_last: number | null
}

export interface SavedTarget {
  id: string
  generated_on: string
  created_at: string
  action: ProgressionAction
  target: ProgressionTarget
  matches_live: boolean
}

export interface GroupTarget {
  group: NamedComparisonGroup
  action: ProgressionAction
  target: ProgressionTarget | null
  reasons: ProgressionReason[]
  rep_range: RepRangeUsed
  last_session: LastSession | null
  rhythm: GroupRhythm
  saved: SavedTarget | null
  stagnation: Stagnation
}

export interface NextSessionData {
  as_of: string
  version: string
  profile: ProfileName
  strength_version: string
  groups: GroupTarget[]
}

export interface RecommendationOutcome {
  status: 'pending' | 'evaluated'
  workout_id: string | null
  workout_title: string | null
  performed_on: string | null
  computed_decision: OutcomeDecision | null
  manual_decision: OutcomeDecision | null
  decision: OutcomeDecision | null
  result: OutcomeResult | null
  load_kg: number | null
  sets: number | null
  repetitions: number[]
  rir: (number | null)[]
  discomfort: number | null
  stored_at: string | null
}

export interface SavedRecommendation {
  id: string
  group: NamedComparisonGroup
  generated_on: string
  created_at: string
  status: RecommendationStatus
  version: string
  action: ProgressionAction
  target: ProgressionTarget
  rep_range: RepRangeUsed
  reasons: ProgressionReason[]
  outcome: RecommendationOutcome | null
}

export interface SaveTargetsResult {
  generated_on: string
  saved: SavedRecommendation[]
  superseded: number
  evaluated: number
}

export interface RepRangeSetting {
  exercise_id: string
  exercise_name: string
  rep_min: number
  rep_max: number
  updated_at: string
}

/** Null is not set. */
export interface SettingsValues {
  muscle_map_moderate_from: number | null
  muscle_map_high_above: number | null
  body_mass_max_age_days: number | null
  default_exercises: number | null
  default_sets: number | null
  /** What stays of the ordinary load and number of sets in a lighter week, in percent. */
  lighter_load_percent: number | null
  lighter_sets_percent: number | null
}

export type ProfileName = 'hybrid' | 'strength' | 'hypertrophy' | 'maintenance'

/** Where a value comes from. The environment is the configuration of the installation. */
export type SettingSource = 'own' | 'profile' | 'environment' | 'recent_workouts' | 'default'

/** Null values of a profile follow the installation or the last workouts. */
export interface TrainingProfile {
  name: ProfileName
  version: string
  sets: number | null
  map_limits: [number, number] | null
  weights: { region: BodyRegion; weight: number }[]
  /** The range of every exercise that is not in `ranges`. */
  low: number
  high: number
  ranges: { low: number; high: number; exercises: string[] }[]
  /** The most that a load worked out again rises at a time, as a share. Null: no limit. */
  max_rise: number | null
}

export interface SettingsRead {
  own: SettingsValues
  /** What applies where nothing of the owner's is set. A null size follows the last workouts. */
  inherited: SettingsValues
  inherited_from: Record<keyof SettingsValues, SettingSource>
  profile: { name: ProfileName; source: SettingSource }
  profiles: TrainingProfile[]
  updated_at: string | null
}

export interface RangeInUse {
  exercise_id: string
  exercise_name: string
  low: number
  high: number
  source: 'own' | 'profile' | 'default'
}

interface ValueInUse {
  value: number | null
  source: SettingSource
}

export interface PreviewExercise {
  exercise_name: string
  sets: number
  rep_low: number
  rep_high: number
  target_reps: number | null
  above_range?: boolean
  target_rir: number
  loading_convention: LoadingConvention
  load_kg: number | null
  needs_own_load: boolean
}

/** What another profile would change. Nothing is stored. */
export interface ProfilePreview {
  current: ProfileName
  profile: ProfileName
  values: { name: 'default_sets' | 'muscle_map_moderate_from' | 'muscle_map_high_above'; now: ValueInUse; then: ValueInUse }[]
  ranges: { exercise_id: string; exercise_name: string; now: { low: number; high: number }; then: { low: number; high: number } }[]
  trained_exercises: number
  own_ranges: number
  workout_on: string
  workout_now: PreviewExercise[]
  workout_then: PreviewExercise[]
  levels: { region: BodyRegion; weighted_sets_per_week: number; now: VolumeLevel; then: VolumeLevel }[]
  open_targets: number
  waiting_proposals: number
  goals: number
}

export interface NamedExercise {
  id: string
  name: string
}

/** A notebook name that the import takes as an exercise of the owner's choice. */
export interface RememberedName {
  id: string
  name: string
  exercise: NamedExercise
  /** What the import would take without this name, or null when the catalog does not know it. */
  catalog_exercise: NamedExercise | null
  updated_at: string
}

/**
 * One table of the file with everything. `present` rows are here with the same content, `different` ones
 * with other values or fewer parts. Both stay as they are here.
 */
export interface DataTableResult {
  table: string
  rows: number
  added: number
  present: number
  different: number
}

export interface DataImportResult {
  exported_at: string
  tables: DataTableResult[]
  /** Exercises of the file that are an exercise with another name here. */
  other_names: { name: string; here: string }[]
  /** Exercises whose muscles in the file differ from those in the library here, which stay. */
  other_muscles: string[]
}

// V0.4 goal forecasting (rules ast-forecast-v2). Nothing here is a probability.

export type GoalType = 'load_for_reps' | 'reps_at_load'
export type GoalRecordStatus = 'active' | 'abandoned'
export type GoalState = 'active' | 'reached' | 'expired' | 'abandoned'
export type Measurability = 'measurable' | 'partly_measurable' | 'not_measurable'
export type StagnationState = 'stalled' | 'lower' | 'not_stalled' | 'not_assessed'

export interface GoalInput {
  exercise_id: string
  equipment_id: string | null
  loading_convention: LoadingConvention
  execution: Execution
  goal_type: GoalType
  /** Recorded in the group's convention; null for a bodyweight goal. */
  target_load_kg: number | null
  target_repetitions: number
  deadline: string | null
  priority: number
  planned_sessions_per_week: number | null
  notes: string | null
}

export interface Stagnation {
  state: StagnationState
  reason: string | null
  sessions: number
  noise_band_pct: number | null
  /** The smallest band used to judge a change (review P3-8). */
  noise_floor_pct: number | null
  noise_limit_pct: number | null
  level_now_kg: number | null
  level_before_kg: number | null
  change_pct: number | null
  sessions_since_best: number | null
  last_best_on: string | null
  value_low_kg: number | null
  value_high_kg: number | null
  low_confidence: boolean
  resumed_on: string | null
  last_session_on: string | null
  break_after_days: number | null
  /** Why a group is not stalled: a recent best or a level rise beyond the band. */
  not_stalled_by: 'recent_best' | 'level_rise' | null
}

/** A logged set: measured, never estimated. */
export interface MeasuredSet {
  performed_on: string
  workout_id: string
  set_id: string
  weight_kg: number | null
  repetitions: number
  load_kg: number | null
}

export interface BestMeasured {
  for_target: MeasuredSet | null
  heaviest: MeasuredSet | null
}

export interface Pace {
  per_week: number
  pct_per_week: number | null
  origin: string | null
}

/** The fastest fitted pace so far and the windows it is taken from (review P2-4). */
export interface FastestPace extends Pace {
  windows: number
  first_origin: string
  last_origin: string
  /** Enough windows to compare the required pace with it. */
  comparable: boolean
}

export interface GoalRepRange {
  reference: number
  low: number
  high: number
  changed_on: string | null
  previous_repetitions: number | null
}

export interface ConversionSpread {
  low_pct: number
  high_pct: number
}

interface GoalComputed {
  as_of: string
  state: GoalState
  reached_on: string | null
  measurability: Measurability
  reasons: ProgressionReason[]
  notes_codes: ProgressionReason[]
  unit: 'kg' | 'reps'
  best: BestMeasured
  level: number | null
  /** How many of the last points the level is the median of (at most 3). */
  level_points: number
  target_value: number | null
  required_change: number | null
  required_change_pct: number | null
}

export interface Goal {
  id: string
  group: NamedComparisonGroup
  goal_type: GoalType
  target_load_kg: number | null
  target_repetitions: number
  deadline: string | null
  priority: number
  planned_sessions_per_week: number | null
  status: GoalRecordStatus
  notes: string | null
  created_at: string
  updated_at: string
  revision: number
}

export interface GoalSummary extends Goal, GoalComputed {
  reached_late: boolean
  required_pace: Pace | null
  observed_pace: Pace | null
  stagnation: Stagnation
}

export interface GoalPreview extends GoalComputed {
  rep_range: GoalRepRange | null
  low_confidence: boolean
  conversion_spread: ConversionSpread | null
}

export interface SeriesPoint {
  performed_on: string
  value: number
  repetitions: number | null
  low_confidence: boolean
  in_range: boolean
}

/** How wrong past forecasts at one horizon were, in percent of the observed value. */
export interface PastError {
  horizon: number
  median_pct: number
  p80_pct: number
  mae_pct: number
  bias_pct: number
  forecasts: number
  groups: number
  target_dates: number
}

export interface GateGroup {
  group: NamedComparisonGroup
  forecasts: number
}

export interface Gate {
  horizon: number
  forecasts: number
  groups: number
  groups_with_minimum: number
  target_dates: number
  per_group: GateGroup[]
  skill: number | null
  /** Skill against the median of the last points; the gate needs both skills. */
  skill_median: number | null
  evidence: boolean
  passes: boolean
  naive_error: PastError | null
  median_error: PastError | null
  trend_error: PastError | null
}

export interface GateRules {
  forecasts: number
  groups: number
  group_forecasts: number
  target_dates: number
  skill: number
  reference_models: string[]
  target_window_days: number
  fastest_windows: number
  fastest_span_days: number
}

export interface ForecastAt {
  on: string
  is_deadline: boolean
  days_ahead: number
  days_from_last: number | null
  gate_horizon: number | null
  no_change: number | null
  trend: number | null
  /** Past error of the no-change forecast: the median of the last points (review P2-3). */
  no_change_error: PastError | null
  trend_error: PastError | null
  reasons: ProgressionReason[]
}

export interface TrendLine {
  start_on: string
  start_value: number
  end_on: string
  end_value: number
}

export interface GoalSchedule {
  days_left: number
  rhythm_days: number
  /** True when too few sessions give the rhythm, so the default is used. */
  rhythm_default: boolean
  sessions_left: number
  change_per_session: number | null
  planned_sessions_left: number | null
  change_per_planned_session: number | null
}

export interface Effectiveness {
  shown: boolean
  evaluated: number
  followed: number
  met_when_followed: number
  start: string | null
  level_start: number | null
  level_now: number | null
  level_change: number | null
  level_change_pct: number | null
  required: number
}

export interface GoalForecast extends GoalComputed {
  goal: Goal
  version: string
  strength_version: string
  reached_late: boolean
  reached_by: MeasuredSet | null
  low_confidence: boolean
  series: SeriesPoint[]
  rep_range: GoalRepRange | null
  target_load_kg: number | null
  required_pace: Pace | null
  observed_pace: Pace | null
  pace_reasons: ProgressionReason[]
  fastest_pace: FastestPace | null
  trend_line: TrendLine | null
  longest_horizon_days: number | null
  forecasts: ForecastAt[]
  gates: Gate[]
  /** The confidence class whose forecasts the gates pool (review P2-5). */
  gate_class: 'normal' | 'low_confidence'
  gate_rules: GateRules
  stagnation: Stagnation
  schedule: GoalSchedule | null
  effectiveness: Effectiveness
  conversion_spread: ConversionSpread | null
  body_mass_kg: number | null
}

export interface ForecastSnapshot {
  id: string
  goal_id: string
  generated_on: string
  created_at: string
  version: string
  snapshot: GoalForecast & { config_hash: string }
}

// V0.5a next workout (rules ast-plan-v4): what to train. The targets come from V0.3.

export type PlanPlace = 'legs_glutes' | 'chest' | 'back' | 'arms_shoulders' | 'free' | 'plan'
export type ProposalStatus = 'proposed' | 'accepted' | 'modified' | 'rejected' | 'superseded'
export type PlanItemOutcome = 'trained' | 'substituted' | 'not_trained'
export type RegenerationReason =
  | 'workouts_changed' | 'gym_changed' | 'size_changed' | 'rules_changed' | 'break_passed' | 'date_changed'
  | 'exercises_merged' | 'profile_changed' | 'plan_changed' | 'module_changed' | 'lighter_week_changed'

/** `load_kg` is null for body weight, or with `needs_own_load` when no load can be given. */
export interface PlannedExercise {
  group: NamedComparisonGroup
  sets: number
  rep_low: number
  rep_high: number
  target_reps: number | null
  /** The aim is above the range until the next load is in reach. */
  above_range?: boolean
  target_rir: number
  load_kg: number | null
  needs_own_load: boolean
  warm_ups: WarmUp[]
}

/** What an exercise has outside a lighter week. */
export interface OrdinaryTarget {
  sets: number
  target_reps: number | null
  target_rir: number
  load_kg: number | null
}

export interface PlanSubstitute extends PlannedExercise {
  other_equipment: boolean
}

export interface PlanItem extends PlannedExercise {
  id: string | null
  /** Null outside a lighter week. */
  ordinary: OrdinaryTarget | null
  place: PlanPlace
  reasons: ProgressionReason[]
  substitutes: PlanSubstitute[]
  replaced: NamedComparisonGroup[]
  avoided: boolean
  outcome: PlanItemOutcome | null
  trained_instead: string | null
  /** Null outside an own plan. */
  plan: ItemPlan | null
}

/** The last session of a similar exercise, as it was recorded. No load is worked out of it. */
export interface SimilarResult {
  group: NamedComparisonGroup
  performed_on: string
  sets: ProgressionSet[]
}

export interface ItemPlan {
  /** What the plan has on this line. It differs from the exercise when something stands in for it. */
  planned_id: string
  planned_name: string
  /** Set when the plan names only a muscle. */
  muscle: PlanMuscle | null
  /** The owner took another exercise for this workout. */
  swapped: boolean
  similar: SimilarResult[]
}

/** The module of an own plan that a proposal was made from. */
export interface ProposalPlan {
  /** Null when the plan was deleted. */
  plan_id: string | null
  plan_name: string
  revision: number
  module: string
  module_name: string | null
  then: string
  then_name: string | null
}

export interface RegionBalance {
  slug: BodyRegion
  weight: number
  weekly_target: number
  weekly_sets: number
  days_since: number | null
  planned_sets: number
}

export interface PlanSize {
  exercises: number
  sets: number
  sessions_per_week: number
  /** Workouts behind the medians; 0 when the defaults apply. */
  workouts: number
  exercises_chosen: boolean
  sets_chosen: boolean
  /** Not chosen for this workout, but set on the page Settings. */
  exercises_from_settings: boolean
  sets_from_settings: boolean
  sets_from_profile: boolean
}

export interface PlanOutcome {
  workout_id: string
  workout_title: string | null
  performed_on: string
  trained: number
  substituted: number
  not_trained: number
  added: string[]
}

/** `id` and `status` are null for a live proposal that is not saved. */
export interface WorkoutProposal {
  id: string | null
  status: ProposalStatus | null
  as_of: string
  version: string
  /** The training profile that made it, which can differ from the one in use. */
  profile: ProfileName
  gym: { id: string; name: string } | null
  size: PlanSize
  items: PlanItem[]
  notes: ProgressionReason[]
  regions: RegionBalance[]
  decision_reason: string | null
  created_at: string | null
  decided_at: string | null
  outcome: PlanOutcome | null
  /** Null for a workout that AST chose. */
  plan: ProposalPlan | null
  /** The shares of a lighter week, in percent. Null outside one. */
  lighter: LighterShares | null
}

/** What a workout keeps in a lighter week, in percent of the ordinary load and number of sets. */
export interface LighterShares {
  load_percent: number
  sets_percent: number
}

/** Up to 7 days that the owner switched on. Both days belong to it. */
export interface LighterWeek {
  id: string
  starts_on: string
  ends_on: string
  state: 'upcoming' | 'current' | 'past'
  /** Completed workouts dated in it. */
  workouts: number
  can_end: boolean
  /** Ending it now leaves today in it, because a workout of today is logged. */
  keeps_today: boolean
}

export interface LighterWeeks extends LighterShares {
  today: string
  /** The newest first. */
  weeks: LighterWeek[]
}

export interface PlanChange {
  exercise_id: string
  exercise_name: string
  change: 'kept' | 'added' | 'removed'
  why: string | null
}

export interface NextWorkoutData {
  proposal: WorkoutProposal
  regenerated: RegenerationReason[]
  changes: PlanChange[]
  /** The training profile in use. */
  profile: ProfileName
  /** The place in the own plan that is on. */
  plan: PlanProgress | null
}

export interface PlanGym {
  id: string
  name: string
  equipment_types: EquipmentType[]
  /** No list saved yet: barbell, dumbbell and body weight are assumed. */
  assumed: boolean
  devices: number
}

/** What is recorded for one condition of the roadmap, and what is missing. */
export interface DataCount {
  key: 'rir_workouts' | 'rir_weeks' | 'readiness_workouts' | 'readiness_with_rir' | 'energy_below_median' | 'energy_above_median'
    | 'proposals_with_outcome' | 'lighter_weeks_or_breaks'
  recorded: number
  needed: number
  missing: number
}

export interface DataProgress {
  counts: DataCount[]
  /** The profile of the counted proposals. */
  proposal_profile: ProfileName
}

// Own training plans (DECISIONS 093).

export type PlanMuscle =
  | 'chest' | 'back' | 'lats' | 'upper_back' | 'shoulders' | 'arms' | 'biceps' | 'triceps' | 'forearms' | 'abdominals'
  | 'obliques' | 'lower_back' | 'traps_neck' | 'legs' | 'quadriceps' | 'hamstrings' | 'glutes' | 'adductors' | 'calves'

/** An exercise or a muscle, never both. What is null is left to AST. */
export interface OwnPlanItemInput {
  exercise_id: string | null
  muscle: PlanMuscle | null
  sets: number | null
  rep_min: number | null
  rep_max: number | null
  target_load_kg: number | null
  /** Only with a target: the day by which it is wanted. */
  target_by: string | null
  start_load_kg: number | null
  /** How the loads are logged. Null: as the exercise is usually logged. */
  loading_convention: LoadingConvention | null
}

export interface OwnPlanItem extends OwnPlanItemInput {
  exercise_name: string | null
}

interface OwnPlanModuleOf<Item> {
  label: string
  name: string | null
  items: Item[]
}

export interface OwnPlanInput {
  name: string
  order: string[]
  modules: OwnPlanModuleOf<OwnPlanItemInput>[]
  /** Where the next workout is in the order. Null goes on where the plan is. */
  next_place: number | null
  /** The hints that were hidden in the form for the plan as it is now saved. */
  /** Hidden in the form. Those of the saved plan are known to the server. */
  hidden_hints: HiddenHint[]
}

export interface OwnPlan {
  id: string
  name: string
  active: boolean
  activated_at: string | null
  created_at: string
  revision: number
  revised_at: string
  order: string[]
  modules: OwnPlanModuleOf<OwnPlanItem>[]
}

export type PlanTargetState = 'no_history' | 'underway' | 'reached' | 'done_before' | 'not_comparable'

export type PlanPaceState = 'faster' | 'about' | 'slower' | 'level_there' | 'date_passed' | 'date_today' | 'too_little_data' | 'not_measurable'

/** The recent pace beside the one that the date of a target asks for. It is no forecast. */
export interface PlanTargetPace {
  state: PlanPaceState
  needed: Pace | null
  recent: Pace | null
  reasons: ProgressionReason[]
  notes: ProgressionReason[]
  /** At least this many more sessions are needed for a comparison. */
  sessions_missing: number | null
  too_rare_days: number | null
}

/** The way to one target load of a plan. It never changes what the next workout has. */
export interface PlanTarget {
  module: string
  line: number
  exercise_id: string
  exercise_name: string
  target_load_kg: number
  loading_convention: LoadingConvention
  /** The target counts from this many repetitions in one set. */
  repetitions: number
  state: PlanTargetState
  group: NamedComparisonGroup | null
  start: MeasuredSet | null
  reached: MeasuredSet | null
  steps: { load_kg: number; done: MeasuredSet | null }[]
  next_load_kg: number | null
  /** The loads of the device end before the target. */
  ends_early: boolean
  proposed_load_kg: number | null
  /** The hardest set that did a step. */
  best: MeasuredSet | null
  /** The next workout is clearly easier than the best result: what is done is not the level of today. */
  now_lower: boolean
  target_by: string | null
  /** Null without a date, and when the target is done. */
  pace: PlanTargetPace | null
  /** The active goal that asks for the same. */
  goal_id: string | null
}

export interface PlanTargets {
  as_of: string
  revision: number
  targets: PlanTarget[]
}

/** What a hint is about: a muscle, or an exercise that a module names. */
export type PlanHintKey =
  | { muscle: PlanMuscle; module: null; exercise_id: null }
  | { muscle: null; module: string; exercise_id: string }

/** A hint that was hidden in the form, with what of the plan it was about then. */
export interface HiddenHint {
  key: PlanHintKey
  subject: string
}

/** Weighted sets in one round of the order. The share is a heuristic and no recommended volume. */
export interface PlanHintShare {
  sets: number
  share: number
}

export interface PlanHintOption {
  kind: 'more_sets' | 'new_line' | 'replace'
  module: string
  /** The line that changes, from 0. Null for a new one. */
  line: number | null
  exercise_name: string | null
  /** The sets that the line has then. Null keeps them. */
  sets: number | null
  new_exercise_id: string | null
  new_exercise_name: string | null
  after: PlanHintShare | null
}

export interface PlanHint {
  key: PlanHintKey
  /** Once hidden, it stays away while this is the same. */
  subject: string
  kind: 'swapped' | 'left_out' | 'few_sets'
  muscle: PlanMuscle | null
  now: PlanHintShare | null
  sets_missing: number | null
  module: string | null
  exercise_name: string | null
  instead_name: string | null
  workouts: string[]
  options: PlanHintOption[]
}

export interface PlanHints {
  revision: number
  /** At most three. */
  hints: PlanHint[]
  hidden: PlanHintKey[]
  /** How many of the hidden ones there would be now. */
  hidden_now: number
  /** Exercises without muscles in the library, which no hint can count. */
  without_muscles: string[]
}

/** A plan as it stands in the form, without what no hint reads. */
export interface PlanHintsInput {
  plan_id: string | null
  order: string[]
  modules: { label: string; items: Pick<OwnPlanItemInput, 'exercise_id' | 'muscle' | 'sets'>[] }[]
  hidden: HiddenHint[]
  /** False: also the hints that were hidden for the saved plan are shown again. */
  keep_hidden: boolean
}

export type PreviewScenario = 'as_aimed' | 'missed_reps' | 'week_off'

/** A plan to go through for 8 weeks. Nothing of it is saved. */
export interface PlanPreviewInput extends Pick<OwnPlanInput, 'order' | 'modules' | 'next_place'> {
  /** The saved plan that this is, or that the form would change. */
  plan_id: string | null
  per_week: number
  scenario: PreviewScenario
}

export interface PreviewItem {
  line: number
  group: NamedComparisonGroup
  sets: number
  rep_low: number
  rep_high: number
  target_reps: number | null
  above_range: boolean
  target_rir: number
  load_kg: number | null
  needs_own_load: boolean
  /** Beside the last ordinary workout of this line. */
  change: 'harder' | 'easier' | null
  /** The scenario leaves out repetitions in the last set. */
  missed: boolean
}

export interface PreviewWorkout {
  number: number
  week: number
  day: number
  module: string
  module_name: string | null
  lighter: boolean
  items: PreviewItem[]
}

export interface PreviewTarget {
  module: string
  line: number
  exercise_name: string
  target_load_kg: number
  loading_convention: LoadingConvention
  repetitions: number
  result: 'in_preview' | 'done_already' | 'not_in_preview' | 'not_comparable'
  workout: number | null
  week: number | null
}

export interface PlanPreview {
  version: string
  plan_name: string | null
  gym: { id: string; name: string } | null
  per_week: number
  scenario: PreviewScenario
  weeks: number
  missed_reps: number
  workouts: PreviewWorkout[]
  missing: { exercise_name: string; modules: string[]; reason: ProgressionReason | null }[]
  empty: { module: string; reason: ProgressionReason }[]
  targets: PreviewTarget[]
}

export interface PlanTextIssue {
  code: string
  severity: 'error' | 'note'
  message: string
  line: number | null
  token: string
}

export interface PlanTextLine extends OwnPlanItem {
  line: number
  written: string
  name: string
  match: 'personal_alias' | 'catalog' | 'uncertain' | 'unrecognized' | 'muscle'
  candidates: { id: string; name: string; status: 'active' | 'pending' }[]
}

export interface PlanTextRead {
  name: string | null
  order: string[]
  modules: (OwnPlanModuleOf<PlanTextLine> & { line: number })[]
  issues: PlanTextIssue[]
  ready: boolean
}

/** What a workout was in a plan. */
export interface CountedWorkout {
  workout_id: string
  workout_title: string | null
  performed_on: string
  verdict: 'counted' | 'outside' | 'unclear'
  decided_by: 'content' | 'proposal' | 'owner'
  /** The module it counts as, or the closest one when it does not count. */
  module: string | null
  module_name: string | null
  choices: string[]
  trained: number
  lines: number
  missing: { exercise_name: string | null; muscle: PlanMuscle | null }[]
  revision: number
}

export interface PlanProgress {
  plan_id: string
  plan_name: string
  revision: number
  order: string[]
  next_place: number
  next: string
  next_name: string | null
  last: CountedWorkout | null
  skipped: { label: string; name: string | null; last_done: string | null }[]
  question: CountedWorkout | null
  not_counted: CountedWorkout | null
  modules: { label: string; name: string | null; last_done: string | null; then: string; in_order: boolean }[]
}
