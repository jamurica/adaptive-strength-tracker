import { Check, ChevronLeft, ChevronRight, Minus, Plus } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { groupNote } from './comparison-groups'
import { CountedInPlan } from './counted-as'
import { ComparisonNote } from './gym-fields'
import { useAction, usePageTitle, useResource } from './hooks'
import { nextLoad } from './load-steps'
import { labels, locale, messages } from './messages'
import { links, navigate } from './navigation'
import { plannedAim, plannedLine } from './planning-format'
import { warmUpText } from './progression-format'
import { SavedLine } from './train'
import { exerciseLines, previousLine, setLine } from './train-format'
import type { Equipment, EquipmentHistory, SetType, Workout } from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'
import { ExercisePicker } from './workout'
import { ConflictPanel } from './workout-conflict'
import { newExercise } from './workout-draft'
import {
  addExercise, addSet, attemptedSets, canFinish, chooseEquipment, correctSet, describeExercise, emptyPlan, finishWorkout, isUnsent,
  leftOut, parseLoad, plannedCount, planOf, readEntry, removeExercise, removeSet, reopenWorkout, showExercise, shownEntry, suggestSet,
  takeSubstitute, workingCount,
} from './workout-log'
import type { DeviceWorkout, EntryProblem, LoggedExercise, SetEntry } from './workout-log'
import { contextDuringWorkout, fromServer, helpFor, loadContext } from './workout-start'
import { useDeviceWorkout, workoutStore } from './workout-store'
import type { CatalogEntry } from './workout-store'
import { useSendState, workoutSender } from './workout-sync'

const copy = messages.train
const { update } = workoutStore
const rirFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
const rirChoices = [0, 1, 2, 3, 4]
/** Long enough for the second tap of a double tap, short enough not to be noticed. */
const restAfterSave = 700

function Stepper({ label, value, mode, onChange, onStep }: {
  label: string
  value: string
  mode: 'decimal' | 'numeric'
  onChange: (value: string) => void
  /** The value after one step, or null when there is none. */
  onStep: (direction: 1 | -1) => string | null
}) {
  const id = useId()
  const less = onStep(-1)
  const more = onStep(1)
  return (
    <div className="set-stepper">
      <label htmlFor={id}>{label}</label>
      <button type="button" className="button secondary" aria-label={copy.less(label)} disabled={less === null}
        onClick={() => less !== null && onChange(less)}><Minus size={24} aria-hidden="true" /></button>
      {/* Text, not number: phone keypads offer a decimal comma, which a number field drops. */}
      <input id={id} type="text" inputMode={mode} autoComplete="off" enterKeyHint="done" value={value}
        onFocus={(event) => event.currentTarget.select()}
        onKeyDown={(event) => { if (event.key === 'Enter') event.currentTarget.blur() }}
        onChange={(event) => onChange(event.currentTarget.value)} />
      <button type="button" className="button secondary" aria-label={copy.more(label)} disabled={more === null}
        onClick={() => more !== null && onChange(more)}><Plus size={24} aria-hidden="true" /></button>
    </div>
  )
}

function RirChoice({ value, onChange }: { value: number | null; onChange: (value: number | null) => void }) {
  const step = (change: number) => {
    if (value !== null) onChange(Math.min(10, Math.max(0, value + change)))
  }
  return (
    <div className="rir-choice" role="group" aria-label={copy.rir}>
      <span className="field-legend">{copy.rir}</span>
      <div className="rir-buttons">
        {rirChoices.map((choice) => (
          <button key={choice} type="button" className="button secondary" aria-label={copy.rirLabel(choice)}
            aria-pressed={value !== null && Math.floor(value) === choice}
            onClick={() => onChange(choice)}>{choice}</button>
        ))}
        <button type="button" className="button secondary" aria-label={copy.rirNone} aria-pressed={value === null}
          onClick={() => onChange(null)}>–</button>
      </div>
      {/* Always present, so that the button below never moves under the thumb. */}
      <div className="rir-exact">
        <span>{value === null ? copy.rirNone : copy.rirValue(rirFormat.format(value))}</span>
        <button type="button" className="button subtle" aria-label={copy.rirLess} disabled={value === null || value <= 0} onClick={() => step(-0.5)}>−½</button>
        <button type="button" className="button subtle" aria-label={copy.rirMore} disabled={value === null || value >= 10} onClick={() => step(0.5)}>+½</button>
      </div>
    </div>
  )
}

function SetPanel({ doc, entry }: { doc: DeviceWorkout; entry: LoggedExercise }) {
  const [problem, setProblem] = useState<EntryProblem | null>(null)
  const [resting, setResting] = useState(false)
  const rested = useRef(true)
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(() => () => clearTimeout(timer.current), [])
  const plan = planOf(doc, entry.id)
  const shown = shownEntry(doc, entry)
  const saved = attemptedSets(entry)
  const number = saved.length + 1
  const corrected = shown.set_id ? saved.findIndex((set) => set.id === shown.set_id) : -1
  const planned = plannedCount(entry, plan)
  const working = workingCount(entry)
  const bodyweight = entry.loading_convention === 'bodyweight'

  function edit(values: Partial<SetEntry>) {
    setProblem(null)
    update(doc.id, (current) => {
      const target = current.content.exercises.find((item) => item.id === entry.id)
      return target ? { ...current, entry: { ...shownEntry(current, target), ...values } } : current
    })
  }

  function chooseKind(type: SetType) {
    if (shown.set_id) edit({ set_type: type })
    else edit(suggestSet(entry, plan, type))
  }

  function save() {
    if (!rested.current) return
    const result = readEntry(shown, entry.loading_convention, corrected >= 0 ? saved[corrected] : undefined)
    if ('problem' in result) {
      setProblem(result.problem)
      return
    }
    setProblem(null)
    if (shown.set_id) update(doc.id, (current) => correctSet(current, entry.id, shown.set_id!, result.set))
    else update(doc.id, (current) => addSet(current, entry.id, number, result.set))
    rested.current = false
    setResting(true)
    timer.current = setTimeout(() => {
      rested.current = true
      setResting(false)
    }, restAfterSave)
  }

  return (
    <>
      <section className="set-panel" aria-label={corrected >= 0 ? copy.correcting(corrected + 1) : copy.nextSet(number)}>
        <div className="set-heading">
          <h3>{corrected >= 0 ? copy.correcting(corrected + 1) : copy.nextSet(number)}</h3>
          {planned !== null && corrected < 0 && (
            <span className="muted">{working >= planned ? copy.allDone : copy.done(working, planned)}</span>
          )}
          <select aria-label={copy.kind} value={shown.set_type} onChange={(event) => chooseKind(event.currentTarget.value as SetType)}>
            <Options labels={labels.setType} />
          </select>
        </div>
        {!bodyweight && (
          <Stepper label={copy.load[entry.loading_convention]} value={shown.weight} mode="decimal" onChange={(weight) => edit({ weight })}
            onStep={(direction) => {
              const load = parseLoad(shown.weight)
              const next = load === undefined ? null : nextLoad(load, direction, plan.steps, entry.loading_convention)
              return next === null ? null : String(next)
            }} />
        )}
        <Stepper label={shown.set_type === 'failed_attempt' ? copy.repetitionsBeforeFailure : copy.repetitions} value={shown.repetitions}
          mode="numeric" onChange={(repetitions) => edit({ repetitions })}
          onStep={(direction) => {
            const next = (/^\d+$/.test(shown.repetitions) ? Number(shown.repetitions) : 0) + direction
            return next < (shown.set_type === 'failed_attempt' ? 0 : 1) ? null : String(next)
          }} />
        <RirChoice value={shown.rir} onChange={(rir) => edit({ rir })} />
        <Feedback text={problem && copy.problem[problem]} error />
        <button type="button" className="button primary save-set" aria-disabled={resting} onClick={save}>
          {resting ? <><Check size={20} aria-hidden="true" />{copy.savedSet}</> : corrected >= 0 ? copy.saveCorrection : copy.save(number)}
        </button>
        {corrected >= 0 && (
          <div className="actions">
            <button type="button" className="button secondary" onClick={() => update(doc.id, (current) => ({ ...current, entry: null }))}>
              {copy.cancelCorrection}
            </button>
            <button type="button" className="button danger" onClick={() => update(doc.id, (current) => removeSet(current, entry.id, shown.set_id!))}>
              {copy.removeSet}
            </button>
          </div>
        )}
      </section>
      {saved.length > 0 && (
        <ol className="saved-sets" aria-label={copy.setsLabel}>
          {saved.map((set, index) => {
            const line = setLine(set, entry.loading_convention)
            return (
              <li key={set.id}>
                <button type="button" aria-label={copy.correct(index + 1, line)} aria-current={index === corrected ? 'true' : undefined}
                  onClick={() => {
                    setProblem(null)
                    update(doc.id, (current) => ({
                      ...current,
                      entry: {
                        entry_id: entry.id, set_id: set.id, set_type: set.set_type, rir: set.rir,
                        weight: set.weight_kg === null ? '' : String(set.weight_kg), repetitions: String(set.repetitions),
                      },
                    }))
                    window.scrollTo(0, 0)
                  }}>
                  <Check size={18} aria-hidden="true" /><span>{copy.nextSet(index + 1)}</span><strong>{line}</strong>
                </button>
              </li>
            )
          })}
        </ol>
      )}
    </>
  )
}

/** Adds an exercise with the previous sets of the same exercise, when the server can tell them. */
async function pick(id: string, exercise: CatalogEntry, typedName: string) {
  const { exercise_id, exercise_name, original_name, loading_convention, execution } = newExercise(exercise, typedName)
  const added = {
    exercise_id, exercise_name, original_name: original_name ?? exercise_name, loading_convention, execution,
    equipment_id: null, equipment_name: null,
  }
  const context = await contextDuringWorkout(workoutStore)
  update(id, (doc) => addExercise(doc, added, { ...emptyPlan, ...helpFor(added, context) }))
}

function AddExercise({ doc }: { doc: DeviceWorkout }) {
  const action = useAction()
  return (
    <div aria-busy={action.pending}>
      <ExercisePicker offline={workoutStore.catalog()}
        onPick={(exercise, name) => void action.run(() => pick(doc.id, exercise, name), () => window.scrollTo(0, 0))} />
    </div>
  )
}

function ChangeExercise({ doc, entry }: { doc: DeviceWorkout; entry: LoggedExercise }) {
  const [removing, setRemoving] = useState(false)
  const action = useAction()
  const { substitutes } = planOf(doc, entry.id)
  const remove = () => {
    setRemoving(false)
    update(doc.id, (current) => removeExercise(current, entry.id))
  }
  return (
    <details className="editor-details">
      <summary>{copy.change}</summary>
      <h4>{copy.substitutes}</h4>
      {substitutes.length === 0 && <p className="muted">{copy.noSubstitutes}</p>}
      <ul className="plan-substitutes">
        {substitutes.map((item) => (
          <li key={item.group.exercise_id}>
            <span><strong>{item.group.exercise_name}</strong><span className="plan-line">{plannedLine(item)}</span></span>
            <button type="button" className="button secondary" disabled={action.pending} aria-label={copy.useSubstitute(item.group.exercise_name)}
              onClick={() => void action.run(async () => {
                const help = helpFor(item.group, await contextDuringWorkout(workoutStore))
                update(doc.id, (current) => takeSubstitute(current, entry.id, item.group.exercise_id, help))
              }, () => window.scrollTo(0, 0))}>{copy.use}</button>
          </li>
        ))}
      </ul>
      <h4>{copy.another}</h4>
      <AddExercise doc={doc} />
      <button type="button" className="button subtle" onClick={() => entry.sets.length ? setRemoving(true) : remove()}>{copy.removeExercise}</button>
      {removing && (
        <Dialog title={copy.removeExercise} onClose={() => setRemoving(false)}>
          <p>{copy.removeExerciseWarning(entry.exercise_name, entry.sets.length)}</p>
          <div className="actions end">
            <button type="button" className="button secondary" onClick={() => setRemoving(false)}>{messages.cancel}</button>
            <button type="button" className="button danger" onClick={remove}>{copy.removeExercise}</button>
          </div>
        </Dialog>
      )}
    </details>
  )
}

function EquipmentChoice({ doc, entry }: { doc: DeviceWorkout; entry: LoggedExercise }) {
  const equipment = useResource<Equipment[]>('/equipment')
  const history = useResource<EquipmentHistory>('/equipment/history')
  const action = useAction()
  const noteId = useId()
  if (!equipment.data) return equipment.error ? <p className="hint">{copy.equipmentOffline}</p> : <ResourceFeedback {...equipment} />
  return (
    <>
      <label>{messages.equipment}
        <select value={entry.equipment_id ?? ''} disabled={action.pending} aria-describedby={noteId} onChange={(event) => {
          const chosen = equipment.data?.find((item) => item.id === event.currentTarget.value) ?? null
          void action.run(async () => {
            const context = await loadContext(workoutStore)
            update(doc.id, (current) => {
              const plan = planOf(current, entry.id)
              const changed = chooseEquipment(current, entry.id, chosen, plan).content.exercises.find((item) => item.id === entry.id)
              return changed ? chooseEquipment(current, entry.id, chosen, helpFor(changed, context)) : current
            })
          }, () => undefined)
        }}>
          <option value="">{messages.workout.noEquipment}</option>
          {equipment.data.map((item) => <option key={item.id} value={item.id}>{item.name}{item.gym_name ? ` · ${item.gym_name}` : ''}</option>)}
        </select>
      </label>
      <ComparisonNote id={noteId} note={groupNote(history.data, entry)} />
      {planOf(doc, entry.id).target && <p className="hint">{copy.equipmentHint}</p>}
      <Feedback text={action.error} error />
    </>
  )
}

function ExerciseDetails({ doc, entry }: { doc: DeviceWorkout; entry: LoggedExercise }) {
  const [open, setOpen] = useState(false)
  return (
    <details className="editor-details" onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>{copy.details}</summary>
      {open && (
        <div className="field-grid">
          <div><EquipmentChoice doc={doc} entry={entry} /></div>
          <label>{messages.workout.exerciseDiscomfort}
            <select value={entry.discomfort ?? ''} onChange={(event) => {
              const { value } = event.currentTarget
              update(doc.id, (current) => describeExercise(current, entry.id, { discomfort: value === '' ? null : Number(value) }))
            }}>
              <option value="">{copy.conflict.none}</option>
              {[0, 1, 2, 3, 4, 5].map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <label className="full-width">{messages.workout.exerciseNotes}
            <textarea rows={2} maxLength={4000} value={entry.notes ?? ''} onChange={(event) => {
              const { value } = event.currentTarget
              update(doc.id, (current) => describeExercise(current, entry.id, { notes: value || null }))
            }} />
          </label>
        </div>
      )}
    </details>
  )
}

const awakeKey = 'ast.keep-awake'
const readAwake = () => {
  try {
    return window.localStorage.getItem(awakeKey) === '1'
  } catch {
    return false
  }
}

/** Keeps the screen on while the page is visible. The browser gives the lock up whenever it is hidden. */
function KeepAwake() {
  const [wanted, setWanted] = useState(readAwake)
  const available = 'wakeLock' in navigator
  useEffect(() => {
    if (!wanted || !available) return
    let lock: WakeLockSentinel | null = null
    let ended = false
    const request = () => {
      if (document.visibilityState !== 'visible') return
      navigator.wakeLock.request('screen').then((value) => {
        if (ended) void value.release()
        else lock = value
      }).catch(() => undefined)
    }
    request()
    document.addEventListener('visibilitychange', request)
    return () => {
      ended = true
      document.removeEventListener('visibilitychange', request)
      void lock?.release()
    }
  }, [wanted, available])
  if (!available) return <p className="hint">{copy.keepAwakeUnavailable}</p>
  return (
    <label className="checkbox">
      <input type="checkbox" checked={wanted} onChange={(event) => {
        const { checked } = event.currentTarget
        setWanted(checked)
        try {
          window.localStorage.setItem(awakeKey, checked ? '1' : '0')
        } catch {
          // The choice then lasts as long as the page.
        }
      }} />{copy.keepAwake}
    </label>
  )
}

function WorkoutOptions({ doc }: { doc: DeviceWorkout }) {
  const [discarding, setDiscarding] = useState(false)
  const action = useAction()

  const elsewhere = useSendState(doc.id) === 'elsewhere'

  return (
    <details className="editor-details">
      <summary>{copy.options}</summary>
      <div className="workout-options">
        <KeepAwake />
        {elsewhere ? null : doc.revision !== null && !isUnsent(doc)
          ? <a className="text-link" href={links.workout(doc.id)}>{copy.openForm}</a>
          : <p className="hint">{copy.openFormLater}</p>}
        <button type="button" className="button subtle" onClick={() => setDiscarding(true)}>{copy.discard}</button>
      </div>
      {discarding && (
        <Dialog title={copy.discard} busy={action.pending} onClose={() => setDiscarding(false)}>
          <p>{elsewhere ? copy.discardElsewhere : copy.discardWarning}</p>
          <Feedback text={action.error} error />
          <div className="actions end">
            <button type="button" className="button secondary" disabled={action.pending} onClick={() => setDiscarding(false)}>{messages.cancel}</button>
            <button type="button" className="button danger" disabled={action.pending}
              onClick={() => void action.run(() => workoutSender.discard(doc.id, () => navigate(links.train)), () => undefined)}>{copy.discard}</button>
          </div>
        </Dialog>
      )}
    </details>
  )
}

function ExerciseView({ doc, entry, onFinish }: { doc: DeviceWorkout; entry: LoggedExercise; onFinish: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null)
  const plan = planOf(doc, entry.id)
  const { exercises } = doc.content
  const index = exercises.indexOf(entry)
  const planned = plannedCount(entry, plan)
  const ready = planned !== null && workingCount(entry) >= planned
  const aim = plan.target && plannedAim(plan.target)
  const warmUps = plan.target && warmUpText(plan.target.warm_ups)
  const previous = previousLine(plan.previous, entry.loading_convention)

  function show(id: string) {
    update(doc.id, (current) => showExercise(current, id))
    window.scrollTo(0, 0)
    heading.current?.focus({ preventScroll: true })
  }

  return (
    <>
      <div className="exercise-now">
        <h2 ref={heading} tabIndex={-1}>{entry.exercise_name}</h2>
        <p className="muted">{[entry.equipment_name, labels.convention[entry.loading_convention]].filter(Boolean).join(' · ')}</p>
        <dl className="target-lines">
          {warmUps && <div><dt>{messages.planning.warmUp}</dt><dd>{warmUps}</dd></div>}
          {plan.target && <div><dt>{copy.target}</dt><dd><strong>{plannedLine(plan.target)}</strong>{aim && <span> · {aim}</span>}</dd></div>}
          {previous && <div><dt>{copy.last_}</dt><dd>{previous}</dd></div>}
        </dl>
      </div>
      <SetPanel key={entry.id} doc={doc} entry={entry} />
      <div className="exercise-steps">
        <button type="button" className="button secondary" disabled={index === 0} onClick={() => show(exercises[index - 1].id)}>
          <ChevronLeft size={20} aria-hidden="true" />{copy.previous}
        </button>
        {index < exercises.length - 1 ? (
          <button type="button" className={`button ${ready ? 'primary' : 'secondary'}`} onClick={() => show(exercises[index + 1].id)}>
            {copy.next}<ChevronRight size={20} aria-hidden="true" />
          </button>
        ) : <button type="button" className={`button ${ready ? 'primary' : 'secondary'}`} onClick={onFinish}>{copy.finish}</button>}
      </div>
      <div className="exercise-more">
        <ChangeExercise key={`change-${entry.id}`} doc={doc} entry={entry} />
        <ExerciseDetails key={`details-${entry.id}`} doc={doc} entry={entry} />
        <details className="editor-details">
          <summary>{copy.overview}</summary>
          <ol className="exercise-overview">
            {exercises.map((item) => (
              <li key={item.id}>
                <button type="button" aria-current={item.id === entry.id ? 'step' : undefined} onClick={() => show(item.id)}>
                  <span>{item.exercise_name}</span>
                  <span className="muted">{copy.overviewLine(workingCount(item), plannedCount(item, planOf(doc, item.id)))}</span>
                </button>
              </li>
            ))}
          </ol>
        </details>
        <WorkoutOptions doc={doc} />
      </div>
    </>
  )
}

function FinishView({ doc, onBack }: { doc: DeviceWorkout; onBack: () => void }) {
  const { content } = doc
  const empty = leftOut(doc)
  const change = (values: Partial<Pick<DeviceWorkout['content'], 'title' | 'performed_on'>>) => (
    update(doc.id, (current) => ({
      ...current, content: { ...current.content, ...values }, auto_day: current.auto_day && values.performed_on === undefined,
    }))
  )
  const ready = canFinish(doc)
  const [title, setTitle] = useState(content.title)
  return (
    <section className="finish-view" aria-label={copy.finishTitle}>
      <h2>{copy.finishTitle}</h2>
      <p className="muted">{ready ? copy.finishIntro : copy.finishEmpty}</p>
      <div className="field-grid">
        <label>{messages.workout.name}
          <input value={title} maxLength={120} onChange={(event) => {
            setTitle(event.currentTarget.value)
            if (event.currentTarget.value.trim()) change({ title: event.currentTarget.value })
          }} onBlur={() => setTitle(content.title)} />
        </label>
        <label>{messages.workout.date}
          <input type="date" value={content.performed_on}
            onChange={(event) => { if (event.currentTarget.value) change({ performed_on: event.currentTarget.value }) }} />
        </label>
      </div>
      {content.exercises.filter((entry) => !empty.includes(entry)).map((entry) => {
        const planned = plannedCount(entry, planOf(doc, entry.id))
        return (
          <section key={entry.id} className="panel finish-exercise" aria-label={entry.exercise_name}>
            <h3>{entry.exercise_name}</h3>
            {planned !== null && workingCount(entry) < planned && <p className="muted">{copy.missing(workingCount(entry), planned)}</p>}
            <ul>{exerciseLines(entry).map((line, index) => <li key={index}>{line}</li>)}</ul>
          </section>
        )
      })}
      {empty.length > 0 && (
        <p className="muted">{copy.leftOut} {empty.map((entry) => entry.exercise_name).join(', ')}</p>
      )}
      <div className="actions">
        <button type="button" className="button secondary" onClick={onBack}>{copy.backToSets}</button>
        <button type="button" className="button primary" disabled={!ready} onClick={() => {
          update(doc.id, finishWorkout)
          window.scrollTo(0, 0)
        }}>{messages.finishWorkout}</button>
      </div>
    </section>
  )
}

function Frame({ title, position, action, children, footer }: {
  title: string
  position?: string
  action?: ReactNode
  children: ReactNode
  footer?: ReactNode
}) {
  usePageTitle(title)
  return (
    <div className="workout-screen">
      <header className="screen-heading">
        <a className="icon-button" href={links.train} aria-label={copy.leave}><ChevronLeft size={26} aria-hidden="true" /></a>
        <h1>{title}</h1>
        {position && <span className="muted">{position}</span>}
        {action}
      </header>
      {children}
      {footer}
    </div>
  )
}

function WorkoutScreen({ doc }: { doc: DeviceWorkout }) {
  const [finishing, setFinishing] = useState(false)
  const { content } = doc
  const entry = content.exercises.find((item) => item.id === doc.current) ?? content.exercises[0]
  const finished = content.status === 'completed'
  const finish = () => {
    setFinishing(true)
    window.scrollTo(0, 0)
  }
  let body
  if (finished) {
    body = (
      <section className="panel finished-view" aria-label={copy.finished}>
        <h2>{copy.finished}</h2>
        <p>{copy.finishedHere}</p>
        <div className="actions">
          <a className="button secondary" href={links.history}>{copy.openHistory}</a>
          <button type="button" className="button subtle" onClick={() => { setFinishing(false); update(doc.id, reopenWorkout) }}>{copy.reopen}</button>
        </div>
      </section>
    )
  } else if (finishing) body = <FinishView doc={doc} onBack={() => setFinishing(false)} />
  else if (entry) body = <ExerciseView doc={doc} entry={entry} onFinish={finish} />
  else {
    body = (
      <section className="panel finished-view" aria-label={copy.another}>
        <p>{copy.noExercises}</p>
        <AddExercise doc={doc} />
        <WorkoutOptions doc={doc} />
      </section>
    )
  }
  return (
    <Frame title={content.title} footer={<SavedLine doc={doc} />}
      position={entry && !finished && !finishing ? copy.progress(content.exercises.indexOf(entry) + 1, content.exercises.length) : undefined}
      action={entry && !finished && !finishing && <button type="button" className="button secondary" onClick={finish}>{copy.finish}</button>}>
      <ConflictPanel doc={doc} />
      {body}
    </Frame>
  )
}

/** A workout that is not on this device: a draft moves to the screen, a completed one is only shown as such. */
function ServerWorkout({ id }: { id: string }) {
  const workout = useResource<Workout>(`/workouts/${encodeURIComponent(id)}`)
  const action = useAction()
  const { data } = workout
  const { run } = action
  const opened = useRef(false)
  const draft = data?.status === 'draft' ? data : null
  useEffect(() => {
    if (!draft || opened.current) return
    opened.current = true
    void run(() => loadContext(workoutStore), (context) => {
      if (!workoutStore.get(id)) workoutStore.put(fromServer(draft, context))
    })
  }, [draft, id, run])
  if (data?.status === 'completed') {
    return (
      <Frame title={data.title}>
        <section className="panel finished-view" aria-label={copy.finished}>
          <h2>{copy.finished}</h2>
          <p role="status">{copy.finishedThere}</p>
          <CountedInPlan id={id} />
          <div className="actions">
            <a className="button primary" href={links.history}>{copy.openHistory}</a>
            <a className="button secondary" href={links.workout(id)}>{copy.openForm}</a>
          </div>
        </section>
      </Frame>
    )
  }
  return (
    <>
      <PageHeader title={copy.title}><a className="button secondary" href={links.train}>{copy.title}</a></PageHeader>
      {workout.error ? <ResourceFeedback {...workout} />
        : action.error === null && <p className="loading" role="status">{messages.loading}</p>}
      <Feedback text={action.error} error />
    </>
  )
}

export function WorkoutScreenPage({ id }: { id: string }) {
  const doc = useDeviceWorkout(id)
  useEffect(() => workoutSender.refresh(id), [id])
  return doc ? <WorkoutScreen doc={doc} /> : <ServerWorkout id={id} />
}
