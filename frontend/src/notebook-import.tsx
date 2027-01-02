import { Search, Upload } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import { write } from './api'
import { dateKey, formatDate } from './dates'
import { groupNote } from './comparison-groups'
import { gymsOf } from './gym-equipment'
import type { GymOption } from './gym-equipment'
import { ComparisonNote, EquipmentOffer, EquipmentOptions, EquipmentQuestion } from './gym-fields'
import { NARROW, useAction, useMediaQuery, usePreview, useResource, useUnsavedEntries } from './hooks'
import { labels, messages } from './messages'
import { links, navigate } from './navigation'
import { issueText } from './notation-format'
import { CardioCard } from './notebook-cardio'
import {
  NEW_EXERCISE, chooseEquipment, chooseGym, chooseName, chooseWorkout, chooseWorkoutGym, exerciseText, groupKey, groupValues, inputStatus,
  nameValue, noChoices, readinessText, rememberName, requestBody, setText, statusLines, withoutTicks,
} from './notebook-format'
import type { NotebookChoices } from './notebook-format'
import type {
  Equipment, EquipmentHistory, Exercise, Execution, LoadingConvention, NotationIssue, NotebookEquipmentGroup, NotebookImportResult,
  NotebookName, NotebookPreview, NotebookWorkoutPreview,
} from './types'
import { Feedback, Options, PageHeader, ResourceFeedback } from './ui'
import { isUnanswered } from './workout-save'

const copy = messages.notebook
const gymCopy = messages.gym
/** Whole notebooks are imported too; the results of the last workouts are enough then. */
const SHOWN_RESULTS = 3
/** The question names the likely equipment; the list has everything. */
const SHOWN_ANSWERS = 4

function Issues({ issues }: { issues: NotationIssue[] }) {
  if (!issues.length) return null
  return (
    <ul className="notation-issues">
      {issues.map((issue, index) => (
        <li key={`${issue.line}-${issue.column}-${issue.code}-${index}`} className={issue.severity}>{issueText(issue)}</li>
      ))}
    </ul>
  )
}

/** Catalog search for one name. Picking an exercise only chooses it; nothing is created. */
function NameSearch({ name, onPick }: { name: NotebookName; onPick: (exercise: Exercise) => void }) {
  const [query, setQuery] = useState('')
  const term = query.trim()
  const search = useResource<Exercise[]>(term ? `/exercises?q=${encodeURIComponent(term)}&limit=8` : null, 150)
  return (
    <div className="notebook-search">
      <span className="search-field">
        <Search size={17} aria-hidden="true" />
        <input type="search" value={query} aria-label={copy.searchFor(name.name)} placeholder={messages.workout.searchPlaceholder}
          onChange={(event) => setQuery(event.currentTarget.value)}
          onKeyDown={(event) => { if (event.key === 'Enter') event.preventDefault() }} />
      </span>
      {term && search.data && (search.data.length === 0 ? <p className="muted">{messages.workout.noMatches}</p> : (
        <ul className="search-results" aria-label={copy.searchResults(name.name)}>
          {search.data.map((exercise) => (
            <li key={exercise.id}>
              <button type="button" className="search-result" onClick={() => { onPick(exercise); setQuery('') }}>
                <strong>{exercise.canonical_name}</strong>
                {exercise.status === 'pending' && <span className="muted">{messages.workout.pending}</span>}
              </button>
            </li>
          ))}
        </ul>
      ))}
    </div>
  )
}

function NameRow({ name, choices, picked, onChange, onPick }: {
  name: NotebookName
  choices: NotebookChoices
  picked: Record<string, string>
  onChange: (choices: NotebookChoices) => void
  onPick: (exercise: Exercise) => void
}) {
  const choice = choices.names[name.key]
  const value = nameValue(choice)
  const matched = name.matched_exercise_id !== null
  const options = new Map<string, string>()
  for (const candidate of name.candidates) options.set(candidate.id, copy.candidate(candidate.name, candidate.status === 'pending'))
  if (choice?.exercise_id && !options.has(choice.exercise_id) && choice.exercise_id !== name.matched_exercise_id) {
    options.set(choice.exercise_id, picked[choice.exercise_id] ?? name.exercise_name ?? choice.exercise_id)
  }
  return (
    <li className={`notebook-name ${name.resolved ? '' : 'unresolved'}`}>
      <div className="notebook-name-heading">
        <strong>{name.name}</strong>
        <span className={`match-pill ${name.match}`}>{copy.match[name.match]}</span>
        <span className="muted">{copy.occurrences(name.exercises)}</span>
      </div>
      {!matched && name.candidates.length > 0 && (
        <div className="actions">
          {name.candidates.map((candidate) => (
            <button key={candidate.id} type="button" className="button secondary small" aria-pressed={value === candidate.id}
              aria-label={copy.pick(candidate.name, name.name)}
              onClick={() => onChange(chooseName(choices, name, candidate.id))}>{candidate.name}</button>
          ))}
        </div>
      )}
      <label>{copy.columns.exercise}
        <select value={value} aria-label={copy.exerciseFor(name.name)}
          onChange={(event) => onChange(chooseName(choices, name, event.currentTarget.value))}>
          <option value="">{matched ? copy.recognized(name.matched_exercise_name ?? '') : copy.choose}</option>
          {[...options].map(([id, label]) => <option key={id} value={id}>{label}</option>)}
          {!matched && <option value={NEW_EXERCISE}>{copy.newExercise}</option>}
        </select>
      </label>
      <NameSearch name={name} onPick={onPick} />
      {choice?.exercise_id && (
        <label className="checkbox">
          <input type="checkbox" checked={choice.remember}
            onChange={(event) => onChange(rememberName(choices, name, event.currentTarget.checked))} />
          {copy.rememberFor(name.name)}
        </label>
      )}
    </li>
  )
}

function EquipmentRow({ group, equipment, history, choices, onChange }: {
  group: NotebookEquipmentGroup
  equipment: Equipment[]
  history: EquipmentHistory | null
  choices: NotebookChoices
  onChange: (choices: NotebookChoices) => void
}) {
  const label = copy.groupLabel(group.name, group.gym)
  // The user's choice shows at once, before the next preview confirms it.
  const values = groupValues(group, choices)
  const gym = group.gym_id && group.gym ? { id: group.gym_id, name: group.gym } : null
  const answered = values.asking ? undefined : values.equipment_id
  const offer = group.used.length === 1 && values.equipment_id === null && !values.chosen ? group.used[0] : null
  const note = group.exercise_id && !values.asking ? groupNote(history, { ...values, exercise_id: group.exercise_id }) : null
  const noteId = useId()
  return (
    <li className={`notebook-equipment ${group.used.length > 1 ? 'with-question' : ''} ${values.asking ? 'unresolved' : ''}`}>
      <div className="notebook-name-heading">
        <strong>{label}</strong>
        {group.suggested && group.equipment_id && <span className="match-pill catalog">{gymCopy.suggested}</span>}
        {gym && !group.used.length && !values.equipment_id && <span className="muted">{gymCopy.neverUsedShort}</span>}
      </div>
      {group.used.length > 1 && (
        <EquipmentQuestion question={gymCopy.question(group.gym ?? '')} value={answered}
          options={group.used.slice(0, SHOWN_ANSWERS).map((item) => ({
            id: item.id, text: gymCopy.lastUsed(item.name, formatDate(item.last_used_on)),
          }))}
          onAnswer={(id) => onChange(chooseEquipment(choices, group, { equipment_id: id }))} />
      )}
      {offer && (
        <EquipmentOffer name={offer.name} date={formatDate(offer.last_used_on)} moves
          onUse={() => onChange(chooseEquipment(choices, group, { equipment_id: offer.id }))} />
      )}
      <div className="notebook-equipment-fields">
        <label>{copy.columns.equipment}
          <select value={values.equipment_id ?? ''} aria-label={copy.equipmentFor(label)} aria-describedby={noteId}
            onChange={(event) => onChange(chooseEquipment(choices, group, { equipment_id: event.currentTarget.value || null }))}>
            <option value="">{values.asking ? gymCopy.choose : gymCopy.noEquipment}</option>
            <EquipmentOptions equipment={equipment} gym={gym} />
          </select>
        </label>
        <label>{copy.columns.convention}
          <select value={values.loading_convention} aria-label={copy.conventionFor(label)}
            onChange={(event) => onChange(chooseEquipment(choices, group, { loading_convention: event.currentTarget.value as LoadingConvention }))}>
            <Options labels={labels.convention} />
          </select>
        </label>
        <label>{copy.columns.execution}
          <select value={values.execution} aria-label={copy.executionFor(label)}
            onChange={(event) => onChange(chooseEquipment(choices, group, { execution: event.currentTarget.value as Execution }))}>
            <Options labels={labels.execution} />
          </select>
        </label>
      </div>
      <ComparisonNote id={noteId} note={note} />
    </li>
  )
}

function WorkoutCard({ workout, gyms, names, choices, onChange }: {
  workout: NotebookWorkoutPreview
  gyms: GymOption[]
  names: Map<string, NotebookName>
  choices: NotebookChoices
  onChange: (choices: NotebookChoices) => void
}) {
  const headingId = useId()
  const heading = workout.performed_on ? copy.workoutLabel(workout.title, formatDate(workout.performed_on)) : workout.title
  const choice = choices.workouts[workout.index]
  const include = choice?.include ?? workout.include
  const gymId = choice?.gym_id === undefined ? workout.gym_id : choice.gym_id
  const unknownText = gyms.length > 0 && gymId === null && choice?.gym_id === undefined ? workout.written_gym : null
  return (
    <article className={`panel notebook-workout ${include ? '' : 'excluded'}`} aria-labelledby={headingId}>
      <header className="notebook-workout-heading">
        <h3 id={headingId}>{heading}</h3>
        <label className="checkbox">
          <input type="checkbox" checked={include}
            onChange={(event) => onChange(chooseWorkout(choices, workout.index, { include: event.currentTarget.checked }))} />
          {copy.include}
        </label>
      </header>
      {workout.duplicate && <p className="notebook-duplicate">{copy.duplicate[workout.duplicate]}</p>}
      {workout.same_date > 0 && <p className="notebook-duplicate">{copy.sameDate(workout.same_date)}</p>}
      <div className="notebook-workout-fields">
        <label>{copy.date}
          <input type="date" value={choice?.performed_on ?? workout.performed_on ?? ''}
            onChange={(event) => onChange(chooseWorkout(choices, workout.index, { performed_on: event.currentTarget.value || undefined }))} />
        </label>
        <label>{copy.workoutTitle}
          <input value={choice?.title ?? workout.title} maxLength={120}
            onChange={(event) => onChange(chooseWorkout(choices, workout.index, { title: event.currentTarget.value }))} />
        </label>
        {gyms.length > 0 && (
          <label>{gymCopy.label}
            <select value={gymId ?? ''} onChange={(event) =>
              onChange(chooseWorkoutGym(choices, workout, gyms.find((item) => item.id === event.currentTarget.value) ?? null))}>
              <option value="">{gymCopy.noGym}</option>
              {gyms.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
        )}
      </div>
      {unknownText && <p className="muted">{gymCopy.unknownText(unknownText)}</p>}
      {workout.written_on && workout.written_on !== workout.performed_on && (
        <p className="muted">{copy.written(formatDate(workout.written_on))}</p>
      )}
      {workout.readiness && (
        <p><strong>{copy.readiness}</strong>{' '}<span>{readinessText(workout.readiness)}</span></p>
      )}
      <Issues issues={workout.issues} />
      <ol className="notebook-exercises">
        {workout.exercises.map((exercise, index) => (
          <li key={`${exercise.line}-${index}`}>
            <p className="notebook-exercise-name">
              <strong>{exerciseText(exercise, names.get(exercise.key))}</strong>
              <span className="muted">{copy.loggedAs(exercise.original_name)}</span>
              <span className="muted">
                {[exercise.equipment_name, labels.convention[exercise.loading_convention]].filter(Boolean).join(' · ')}
              </span>
            </p>
            {exercise.notes && <p className="muted">{exercise.notes}</p>}
            {exercise.sets.length > 0 ? (
              <ol className="notebook-sets">
                {exercise.sets.map((set, setIndex) => (
                  <li key={setIndex}>{setText(set, exercise.loading_convention)}</li>
                ))}
              </ol>
            ) : <p className="muted">{copy.noSets}</p>}
            <Issues issues={exercise.issues} />
          </li>
        ))}
      </ol>
    </article>
  )
}

export function NotebookImportPage({ notify }: { notify: (message: string) => void }) {
  const [text, setText] = useState('')
  const [year, setYear] = useState(() => String(new Date().getFullYear()))
  const [choices, setChoices] = useState<NotebookChoices>(noChoices)
  const [picked, setPicked] = useState<Record<string, string>>({})
  const textHintId = useId()
  const yearHintId = useId()
  const yearField = useRef<HTMLInputElement>(null)
  const gymHintId = useId()
  const equipment = useResource<Equipment[]>('/equipment')
  const history = useResource<EquipmentHistory>('/equipment/history')
  const gyms = gymsOf(equipment.data ?? [])
  const action = useAction()
  const body = requestBody(text, year, dateKey(new Date()), choices)
  const preview = usePreview<NotebookPreview>('/notebook/preview', body, 400)
  // The last preview stays on screen while the next one is read, so a field being edited keeps
  // its focus and text. Only the current preview can enable the import.
  const result = preview.latest
  // The names open in a tab of their own. Back here, the text is read again with what was changed there.
  const namesOpened = useRef(false)
  const reread = preview.refresh
  useEffect(() => {
    const back = () => {
      if (!namesOpened.current) return
      namesOpened.current = false
      reread()
    }
    window.addEventListener('focus', back)
    return () => window.removeEventListener('focus', back)
  }, [reread])
  // For the year in the field only. AST offers the one before and never takes it by itself.
  const before = preview.data?.suggested_year ?? null
  const names = new Map((result?.names ?? []).map((name) => [name.key, name]))
  const ready = Boolean(preview.data?.can_import) && !preview.pending && !action.pending
  const status = inputStatus(text, year)
  const narrow = useMediaQuery(NARROW)
  useUnsavedEntries(Boolean(text.trim()))
  // By what the text itself gives, not by the choices, so that a confirmed name stays where it is.
  const isRecognized = (name: NotebookName) => name.matched_exercise_id !== null
  const toConfirm = result?.names.filter((name) => !isRecognized(name)) ?? []
  const recognized = result?.names.filter(isRecognized) ?? []
  // Questions first, also once they are answered, so that nothing moves under the pointer.
  const asks = (group: NotebookEquipmentGroup) => group.used.length > 1
  const groups = [...(result?.equipment.filter(asks) ?? []), ...(result?.equipment.filter((group) => !asks(group)) ?? [])]
  const nameRow = (name: NotebookName) => (
    <NameRow key={name.key} name={name} choices={choices} picked={picked} onChange={setChoices}
      onPick={(exercise) => {
        setPicked((current) => ({ ...current, [exercise.id]: exercise.canonical_name }))
        setChoices((current) => chooseName(current, name, exercise.id))
      }} />
  )
  const statusText = (
    <div className="notebook-status" role="status">
      {status !== null ? <p>{status}</p>
        : preview.pending ? <p>{copy.reading}</p>
          : preview.data ? statusLines(preview.data).map((line) => <p key={line}>{line}</p>) : null}
    </div>
  )

  function importNotebook() {
    if (!ready || body === null) return
    void action.run(
      async () => {
        try {
          return await write<NotebookImportResult>('/notebook/import', 'POST', body)
        } catch (error) {
          if (isUnanswered(error)) setChoices(withoutTicks)
          preview.refresh()
          throw error
        }
      },
      (imported) => {
        const shown = imported.workout_ids.slice(-SHOWN_RESULTS)
        const rest = imported.workouts > shown.length ? ` ${copy.lastShown(shown.length)}` : ''
        const missing = imported.working_sets_without_rir
        notify([
          (imported.workouts > 0 || !imported.cardio) && copy.imported(imported.workouts, imported.sets, imported.skipped) + rest,
          imported.cardio > 0 && copy.cardio.imported(imported.cardio, imported.cardio_skipped),
        ].filter(Boolean).join(' ') + (missing ? `\n${copy.withoutRir(missing)}` : ''))
        navigate(imported.workouts ? links.historySaved(shown) : links.cardio)
      },
    )
  }

  return (
    <>
      <PageHeader title={copy.title}>
        <a className="button secondary" href={links.history}>{messages.backToHistory}</a>
      </PageHeader>
      <section className="panel notebook-panel notebook-input">
        <label>{copy.text}
          <textarea rows={10} value={text} autoFocus={!narrow} spellCheck={false} autoCapitalize="off" autoCorrect="off"
            aria-describedby={textHintId}
            onChange={(event) => {
              setText(event.currentTarget.value)
              // Workouts and cardio are numbered by position, which a change of the text can shift.
              setChoices((current) => ({ ...current, workouts: {}, cardio: {} }))
            }} />
        </label>
        <p id={textHintId} className="hint">{copy.hint}</p>
        <div className="notebook-context">
          {gyms.length > 0 && (
            <div>
              <label>{gymCopy.label}
                <select value={choices.gym_id ?? ''} aria-describedby={gymHintId} onChange={(event) =>
                  setChoices(chooseGym(choices, result?.workouts ?? [], gyms.find((item) => item.id === event.currentTarget.value) ?? null))}>
                  <option value="">{gymCopy.none}</option>
                  {gyms.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
                </select>
              </label>
              <p id={gymHintId} className="hint">{gymCopy.textHint}</p>
            </div>
          )}
          <div>
            <label className="notebook-year">{copy.year}
              <input type="number" inputMode="numeric" min="1900" max="2100" step="1" value={year} ref={yearField}
                aria-describedby={yearHintId} onChange={(event) => setYear(event.currentTarget.value)} />
            </label>
            <p id={yearHintId} className="hint">{copy.yearHint}</p>
            <div className="notebook-year-offer" aria-live="polite">
              {before !== null && (
                <>
                  <p>{copy.yearAhead(before + 1, before)}</p>
                  <button type="button" className="button secondary small"
                    onClick={() => { setYear(String(before)); yearField.current?.focus() }}>{copy.takeYear(before)}</button>
                </>
              )}
            </div>
          </div>
        </div>
      </section>

      {narrow && statusText}
      {preview.error !== null && <ResourceFeedback {...preview} />}

      {result && (
        <>
          {result.issues.length > 0 && (
            <section className="panel notebook-panel">
              <h2>{copy.documentIssues}</h2>
              <Issues issues={result.issues} />
            </section>
          )}
          {result.names.length > 0 && (
            <section className="panel notebook-panel">
              <h2>{copy.names}</h2>
              <p className="hint">
                {copy.namesHint}{' '}
                <a className="text-link" href={links.rememberedNames} target="_blank" rel="noreferrer"
                  onClick={() => { namesOpened.current = true }}>{copy.namesLink}</a>
              </p>
              {toConfirm.length > 0 && <ul className="notebook-list" aria-label={copy.namesTable}>{toConfirm.map(nameRow)}</ul>}
              {recognized.length > 0 && (
                <details className="editor-details">
                  <summary>{copy.recognizedSummary(recognized.length)}</summary>
                  <ul className="notebook-list" aria-label={copy.recognizedTable}>{recognized.map(nameRow)}</ul>
                </details>
              )}
            </section>
          )}
          {groups.length > 0 && (
            <section className="panel notebook-panel">
              <h2>{copy.equipment}</h2>
              <p className="hint">{copy.equipmentHint}</p>
              <ul className="notebook-list" aria-label={copy.equipmentTable}>
                {groups.map((group) => (
                  <EquipmentRow key={groupKey(group)} group={group} equipment={equipment.data ?? []} history={history.data}
                    choices={choices} onChange={setChoices} />
                ))}
              </ul>
            </section>
          )}
          {result.workouts.length > 0 && (
            <section className="notebook-workouts">
              <h2>{copy.workouts}</h2>
              {result.workouts.map((workout) => (
                <WorkoutCard key={workout.index} workout={workout} gyms={gyms} names={names} choices={choices} onChange={setChoices} />
              ))}
            </section>
          )}
          {result.cardio.length > 0 && (
            <section className="notebook-workouts">
              <h2>{copy.cardio.title}</h2>
              <p className="hint">{copy.cardio.hint}</p>
              {result.cardio.map((entry) => (
                // Another line at this place, after the text changed, has other values in its fields.
                <CardioCard key={`${entry.index}-${entry.text}`} entry={entry} choices={choices} onChange={setChoices} />
              ))}
            </section>
          )}
        </>
      )}

      <Feedback text={action.error} error />
      {/* On a wide screen the status and the button stay in sight while the preview is checked. */}
      <div className="notebook-actions">
        {!narrow && statusText}
        <button type="button" className="button primary" disabled={!ready} onClick={importNotebook}>
          <Upload size={17} aria-hidden="true" />{action.pending ? copy.importing : copy.import(result?.summary.included ?? 0, result?.summary.cardio_included ?? 0)}
        </button>
      </div>
    </>
  )
}
