import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { write } from './api'
import { DataFile } from './data-file'
import { DataProgressSection } from './data-progress'
import { useAction, useResource, useUnsavedEntries } from './hooks'
import { messages } from './messages'
import { exerciseCounts, setCounts } from './planning-format'
import {
  defaultText, limitsProblem, rangeSourceText, sameDraft, settingsDraft, settingsInput, sourceText,
} from './settings-format'
import { RememberedNames } from './remembered-names'
import { TrainingProfiles } from './training-profile'
import type { ProfileName, RangeInUse, RepRangeSetting, SettingsRead, SettingsValues } from './types'
import { Dialog, Feedback, PageHeader, ResourceFeedback } from './ui'
import { ExercisePicker } from './workout'

const copy = messages.settings
const rangeCopy = messages.progression.range

type Notify = (text: string) => void

/** The typed values stay while the profile changes below them; only the inherited ones are new. */
function ValuesForm({ settings: saved, notify, onSaved }: {
  settings: SettingsRead
  notify: Notify
  onSaved: (settings: SettingsRead) => void
}) {
  const [draft, setDraft] = useState(() => settingsDraft(saved.own))
  const [problem, setProblem] = useState<string | null>(null)
  const action = useAction()
  const changed = !sameDraft(draft, settingsDraft(saved.own))
  useUnsavedEntries(changed)

  function update(field: keyof SettingsValues, value: string) {
    setProblem(null)
    setDraft((current) => ({ ...current, [field]: value }))
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const values = settingsInput(draft)
    const wrong = limitsProblem(values)
    setProblem(wrong)
    if (wrong) return
    void action.run(() => write<SettingsRead>('/settings', 'PUT', values), (result) => {
      onSaved(result)
      setDraft(settingsDraft(result.own))
      notify(copy.saved)
    })
  }

  const size = (field: 'default_exercises' | 'default_sets', label: string, counts: readonly number[]) => (
    <div className="settings-field">
      <label>{label}
        <select value={draft[field]} aria-describedby={`source-${field}`} onChange={(event) => update(field, event.currentTarget.value)}>
          <option value="">{defaultText(saved, field)}</option>
          {counts.map((value) => <option key={value} value={value}>{value}</option>)}
        </select>
      </label>
      {/* The first option says the same while nothing is chosen. */}
      <span id={`source-${field}`} className="hint">{draft[field] !== '' && sourceText(saved, field, draft[field])}</span>
    </div>
  )
  const number = (field: keyof SettingsValues, label: string, limits: { min: string; max: string; step: string }) => (
    <div className="settings-field">
      <label>{label}
        <input type="number" inputMode="decimal" {...limits} value={draft[field]} placeholder={copy.empty}
          aria-describedby={`source-${field}`} onChange={(event) => update(field, event.currentTarget.value)} />
      </label>
      <span id={`source-${field}`} className="hint">{sourceText(saved, field, draft[field])}</span>
    </div>
  )
  const group = (title: string, hint: string, fields: ReactNode) => (
    <fieldset className="settings-group" disabled={action.pending}>
      <legend>{title}</legend>
      <div className="settings-fields">{fields}</div>
      <p className="hint">{hint}</p>
    </fieldset>
  )

  return (
    <form className="panel editor-section settings-form" aria-label={copy.values} onSubmit={submit}>
      {group(copy.workout.title, copy.workout.hint, <>
        {size('default_exercises', messages.planning.exercises, exerciseCounts)}
        {size('default_sets', messages.planning.sets, setCounts)}
      </>)}
      {group(copy.map.title, copy.map.hint, <>
        {number('muscle_map_moderate_from', copy.map.from, { min: '0.01', max: '1000', step: '0.01' })}
        {number('muscle_map_high_above', copy.map.above, { min: '0.01', max: '1000', step: '0.01' })}
      </>)}
      {group(copy.body.title, copy.body.hint, (
        number('body_mass_max_age_days', copy.body.age, { min: '0', max: '365', step: '1' })
      ))}
      {group(copy.lighter.title, copy.lighter.hint, <>
        {number('lighter_load_percent', copy.lighter.load, { min: '50', max: '95', step: '1' })}
        {number('lighter_sets_percent', copy.lighter.sets, { min: '30', max: '80', step: '1' })}
      </>)}
      <Feedback text={problem ?? action.error} error />
      <button type="submit" className="button primary" disabled={action.pending || !changed}>
        {action.pending ? messages.saving : copy.save}
      </button>
    </form>
  )
}

function RangeDialog({ ranges, existing, onClose, onSave }: {
  ranges: RepRangeSetting[]
  existing?: RepRangeSetting
  onClose: () => void
  onSave: (setting: RepRangeSetting) => void
}) {
  const [exercise, setExercise] = useState(existing && { id: existing.exercise_id, name: existing.exercise_name })
  const [low, setLow] = useState(existing ? String(existing.rep_min) : '')
  const [high, setHigh] = useState(existing ? String(existing.rep_max) : '')
  const action = useAction()

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!exercise) return
    void action.run(
      () => write<RepRangeSetting>(`/progression/rep-ranges/${encodeURIComponent(exercise.id)}`, 'PUT', {
        rep_min: Number(low), rep_max: Number(high),
      }),
      onSave,
    )
  }

  return (
    <Dialog title={exercise ? rangeCopy.label(exercise.name) : copy.ranges.add} onClose={onClose} busy={action.pending}>
      {!exercise ? (
        <ExercisePicker catalogOnly enterPicks onPick={(picked) => {
          const own = ranges.find((item) => item.exercise_id === picked.id)
          setExercise({ id: picked.id, name: picked.canonical_name })
          setLow(own ? String(own.rep_min) : '')
          setHigh(own ? String(own.rep_max) : '')
        }} />
      ) : (
        <form className="dialog-form" onSubmit={submit}>
          <fieldset className="field-grid" disabled={action.pending}>
            <label>{rangeCopy.min}
              <input type="number" inputMode="numeric" min={1} max={19} step={1} required autoFocus value={low}
                onChange={(event) => setLow(event.currentTarget.value)} />
            </label>
            <label>{rangeCopy.max}
              <input type="number" inputMode="numeric" min={2} max={20} step={1} required value={high}
                onChange={(event) => setHigh(event.currentTarget.value)} />
            </label>
          </fieldset>
          <p className="hint">{rangeCopy.hint}</p>
          <Feedback text={action.error} error />
          <div className="actions end">
            <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
            <button type="submit" className="button primary" disabled={action.pending}>
              {action.pending ? messages.saving : rangeCopy.save}
            </button>
          </div>
        </form>
      )}
    </Dialog>
  )
}

/** The range of every exercise trained lately, with its source. */
function RangesInUse({ profile }: { profile: ProfileName }) {
  const used = useResource<RangeInUse[]>('/progression/rep-ranges/in-use')
  return (
    <details className="editor-details">
      <summary>{copy.ranges.inUse}</summary>
      <ResourceFeedback {...used} />
      {used.data?.length === 0 && <p className="muted">{copy.ranges.inUseEmpty}</p>}
      {used.data && used.data.length > 0 && (
        <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.ranges.inUse}>
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{copy.ranges.exercise}</th><th scope="col">{copy.ranges.range}</th>
                <th scope="col">{copy.ranges.from}</th>
              </tr>
            </thead>
            <tbody>
              {used.data.map((item) => (
                <tr key={item.exercise_id}>
                  <th scope="row">{item.exercise_name}</th><td>{`${item.low}–${item.high}`}</td>
                  <td>{rangeSourceText(item.source, profile)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </details>
  )
}

function RepRanges({ profile, revision, notify, onChange }: {
  profile: ProfileName
  revision: number
  notify: Notify
  onChange: () => void
}) {
  const ranges = useResource<RepRangeSetting[]>('/progression/rep-ranges')
  const [editing, setEditing] = useState<RepRangeSetting | 'new' | null>(null)
  const action = useAction()
  const shown = ranges.latest
  return (
    <section className="panel editor-section records-group" aria-labelledby="settings-ranges">
      <div className="panel-heading">
        <h2 id="settings-ranges">{copy.ranges.title}</h2>
        <button type="button" className="button secondary" disabled={!shown} onClick={() => setEditing('new')}>
          <Plus size={17} aria-hidden="true" />{copy.ranges.add}
        </button>
      </div>
      <p className="muted">{copy.ranges.intro}</p>
      {!shown && <ResourceFeedback {...ranges} />}
      {shown && (shown.length === 0 ? <p className="muted">{copy.ranges.empty}</p> : (
        <ul className="settings-list">
          {shown.map((item) => (
            <li key={item.exercise_id}>
              <strong>{item.exercise_name}</strong>
              <span>{copy.ranges.reps(item.rep_min, item.rep_max)}</span>
              <span className="actions">
                <button type="button" className="icon-button" aria-label={copy.ranges.edit(item.exercise_name)}
                  onClick={() => setEditing(item)}><Pencil size={17} aria-hidden="true" /></button>
                <button type="button" className="icon-button" disabled={action.pending}
                  aria-label={copy.ranges.remove(item.exercise_name)} onClick={() => {
                    void action.run(
                      () => write<void>(`/progression/rep-ranges/${encodeURIComponent(item.exercise_id)}`, 'DELETE'),
                      () => { notify(rangeCopy.removed(item.exercise_name)); ranges.refresh(); onChange() },
                    )
                  }}><Trash2 size={17} aria-hidden="true" /></button>
              </span>
            </li>
          ))}
        </ul>
      ))}
      <Feedback text={action.error} error />
      <RangesInUse key={`${profile}-${revision}`} profile={profile} />
      {editing && (
        <RangeDialog ranges={shown ?? []} existing={editing === 'new' ? undefined : editing}
          onClose={() => setEditing(null)} onSave={(setting) => {
            notify(rangeCopy.saved(setting.exercise_name))
            setEditing(null)
            ranges.refresh()
            onChange()
          }} />
      )}
    </section>
  )
}

export function SettingsPage({ notify, atNames = false }: { notify: Notify; atNames?: boolean }) {
  const settings = useResource<SettingsRead>('/settings')
  // An import can bring ranges and names, so the lists are read again.
  const [imports, setImports] = useState(0)
  const [rangeChanges, setRangeChanges] = useState(0)
  // What a save on this page returned.
  const [stored, setStored] = useState<SettingsRead | null>(null)
  const shown = stored ?? settings.data
  return (
    <>
      <PageHeader title={copy.title} />
      <p className="muted page-intro">{copy.intro}</p>
      <ResourceFeedback {...settings} />
      {shown && (
        <>
          <TrainingProfiles settings={shown} revision={`${shown.updated_at}-${rangeChanges}`} notify={notify} onChange={setStored} />
          <ValuesForm settings={shown} notify={notify} onSaved={setStored} />
          <RepRanges key={`ranges-${imports}`} profile={shown.profile.name} revision={rangeChanges} notify={notify}
            onChange={() => setRangeChanges((value) => value + 1)} />
        </>
      )}
      <RememberedNames key={`names-${imports}`} notify={notify} focused={atNames && imports === 0} />
      <DataFile notify={notify} onImport={() => {
        setImports((value) => value + 1)
        setStored(null)
        settings.refresh()
      }} />
      {/* The profile in use decides whose proposals are counted when no other has more. */}
      {shown && <DataProgressSection key={`progress-${imports}-${shown.profile.name}`} />}
    </>
  )
}
