import { Plus, Search, Trash2 } from 'lucide-react'
import { useId, useMemo, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { write } from './api'
import { EquipmentDialog } from './equipment'
import { NARROW, useAction, useResource, useUnsavedEntries } from './hooks'
import { labels, messages } from './messages'
import { links, navigate } from './navigation'
import { QuickEntry } from './quick-entry'
import type { Equipment, Exercise, Readiness, Workout, WorkoutStatus } from './types'
import { Feedback, Options, PageHeader, ResourceFeedback } from './ui'
import { createDraft, emptySet, hasChanges, newExercise, withEquipment, workoutInput } from './workout-draft'
import type { ExerciseDraft, SetDraft } from './workout-draft'
import { saveTarget, saveWorkout } from './workout-save'
import { matchingEntries } from './workout-store'
import type { CatalogEntry } from './workout-store'

const copy = messages.workout
const equipmentCopy = messages.equipmentPage

/** `offline` lists the exercises kept on the device. They are used only when the server does not answer. */
export function ExercisePicker({ onPick, offline = [], enterPicks = false }: {
  onPick: (exercise: CatalogEntry, typedName: string) => void
  offline?: CatalogEntry[]
  /** Enter takes the first result on the screen. */
  enterPicks?: boolean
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
          <input type="search" value={query} placeholder={copy.searchPlaceholder} disabled={action.pending}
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
              {!kept && !hasExactMatch && (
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

function SetEditor({
  set, index, convention, onChange, onRemove,
}: {
  set: SetDraft
  index: number
  convention: ExerciseDraft['loading_convention']
  onChange: (set: SetDraft) => void
  onRemove: () => void
}) {
  const bodyweight = convention === 'bodyweight'
  const rirHintId = useId()
  return (
    <fieldset className="set-editor">
      <legend>{copy.set(index + 1)}</legend>
      <div className="set-metrics">
        <label>{copy.weight}
          <input type="number" step="any" min="0" inputMode="decimal" disabled={bodyweight}
            value={bodyweight ? '' : set.weight_kg}
            required={!bodyweight && convention !== 'unknown' && set.status !== 'planned'}
            onChange={(event) => onChange({ ...set, weight_kg: event.currentTarget.value })} />
        </label>
        <label>{copy.repetitions}
          <input type="number" step="1" min={set.status === 'completed' ? 1 : 0} inputMode="numeric"
            value={set.repetitions} required={set.status === 'completed'}
            onChange={(event) => onChange({ ...set, repetitions: event.currentTarget.value })} />
        </label>
        <label>{copy.rir}
          <input type="number" step="0.5" min="0" max="10" inputMode="decimal" value={set.rir}
            aria-describedby={rirHintId} onChange={(event) => onChange({ ...set, rir: event.currentTarget.value })} />
        </label>
        <span id={rirHintId} className="sr-only">{copy.effort}</span>
        <button type="button" className="icon-button" aria-label={copy.removeSet} onClick={onRemove}>
          <Trash2 size={17} aria-hidden="true" />
        </button>
      </div>
      <div className="set-classification">
        <label>{copy.setType}
          <select value={set.set_type} onChange={(event) => onChange({ ...set, set_type: event.currentTarget.value as SetDraft['set_type'] })}>
            <Options labels={labels.setType} />
          </select>
        </label>
        <label>{copy.setStatus}
          <select value={set.status} onChange={(event) => onChange({ ...set, status: event.currentTarget.value as SetDraft['status'] })}>
            <Options labels={labels.setStatus} />
          </select>
        </label>
      </div>
      <details className="editor-details">
        <summary>{copy.setDetails}</summary>
        <div className="field-grid">
          <label>{copy.failure}
            <select value={set.muscular_failure === null ? '' : String(set.muscular_failure)} onChange={(event) => {
              const value = event.currentTarget.value
              onChange({ ...set, muscular_failure: value === '' ? null : value === 'true' })
            }}>
              <option value="">{messages.unknown}</option>
              <option value="true">{copy.yes}</option>
              <option value="false">{copy.no}</option>
            </select>
          </label>
          <label>{copy.setNotes}
            <input value={set.notes ?? ''} onChange={(event) => onChange({ ...set, notes: event.currentTarget.value })} />
          </label>
        </div>
      </details>
    </fieldset>
  )
}

function ExerciseEditor({
  exercise, equipment, focusEntry, onChange, onRemove, onAddEquipment, onWaiting,
}: {
  exercise: ExerciseDraft
  focusEntry: boolean
  onWaiting: (waiting: boolean) => void
  equipment: Equipment[]
  onChange: (exercise: ExerciseDraft) => void
  onRemove: () => void
  onAddEquipment: () => void
}) {
  const savedEquipment = exercise.equipment_id && !equipment.some((item) => item.id === exercise.equipment_id)
  const discomfortHintId = useId()
  return (
    <section className="panel exercise-editor">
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
      <div className="equipment-picker">
        <label>{messages.equipment}
          <select value={exercise.equipment_id ?? ''} onChange={(event) =>
            onChange(withEquipment(exercise, equipment.find((item) => item.id === event.currentTarget.value) ?? null))}>
            <option value="">{copy.noEquipment}</option>
            {savedEquipment && <option value={exercise.equipment_id!}>{copy.previousEquipment(exercise.equipment_name ?? messages.unknown)}</option>}
            {equipment.map((item) => <option key={item.id} value={item.id}>{item.name}{item.gym_name ? ` · ${item.gym_name}` : ''}</option>)}
          </select>
        </label>
        <button type="button" className="button secondary" onClick={onAddEquipment}><Plus size={17} aria-hidden="true" />{equipmentCopy.add}</button>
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
      <div className="sets">
        {exercise.sets.map((set, index) => (
          <SetEditor key={set.key} set={set} index={index} convention={exercise.loading_convention}
            onChange={(updated) => onChange({ ...exercise, sets: exercise.sets.map((row) => row.key === set.key ? updated : row) })}
            onRemove={() => onChange({ ...exercise, sets: exercise.sets.filter((row) => row.key !== set.key) })} />
        ))}
      </div>
      <button type="button" className="button secondary" onClick={() => onChange({ ...exercise, sets: [...exercise.sets, emptySet()] })}>
        <Plus size={17} aria-hidden="true" />{copy.addSet}
      </button>
      <QuickEntry convention={exercise.loading_convention} autoFocus={focusEntry} onWaiting={onWaiting}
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
  const [addingEquipment, setAddingEquipment] = useState<string | null>(null)
  const equipment = useResource<Equipment[]>('/equipment')
  const action = useAction()
  const completed = workout?.status === 'completed'
  const [target] = useState(() => saveTarget(workout))
  const changed = useMemo(() => hasChanges(draft, initial), [draft, initial])
  useUnsavedEntries(changed || waiting.length > 0)

  function updateExercise(key: string, handler: (exercise: ExerciseDraft) => ExerciseDraft) {
    setDraft((current) => ({ ...current, exercises: current.exercises.map((exercise) => exercise.key === key ? handler(exercise) : exercise) }))
  }

  function addExercise(exercise: CatalogEntry, name: string) {
    const entry = newExercise(exercise, name)
    // On a phone the focus would open the keyboard over the exercise.
    setPicked(window.matchMedia(NARROW).matches ? null : entry.key)
    setDraft((current) => ({ ...current, exercises: [...current.exercises, entry] }))
  }

  function removeExercise(key: string) {
    setWaiting((current) => current.filter((item) => item !== key))
    setDraft((current) => ({ ...current, exercises: current.exercises.filter((row) => row.key !== key) }))
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const submitter = (event.nativeEvent as SubmitEvent).submitter
    const status: WorkoutStatus = completed || submitter?.getAttribute('value') === 'completed' ? 'completed' : 'draft'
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
      <PageHeader title={workout ? messages.editWorkout : messages.startWorkout}>
        {workout && <span className={`status-pill ${workout.status}`}>{labels.workoutStatus[workout.status]}</span>}
        <a className="button secondary" href={links.history}>{messages.backToHistory}</a>
      </PageHeader>
      <form className="workout-form" onSubmit={save} onKeyDown={keyDown}>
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
            </div>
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
            <ExerciseEditor key={exercise.key} exercise={exercise} equipment={equipment.data ?? []} focusEntry={exercise.key === picked}
              onChange={(updated) => updateExercise(exercise.key, () => updated)}
              onRemove={() => removeExercise(exercise.key)}
              onWaiting={(value) => setWaiting((current) => value ? [...current, exercise.key] : current.filter((key) => key !== exercise.key))}
              onAddEquipment={() => setAddingEquipment(exercise.key)} />
          ))}
          {/* Below the exercises, where the next one is added. */}
          <section className="panel editor-section">
            <h2>{draft.exercises.length ? copy.nextExercise : copy.exercises}</h2>
            <ExercisePicker enterPicks onPick={addExercise} />
            {draft.exercises.length === 0 && <p className="muted empty-copy">{copy.empty}</p>}
          </section>
        </fieldset>
        <Feedback text={action.error} error />
        <div className="workout-save actions end">
          {!completed && <button className="button secondary" value="draft" type="submit" disabled={action.pending}>{messages.saveDraft}</button>}
          <button className="button primary" value="completed" type="submit" disabled={action.pending}>
            {action.pending ? messages.saving : completed ? messages.saveChanges : messages.finishWorkout}
          </button>
        </div>
      </form>
      {addingEquipment && <EquipmentDialog onClose={() => setAddingEquipment(null)} onSave={(item) => {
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
