import { Plus, Search, Trash2 } from 'lucide-react'
import { useId, useMemo, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent, Ref } from 'react'
import { write } from './api'
import { groupNote, historyBeside } from './comparison-groups'
import type { GroupNote } from './comparison-groups'
import { EquipmentDialog } from './equipment'
import { formatDate } from './dates'
import { atGym, gymsOf, loadingDifference, savedGym, usedAt } from './gym-equipment'
import type { GymOption, UsedEquipment } from './gym-equipment'
import { ComparisonNote, EquipmentOffer, EquipmentOptions, EquipmentQuestion } from './gym-fields'
import { NARROW, useAction, useResource, useUnsavedEntries } from './hooks'
import { labels, messages } from './messages'
import { links, navigate } from './navigation'
import { QuickEntry } from './quick-entry'
import { SetRows } from './set-rows'
import type { Equipment, EquipmentHistory, Exercise, Readiness, Workout, WorkoutStatus } from './types'
import { Feedback, Options, PageHeader, ResourceFeedback } from './ui'
import { createDraft, hasChanges, newExercise, withEquipment, workoutInput } from './workout-draft'
import type { ExerciseDraft } from './workout-draft'
import { saveTarget, saveWorkout } from './workout-save'
import { matchingEntries } from './workout-store'
import type { CatalogEntry } from './workout-store'

const copy = messages.workout
const equipmentCopy = messages.equipmentPage
const gymCopy = messages.gym
/** The question names the likely equipment; the list has everything. */
const SHOWN_ANSWERS = 4
const noHistory: EquipmentHistory = { groups: [], suggestions: [] }

/** Several pieces of equipment were used at the gym, and nobody has said which one it was. */
const isAsking = (exercise: ExerciseDraft, used: UsedEquipment[]) => exercise.equipmentChoice === 'open' && used.length > 1

/** `offline` lists the exercises kept on the device. They are used only when the server does not answer. */
export function ExercisePicker({ onPick, offline = [], enterPicks = false, catalogOnly = false, field }: {
  onPick: (exercise: CatalogEntry, typedName: string) => void
  field?: Ref<HTMLInputElement>
  offline?: CatalogEntry[]
  /** Enter takes the first result on the screen. */
  enterPicks?: boolean
  /** Offers no new name for the catalog. */
  catalogOnly?: boolean
}) {
  const [query, setQuery] = useState('')
  const hintId = useId()
  const name = query.trim()
  const search = useResource<Exercise[]>(name ? `/exercises?q=${encodeURIComponent(name)}&limit=12` : null, 150)
  const action = useAction()
  const kept = search.error !== null && offline.length > 0
  const results: CatalogEntry[] | null = kept ? matchingEntries(offline, name) : search.data
  const first = enterPicks ? results?.[0] : undefined
  const hasExactMatch = search.data?.some((exercise) =>
    [exercise.canonical_name, ...exercise.aliases.map((alias) => alias.name)]
      .some((value) => value.toLocaleLowerCase() === name.toLocaleLowerCase()))

  function choose(exercise: CatalogEntry) {
    onPick(exercise, name)
    setQuery('')
  }

  return (
    <div className="exercise-picker">
      <label>{copy.search}
        <span className="search-field">
          <Search size={18} aria-hidden="true" />
          <input ref={field} type="search" value={query} placeholder={copy.searchPlaceholder} disabled={action.pending}
            aria-describedby={first ? hintId : undefined}
            onChange={(event) => setQuery(event.currentTarget.value)}
            onKeyDown={(event) => {
              if (event.key !== 'Enter') return
              event.preventDefault()
              if (first && !action.pending) choose(first)
            }} />
        </span>
      </label>
      {name && (
        <>
          {kept ? <p className="hint" role="status">{messages.train.offlineCatalog}</p> : <ResourceFeedback {...search} />}
          {results && (
            <div className="search-results">
              {first && <p id={hintId} className="hint">{copy.enterPicks}</p>}
              {results.length === 0 ? <p className="muted">{copy.noMatches}</p> : (
                <ul aria-label={copy.searchResults} className={first ? 'enter-picks' : undefined}>
                  {results.map((exercise) => (
                    <li key={exercise.id}>
                      <button type="button" className="search-result" aria-label={exercise.canonical_name}
                        disabled={action.pending} onClick={() => choose(exercise)}>
                        <strong>{exercise.canonical_name}</strong>
                        <span className="muted">{exercise.status === 'pending' ? copy.pending : labels.equipmentType[exercise.equipment_type]}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              {!kept && !catalogOnly && !hasExactMatch && (
                <button type="button" className="button secondary" disabled={action.pending}
                  onClick={() => void action.run(() => write<Exercise>('/exercise-requests', 'POST', { name }), choose)}>
                  <Plus size={17} aria-hidden="true" />{copy.request(name)}
                </button>
              )}
            </div>
          )}
          <Feedback text={action.error} error />
        </>
      )}
    </div>
  )
}

function ExerciseEditor({
  exercise, equipment, gym, used, fillsIn, note, focusEntry, onChange, onRemove, onAddEquipment, onWaiting, onDone,
}: {
  exercise: ExerciseDraft
  gym: GymOption | null
  /** What was used for this exercise at the gym, the last used first. */
  used: UsedEquipment[]
  /** The only equipment used there could be filled in without a change of the comparison group. */
  fillsIn: boolean
  /** What the chosen equipment means for the comparison group. */
  note: GroupNote | null
  focusEntry: boolean
  onWaiting: (waiting: boolean) => void
  /** The last set is entered: on to the next exercise. */
  onDone: () => void
  equipment: Equipment[]
  onChange: (exercise: ExerciseDraft) => void
  onRemove: () => void
  onAddEquipment: () => void
}) {
  const savedEquipment = exercise.equipment_id && !equipment.some((item) => item.id === exercise.equipment_id)
  const discomfortHintId = useId()
  const equipmentHintId = useId()
  const noteId = useId()
  const section = useRef<HTMLElement>(null)
  const chosen = equipment.find((item) => item.id === exercise.equipment_id)
  const asking = gym !== null && isAsking(exercise, used)
  const offer = gym !== null && exercise.equipmentChoice === 'open' && used.length === 1 ? used[0] : null
  const difference = chosen && loadingDifference(exercise, chosen)
  const hint = difference ? gymCopy.loadsDiffer(difference.equipment, difference.entered)
    : gym === null || asking || offer ? null
      : exercise.equipmentChoice === 'suggested' ? gymCopy.onlyOne(gym.name)
        : exercise.equipmentChoice === 'open' ? gymCopy.neverUsed(gym.name)
          : chosen?.gym_name && chosen.gym_id !== gym.id ? gymCopy.elsewhere(chosen.gym_name, gym.name) : null

  function answer(id: string | null) {
    onChange(withEquipment(exercise, equipment.find((item) => item.id === id) ?? null))
    // The buttons go, and the sets come next. A phone would open its keyboard over the exercise.
    const next = exercise.sets.length || window.matchMedia(NARROW).matches ? '.equipment-picker select' : '.quick-entry textarea'
    section.current?.querySelector<HTMLElement>(next)?.focus()
  }

  return (
    <section className="panel exercise-editor" ref={section}>
      <header className="panel-heading">
        <div>
          <h3>{exercise.exercise_name}</h3>
          {exercise.original_name && exercise.original_name !== exercise.exercise_name && (
            <p className="muted">{copy.originalName(exercise.original_name)}</p>
          )}
        </div>
        <button type="button" className="icon-button" aria-label={copy.removeExercise} onClick={onRemove}>
          <Trash2 size={19} aria-hidden="true" />
        </button>
      </header>
      <div className="exercise-head">
        <div className="equipment-picker">
          <label>{messages.equipment}
            <select value={exercise.equipment_id ?? ''} aria-describedby={`${hint ? `${equipmentHintId} ` : ''}${noteId}`} onChange={(event) =>
              onChange(withEquipment(exercise, equipment.find((item) => item.id === event.currentTarget.value) ?? null))}>
              <option value="">{copy.noEquipment}</option>
              {savedEquipment && <option value={exercise.equipment_id!}>{copy.previousEquipment(exercise.equipment_name ?? messages.unknown)}</option>}
              <EquipmentOptions equipment={equipment} gym={gym} />
            </select>
          </label>
          <button type="button" className="button secondary" onClick={onAddEquipment}><Plus size={17} aria-hidden="true" />{equipmentCopy.add}</button>
          {asking && (
            <EquipmentQuestion question={gymCopy.question(gym.name)} autoFocus={focusEntry} onAnswer={answer}
              options={used.slice(0, SHOWN_ANSWERS).map(({ equipment: item, last_used_on }) => ({
                id: item.id,
                text: gymCopy.lastUsed(item.name, formatDate(last_used_on), loadingDifference(exercise, item)?.equipment),
              }))} />
          )}
          {offer && (
            <EquipmentOffer name={offer.equipment.name} date={formatDate(offer.last_used_on)} moves={!fillsIn}
              onUse={() => answer(offer.equipment.id)} />
          )}
          {hint && (
            <p id={equipmentHintId} className="hint equipment-hint">
              {exercise.equipmentChoice === 'suggested' && <span className="match-pill catalog">{gymCopy.suggested}</span>} {hint}
            </p>
          )}
          <ComparisonNote id={noteId} note={asking ? null : note} />
        </div>
        <div className="exercise-discomfort">
          <label>{copy.exerciseDiscomfort}
            <input type="number" min="0" max="5" step="1" inputMode="numeric" value={exercise.discomfort ?? ''}
              aria-describedby={discomfortHintId}
              onChange={(event) => onChange({
                ...exercise, discomfort: event.currentTarget.value === '' ? null : event.currentTarget.valueAsNumber,
              })} />
          </label>
          <p id={discomfortHintId} className="hint">{copy.exerciseDiscomfortHint}</p>
        </div>
      </div>
      <details className="editor-details">
        <summary>{copy.loadingDetails}
          {exercise.loading_convention !== 'unknown' && <span className="summary-value"> · {labels.convention[exercise.loading_convention]}</span>}
        </summary>
        <div className="field-grid">
          <label>{equipmentCopy.convention}
            <select value={exercise.loading_convention} onChange={(event) => onChange({ ...exercise, loading_convention: event.currentTarget.value as ExerciseDraft['loading_convention'] })}>
              <Options labels={labels.convention} />
            </select>
          </label>
          <label>{equipmentCopy.execution}
            <select value={exercise.execution} onChange={(event) => onChange({ ...exercise, execution: event.currentTarget.value as ExerciseDraft['execution'] })}>
              <Options labels={labels.execution} />
            </select>
          </label>
          <label className="full-width">{copy.exerciseNotes}
            <textarea rows={2} value={exercise.notes ?? ''} onChange={(event) => onChange({ ...exercise, notes: event.currentTarget.value })} />
          </label>
        </div>
      </details>
      <SetRows sets={exercise.sets} convention={exercise.loading_convention} onDone={onDone}
        onChange={(sets) => onChange({ ...exercise, sets })} />
      <QuickEntry convention={exercise.loading_convention} autoFocus={focusEntry && !asking} onWaiting={onWaiting}
        onAdd={(sets) => onChange({ ...exercise, sets: [...exercise.sets, ...sets] })} />
    </section>
  )
}

const readinessFields: { key: keyof Readiness; label: string; min: number; max: number; step: number | 'any' }[] = [
  { key: 'sleep_hours', label: copy.sleep, min: 0, max: 24, step: 'any' },
  { key: 'energy', label: copy.energy, min: 1, max: 5, step: 1 },
  { key: 'mood', label: copy.mood, min: 1, max: 5, step: 1 },
  { key: 'soreness', label: copy.soreness, min: 1, max: 5, step: 1 },
  { key: 'discomfort', label: copy.discomfort, min: 0, max: 5, step: 1 },
]

function WorkoutEditor({ workout, notify }: { workout?: Workout; notify: (message: string) => void }) {
  const [initial] = useState(() => createDraft(workout))
  const [draft, setDraft] = useState(initial)
  // The exercise just picked: its quick entry takes the focus, so that the sets can be typed at once.
  const [picked, setPicked] = useState<string | null>(null)
  const [waiting, setWaiting] = useState<string[]>([])
  const search = useRef<HTMLInputElement>(null)
  const [addingEquipment, setAddingEquipment] = useState<string | null>(null)
  const equipment = useResource<Equipment[]>('/equipment')
  const pastUse = useResource<EquipmentHistory>('/equipment/history')
  // The last list stays while it is read again after new equipment, and with it the gym and its questions.
  const devices = equipment.latest ?? []
  const history = useMemo(() => pastUse.data ? historyBeside(pastUse.data, workout) : noHistory, [pastUse.data, workout])
  const gyms = gymsOf(devices)
  // Undefined until the user chooses: a saved workout then shows the gym of its equipment. That gym
  // suggests and asks too, but only a gym chosen here makes an answer necessary (DECISIONS 088).
  const [chosenGym, setChosenGym] = useState<string | null>()
  const gymId = chosenGym === undefined ? savedGym(initial.exercises, devices) : chosenGym
  const gym = (pastUse.data && gyms.find((item) => item.id === gymId)) ?? null
  const gymHintId = useId()
  const form = useRef<HTMLFormElement>(null)
  const [stopped, setStopped] = useState(false)
  const usedHere = (exercise: ExerciseDraft) => usedAt(exercise, gym?.id ?? null, history.suggestions, devices)
  const unanswered = chosenGym ? draft.exercises.find((exercise) => isAsking(exercise, usedHere(exercise))) : undefined
  const action = useAction()
  const completed = workout?.status === 'completed'
  const [target] = useState(() => saveTarget(workout))
  const changed = useMemo(() => hasChanges(draft, initial), [draft, initial])
  useUnsavedEntries(changed || waiting.length > 0)

  function updateExercise(key: string, handler: (exercise: ExerciseDraft) => ExerciseDraft) {
    setDraft((current) => ({ ...current, exercises: current.exercises.map((exercise) => exercise.key === key ? handler(exercise) : exercise) }))
  }

  function chooseGym(id: string | null) {
    setChosenGym(id)
    setDraft((current) => ({ ...current, exercises: current.exercises.map((exercise) => atGym(exercise, id, history, devices)) }))
  }

  function addExercise(exercise: CatalogEntry, name: string) {
    const entry = atGym(newExercise(exercise, name), gym?.id ?? null, history, devices)
    // On a phone the focus would open the keyboard over the exercise.
    setPicked(window.matchMedia(NARROW).matches ? null : entry.key)
    setDraft((current) => ({ ...current, exercises: [...current.exercises, entry] }))
  }

  function removeExercise(key: string) {
    setWaiting((current) => current.filter((item) => item !== key))
    setDraft((current) => ({ ...current, exercises: current.exercises.filter((row) => row.key !== key) }))
    // The button that was pressed goes with the exercise.
    if (!window.matchMedia(NARROW).matches) search.current?.focus()
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const submitter = (event.nativeEvent as SubmitEvent).submitter
    const status: WorkoutStatus = completed || submitter?.getAttribute('value') === 'completed' ? 'completed' : 'draft'
    // Finished without the answer, the results would silently go to the group without equipment.
    if (status === 'completed' && unanswered) {
      setStopped(true)
      form.current?.querySelector<HTMLElement>('.equipment-question.unanswered button')?.focus()
      return
    }
    setStopped(false)
    const payload = workoutInput(draft, status)
    void action.run(
      () => saveWorkout(target, payload),
      (saved) => {
        notify(copy.saved(saved.title))
        // A workout that has just been completed shows what it changed.
        navigate(status === 'completed' && !completed ? links.historySaved([saved.id]) : links.history)
      },
    )
  }

  // The browser would press the first button: a draft in the middle of an entry, and the form is gone.
  function keyDown(event: KeyboardEvent) {
    if (event.key === 'Enter' && event.target instanceof HTMLInputElement) event.preventDefault()
  }

  return (
    <>
      <PageHeader title={workout ? messages.editWorkout : messages.enterWorkout}>
        {workout && <span className={`status-pill ${workout.status}`}>{labels.workoutStatus[workout.status]}</span>}
        <a className="button secondary" href={links.history}>{messages.backToHistory}</a>
      </PageHeader>
      <form ref={form} className="workout-form" onSubmit={save} onKeyDown={keyDown}>
        <fieldset className="workout-fields" disabled={action.pending}>
          <section className="panel editor-section">
            <h2>{copy.overview}</h2>
            <div className="field-grid">
              <label>{copy.name}
                <input required value={draft.title} onChange={(event) => setDraft({ ...draft, title: event.currentTarget.value })} />
              </label>
              <label>{copy.date}
                <input type="date" required value={draft.performed_on} onChange={(event) => setDraft({ ...draft, performed_on: event.currentTarget.value })} />
              </label>
              {gyms.length > 0 && (
                <div className="gym-field">
                  <label>{gymCopy.label}
                    <select value={gym?.id ?? ''} aria-describedby={gymHintId} disabled={!pastUse.data}
                      onChange={(event) => chooseGym(event.currentTarget.value || null)}>
                      <option value="">{gymCopy.none}</option>
                      {gyms.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                    </select>
                  </label>
                  <p id={gymHintId} className="hint">{gym && chosenGym === undefined ? gymCopy.savedHint : gymCopy.formHint}</p>
                </div>
              )}
            </div>
            {pastUse.error !== null && <ResourceFeedback {...pastUse} />}
            <details className="editor-details readiness-section">
              <summary>{copy.readiness}</summary>
              <div className="field-grid">
                {readinessFields.map(({ key, label, min, max, step }) => (
                  <label key={key}>{label}
                    <input type="number" min={min} max={max} step={step} inputMode={step === 1 ? 'numeric' : 'decimal'}
                      value={draft.readiness[key] ?? ''}
                      onChange={(event) => setDraft({ ...draft, readiness: {
                        ...draft.readiness, [key]: event.currentTarget.value === '' ? null : event.currentTarget.valueAsNumber,
                      } })} />
                  </label>
                ))}
                <label className="full-width">{copy.notes}
                  <textarea rows={3} value={draft.notes ?? ''} onChange={(event) => setDraft({ ...draft, notes: event.currentTarget.value })} />
                </label>
              </div>
            </details>
          </section>
          {draft.exercises.length > 0 && <ResourceFeedback {...equipment} />}
          {draft.exercises.map((exercise) => (
            <ExerciseEditor key={exercise.key} exercise={exercise} equipment={devices} gym={gym} used={usedHere(exercise)}
              fillsIn={atGym(exercise, gym?.id ?? null, history, devices).equipment_id !== null}
              note={groupNote(history, exercise)} focusEntry={exercise.key === picked}
              onChange={(updated) => updateExercise(exercise.key, () => updated)}
              onRemove={() => removeExercise(exercise.key)}
              onWaiting={(value) => setWaiting((current) => value ? [...current, exercise.key] : current.filter((key) => key !== exercise.key))}
              onDone={() => search.current?.focus()}
              onAddEquipment={() => setAddingEquipment(exercise.key)} />
          ))}
          {/* Below the exercises, where the next one is added. */}
          <section className="panel editor-section">
            <h2>{draft.exercises.length ? copy.nextExercise : copy.exercises}</h2>
            <ExercisePicker enterPicks field={search} onPick={addExercise} />
            {draft.exercises.length === 0 && <p className="muted empty-copy">{copy.empty}</p>}
          </section>
        </fieldset>
        <Feedback text={stopped && unanswered ? gymCopy.answerFirst(unanswered.exercise_name) : action.error} error />
        <div className="workout-save actions end">
          {!completed && <button className="button secondary" value="draft" type="submit" disabled={action.pending}>{messages.saveDraft}</button>}
          <button className="button primary" value="completed" type="submit" disabled={action.pending}>
            {action.pending ? messages.saving : completed ? messages.saveChanges : messages.finishWorkout}
          </button>
        </div>
      </form>
      {addingEquipment && <EquipmentDialog gym={gym?.name} onClose={() => setAddingEquipment(null)} onSave={(item) => {
        updateExercise(addingEquipment, (exercise) => withEquipment(exercise, item))
        notify(equipmentCopy.saved(item.name))
        setAddingEquipment(null)
        equipment.refresh()
      }} />}
    </>
  )
}

export function WorkoutPage({ id, notify }: { id?: string; notify: (message: string) => void }) {
  const workout = useResource<Workout>(id ? `/workouts/${encodeURIComponent(id)}` : null)
  if (!id || workout.data) return <WorkoutEditor key={id ?? 'new'} workout={workout.data ?? undefined} notify={notify} />
  return (
    <>
      <PageHeader title={messages.editWorkout}><a className="button secondary" href={links.history}>{messages.backToHistory}</a></PageHeader>
      <ResourceFeedback {...workout} />
    </>
  )
}
