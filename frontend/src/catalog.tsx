import { ChartLine, GitMerge, Plus, Search, Trophy, X } from 'lucide-react'
import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { filterExercises, libraryPath, noFilter, primaryMuscles } from './exercise-list'
import type { LibraryFilter } from './exercise-list'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { defaultMuscleWeights, muscleInputs, muscleRows } from './muscle-draft'
import { links } from './navigation'
import type { MuscleRow } from './muscle-draft'
import type {
  Exercise, ExerciseInput, ExerciseMusclesUpdate, ExerciseRequest, Muscle, MuscleAssignment, MuscleGroup, MuscleRole,
} from './types'
import { Dialog, Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.libraryPage
const admin = messages.admin
const workoutCopy = messages.workout
const equipmentCopy = messages.equipmentPage

function muscleList(assignments: MuscleAssignment[], role: MuscleRole) {
  return assignments.filter((item) => item.role === role)
    .map((item) => copy.muscleWeight(item.name, item.weight)).join(', ')
}

function SearchBox({ value, onChange, caption = workoutCopy.search }: {
  value: string
  onChange: (value: string) => void
  caption?: string
}) {
  return (
    <label className="catalog-search">{caption}
      <span className="search-field">
        <Search size={18} aria-hidden="true" />
        <input type="search" value={value} onChange={(event) => onChange(event.currentTarget.value)}
          placeholder={workoutCopy.searchPlaceholder} />
      </span>
    </label>
  )
}

/** Narrows the list on the screen, by what an exercise is for and what it needs. */
function LibraryFilters({ library, shown, filter, onChange }: {
  /** The whole library, so the choices stay the same during a search. */
  library: Exercise[]
  shown: number
  filter: LibraryFilter
  onChange: (filter: LibraryFilter) => void
}) {
  const muscles = primaryMuscles(library)
  return (
    <>
      <div className="library-filters">
        <label>{copy.filterMuscle}
          <select value={filter.muscle} onChange={(event) => onChange({ ...filter, muscle: event.currentTarget.value })}>
            <option value="">{copy.anyMuscle}</option>
            {Object.entries(labels.muscleGroup).map(([group, label]) => {
              const options = muscles[group as MuscleGroup]
              return options && (
                <optgroup key={group} label={label}>
                  {options.map((item) => <option key={item.muscle} value={item.muscle}>{item.name}</option>)}
                </optgroup>
              )
            })}
          </select>
        </label>
        <label>{equipmentCopy.type}
          <select value={filter.equipment}
            onChange={(event) => onChange({ ...filter, equipment: event.currentTarget.value as LibraryFilter['equipment'] })}>
            <option value="">{copy.anyEquipment}</option>
            <Options labels={labels.equipmentType} />
          </select>
        </label>
        <label className="checkbox">
          <input type="checkbox" checked={filter.logged} onChange={(event) => onChange({ ...filter, logged: event.currentTarget.checked })} />
          {copy.onlyLogged}
        </label>
      </div>
      <p className="hint" role="status">{copy.shown(shown)}</p>
    </>
  )
}

export function ExerciseLibrary() {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState(noFilter)
  const library = useResource<Exercise[]>(libraryPath())
  const search = useResource<Exercise[]>(query.trim() ? libraryPath(query) : null, 150)
  const resource = query.trim() ? search : library
  const shown = filterExercises(resource.data ?? [], filter)
  return (
    <>
      <PageHeader title={messages.library} />
      <div className="panel editor-section">
        <SearchBox value={query} onChange={setQuery} />
        {library.data && <LibraryFilters library={library.data} shown={shown.length} filter={filter} onChange={setFilter} />}
      </div>
      <ResourceFeedback {...resource} />
      {resource.data && (shown.length === 0 ? (
        <div className="panel empty-state"><p>{copy.noExercises}</p></div>
      ) : (
        <ul className="collection-grid">
          {shown.map((exercise) => (
            <li className="panel collection-card" key={exercise.id}>
              <div className="panel-heading">
                <h2>{exercise.canonical_name}</h2>
                {exercise.status === 'pending' && <span className="status-pill draft">{workoutCopy.pending}</span>}
              </div>
              <p className="metadata muted"><span>{exercise.category}</span><span>{exercise.movement_pattern}</span></p>
              {exercise.description && <p className="exercise-description">{exercise.description}</p>}
              <dl className="description-list">
                {(['primary', 'secondary'] as const).map((role) => {
                  const names = muscleList(exercise.muscles, role)
                  return names && <div key={role}><dt>{role === 'primary' ? copy.primary : copy.secondary}</dt><dd>{names}</dd></div>
                })}
                {exercise.unmapped_muscle_labels.length > 0 && (
                  <div><dt>{copy.unmapped}</dt><dd>{exercise.unmapped_muscle_labels
                    .map((item) => copy.unmappedLabel(item.label, labels.unmappedReason[item.reason])).join(', ')}</dd></div>
                )}
                <div><dt>{equipmentCopy.type}</dt><dd>{labels.equipmentType[exercise.equipment_type]}</dd></div>
              </dl>
              <details className="editor-details">
                <summary>{copy.details}</summary>
                <dl className="description-list">
                  <div><dt>{equipmentCopy.convention}</dt><dd>{labels.convention[exercise.loading_convention]}</dd></div>
                  <div><dt>{equipmentCopy.execution}</dt><dd>{labels.execution[exercise.execution]}</dd></div>
                  <div><dt>{copy.mechanics}</dt><dd>{labels.mechanics[exercise.mechanics]}</dd></div>
                  {exercise.aliases.length > 0 && <div><dt>{copy.aliases}</dt><dd>{exercise.aliases.map((alias) => alias.name).join(', ')}</dd></div>}
                  <div><dt>{copy.source}</dt><dd>{exercise.source}</dd></div>
                </dl>
              </details>
              <div className="actions">
                <a className="button secondary" href={links.records(exercise.id)} aria-label={messages.records.viewRecords(exercise.canonical_name)}>
                  <Trophy size={17} aria-hidden="true" />{messages.records.open}
                </a>
                <a className="button secondary" href={links.progress(exercise.id)} aria-label={messages.progress.viewProgress(exercise.canonical_name)}>
                  <ChartLine size={17} aria-hidden="true" />{messages.progress.open}
                </a>
              </div>
            </li>
          ))}
        </ul>
      ))}
    </>
  )
}

function MuscleAssignmentsEditor({ rows, onChange }: { rows: MuscleRow[]; onChange: (rows: MuscleRow[]) => void }) {
  const vocabulary = useResource<Muscle[]>('/muscles')
  const [selected, setSelected] = useState('')
  const [role, setRole] = useState<MuscleRole>('primary')
  const weightHintId = useId()
  const available = vocabulary.data?.filter((muscle) => !rows.some((row) => row.muscle === muscle.slug)) ?? []

  function change(muscle: string, patch: Partial<MuscleRow>) {
    onChange(rows.map((row) => row.muscle === muscle ? { ...row, ...patch } : row))
  }

  function add() {
    const muscle = vocabulary.data?.find((item) => item.slug === selected)
    if (!muscle) return
    onChange([...rows, { muscle: muscle.slug, name: muscle.name, role, weight: '' }])
    setSelected('')
  }

  return (
    <div className="muscle-editor full-width">
      <h3>{admin.muscles}</h3>
      <p id={weightHintId} className="hint">{admin.weightHint}</p>
      {rows.length === 0 ? <p className="muted">{admin.noMuscles}</p> : (
        <ul className="muscle-list">
          {rows.map((row) => (
            <li key={row.muscle}>
              <strong>{row.name}</strong>
              <select aria-label={admin.rowRole(row.name)} value={row.role}
                onChange={(event) => change(row.muscle, { role: event.currentTarget.value as MuscleRole })}>
                <Options labels={labels.muscleRole} />
              </select>
              <input type="number" min="0.01" max="1" step="any" inputMode="decimal" aria-label={admin.rowWeight(row.name)}
                aria-describedby={weightHintId} placeholder={String(defaultMuscleWeights[row.role])} value={row.weight}
                onChange={(event) => change(row.muscle, { weight: event.currentTarget.value })} />
              <button type="button" className="icon-button" aria-label={admin.removeMuscle(row.name)}
                onClick={() => onChange(rows.filter((item) => item.muscle !== row.muscle))}>
                <X size={15} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <ResourceFeedback {...vocabulary} />
      <div className="inline-form">
        <label>{admin.muscle}
          <select value={selected} disabled={!vocabulary.data} onChange={(event) => setSelected(event.currentTarget.value)}>
            <option value="">{admin.selectMuscle}</option>
            {Object.entries(labels.muscleGroup).map(([group, label]) => {
              const options = available.filter((muscle) => muscle.group === group)
              return options.length > 0 && (
                <optgroup key={group} label={label}>
                  {options.map((muscle) => <option key={muscle.slug} value={muscle.slug}>{muscle.name}</option>)}
                </optgroup>
              )
            })}
          </select>
        </label>
        <label>{admin.role}
          <select value={role} onChange={(event) => setRole(event.currentTarget.value as MuscleRole)}>
            <Options labels={labels.muscleRole} />
          </select>
        </label>
        <button type="button" className="button secondary" disabled={!selected} onClick={add}>
          <Plus size={17} aria-hidden="true" />{admin.addMuscle}
        </button>
      </div>
    </div>
  )
}

function ExerciseDialog({
  request, exercise, onClose, onSave,
}: {
  request?: ExerciseRequest
  exercise?: Exercise
  onClose: () => void
  onSave: (exercise: Exercise) => void
}) {
  const [values, setValues] = useState(() => ({
    canonical_name: exercise?.canonical_name ?? request?.original_name ?? '',
    category: exercise?.category ?? admin.unknownTaxonomy,
    movement_pattern: exercise?.movement_pattern ?? admin.unknownTaxonomy,
    equipment_type: exercise?.equipment_type ?? 'unknown' as const,
    mechanics: exercise?.mechanics ?? 'unknown' as const,
    execution: exercise?.execution ?? 'unknown' as const,
    loading_convention: exercise?.loading_convention ?? 'unknown' as const,
    description: exercise?.description ?? '',
  }))
  const [muscles, setMuscles] = useState(() => muscleRows(exercise?.muscles ?? []))
  const action = useAction()

  function update<K extends keyof typeof values>(key: K, value: (typeof values)[K]) {
    setValues((current) => ({ ...current, [key]: value }))
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload: ExerciseInput = {
      ...values,
      canonical_name: values.canonical_name.trim(),
      category: values.category.trim(),
      movement_pattern: values.movement_pattern.trim(),
      description: values.description.trim() || null,
      muscles: muscleInputs(muscles),
    }
    const path = request ? `/exercise-requests/${request.id}/approve` : '/exercises'
    void action.run(() => write<Exercise>(path, 'POST', payload), onSave)
  }

  return (
    <Dialog title={request ? admin.approve : admin.newCanonical} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={save}>
        <fieldset className="field-grid" disabled={action.pending}>
          <label className="full-width">{copy.canonicalName}
            <input required value={values.canonical_name} onChange={(event) => update('canonical_name', event.currentTarget.value)} />
          </label>
          <label>{copy.category}<input required value={values.category} onChange={(event) => update('category', event.currentTarget.value)} /></label>
          <label>{copy.pattern}<input required value={values.movement_pattern} onChange={(event) => update('movement_pattern', event.currentTarget.value)} /></label>
          <label>{equipmentCopy.type}
            <select value={values.equipment_type} onChange={(event) => update('equipment_type', event.currentTarget.value as ExerciseInput['equipment_type'])}>
              <Options labels={labels.equipmentType} />
            </select>
          </label>
          <label>{copy.mechanics}
            <select value={values.mechanics} onChange={(event) => update('mechanics', event.currentTarget.value as ExerciseInput['mechanics'])}>
              <Options labels={labels.mechanics} />
            </select>
          </label>
          <label>{equipmentCopy.convention}
            <select value={values.loading_convention} onChange={(event) => update('loading_convention', event.currentTarget.value as ExerciseInput['loading_convention'])}>
              <Options labels={labels.convention} />
            </select>
          </label>
          <label>{equipmentCopy.execution}
            <select value={values.execution} onChange={(event) => update('execution', event.currentTarget.value as ExerciseInput['execution'])}>
              <Options labels={labels.execution} />
            </select>
          </label>
          <MuscleAssignmentsEditor rows={muscles} onChange={setMuscles} />
          <label className="full-width">{copy.description}
            <textarea rows={3} value={values.description} onChange={(event) => update('description', event.currentTarget.value)} />
          </label>
        </fieldset>
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button className="button primary" type="submit" disabled={action.pending}>{action.pending ? messages.saving : request ? admin.approve : admin.saveCanonical}</button>
        </div>
      </form>
    </Dialog>
  )
}

function MergeDialog({
  source, onClose, onMerge,
}: {
  source: Exercise
  onClose: () => void
  onMerge: (exercise: Exercise) => void
}) {
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState('')
  const resource = useResource<Exercise[]>(libraryPath(query), 150)
  const action = useAction()
  const choices = resource.data?.filter((item) => item.id !== source.id && item.status === 'active') ?? []
  const target = choices.find((item) => item.id === selectedId)

  return (
    <Dialog title={admin.merge} onClose={onClose} busy={action.pending}>
      <div className="dialog-form">
        <p className="metadata"><span>{admin.source}</span><strong>{source.canonical_name}</strong></p>
        <SearchBox value={query} onChange={(value) => { setSelectedId(''); setQuery(value) }} />
        <ResourceFeedback {...resource} />
        <label>{admin.target}
          <select value={selectedId} disabled={action.pending || resource.pending} onChange={(event) => setSelectedId(event.currentTarget.value)}>
            <option value="">{admin.selectTarget}</option>
            {choices.map((item) => <option value={item.id} key={item.id}>{item.canonical_name}</option>)}
          </select>
        </label>
        {target && <p className="muted">{admin.mergeWarning(source.canonical_name, target.canonical_name)}</p>}
        <Feedback text={action.error} error />
        <div className="actions end">
          <button className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button className="button danger" disabled={!target || action.pending} onClick={() => target && void action.run(
            () => write<Exercise>(`/exercises/${source.id}/merge`, 'POST', { target_id: target.id }), onMerge,
          )}>{admin.merge}</button>
        </div>
      </div>
    </Dialog>
  )
}

function AliasEditor({ exercise, onRefresh }: { exercise: Exercise; onRefresh: () => void }) {
  const [name, setName] = useState('')
  const action = useAction()

  return (
    <div className="aliases">
      <h3>{copy.aliases}</h3>
      {exercise.aliases.length === 0 ? <p className="muted">{admin.noAlias}</p> : (
        <ul className="alias-list">
          {exercise.aliases.map((alias) => (
            <li key={alias.id}>
              {alias.name}
              <button type="button" className="icon-button" aria-label={admin.removeAlias} disabled={action.pending}
                onClick={() => void action.run(
                  () => write<Exercise>(`/exercises/${exercise.id}/aliases/${alias.id}`, 'DELETE'), onRefresh,
                )}><X size={15} aria-hidden="true" /></button>
            </li>
          ))}
        </ul>
      )}
      <form className="inline-form" onSubmit={(event) => {
        event.preventDefault()
        if (name.trim()) void action.run(
          () => write<Exercise>(`/exercises/${exercise.id}/aliases`, 'POST', { name: name.trim() }),
          () => { setName(''); onRefresh() },
        )
      }}>
        <label>{admin.alias}<input required value={name} disabled={action.pending} onChange={(event) => setName(event.currentTarget.value)} /></label>
        <button className="button secondary" type="submit" disabled={action.pending}><Plus size={17} aria-hidden="true" />{admin.addAlias}</button>
      </form>
      <Feedback text={action.error} error />
    </div>
  )
}

function MuscleSection({ exercise, onSaved }: { exercise: Exercise; onSaved: (exercise: Exercise) => void }) {
  const [rows, setRows] = useState(() => muscleRows(exercise.muscles))
  const [unmapped, setUnmapped] = useState(exercise.unmapped_muscle_labels)
  const action = useAction()

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload: ExerciseMusclesUpdate = {
      muscles: muscleInputs(rows),
      unmapped_muscle_labels: unmapped.map(({ label, role }) => ({ label, role })),
    }
    void action.run(() => write<Exercise>(`/exercises/${exercise.id}/muscles`, 'PUT', payload), onSaved)
  }

  return (
    <form className="muscle-section" onSubmit={save}>
      <fieldset className="muscle-section" disabled={action.pending}>
        <MuscleAssignmentsEditor rows={rows} onChange={setRows} />
        {unmapped.length > 0 && (
          <div className="aliases">
            <h3>{copy.unmapped}</h3>
            <p className="hint">{admin.unmappedHint}</p>
            <ul className="alias-list">
              {unmapped.map((item, index) => (
                // V0.1 lists can repeat a label, so the position keeps keys unique.
                <li key={`${item.role}:${item.label}:${index}`}>
                  {copy.unmappedLabel(item.label, labels.unmappedReason[item.reason])} · {labels.muscleRole[item.role]}
                  <button type="button" className="icon-button" aria-label={admin.dismissLabel(item.label)}
                    onClick={() => setUnmapped(unmapped.filter((entry) => entry !== item))}>
                    <X size={15} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </fieldset>
      <Feedback text={action.error} error />
      <div className="actions">
        <button className="button primary" type="submit" disabled={action.pending}>
          {action.pending ? messages.saving : admin.saveMuscles}
        </button>
      </div>
    </form>
  )
}

export function Administration({ notify }: { notify: (message: string) => void }) {
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState('')
  const [editing, setEditing] = useState<ExerciseRequest | 'new' | null>(null)
  const [merging, setMerging] = useState<Exercise | null>(null)
  const catalog = useResource<Exercise[]>(libraryPath(query), 150)
  const requests = useResource<ExerciseRequest[]>('/exercise-requests')
  const selected = catalog.data?.find((item) => item.id === selectedId)

  return (
    <>
      <PageHeader title={messages.administration}>
        <button className="button primary" onClick={() => setEditing('new')}><Plus size={18} aria-hidden="true" />{admin.newCanonical}</button>
      </PageHeader>
      <section className="panel editor-section">
        <h2>{admin.requests}</h2>
        <ResourceFeedback {...requests} />
        {requests.data && (requests.data.length === 0 ? <p className="muted">{admin.noPending}</p> : (
          <ul className="request-list">
            {requests.data.map((request) => (
              <li key={request.id}>
                <strong>{request.original_name}</strong>
                <button className="button secondary small" onClick={() => setEditing(request)}>{admin.review}</button>
              </li>
            ))}
          </ul>
        ))}
      </section>
      <section className="panel editor-section">
        <h2>{admin.manage}</h2>
        <div className="field-grid">
          <SearchBox value={query} onChange={(value) => { setSelectedId(''); setQuery(value) }} />
          <label>{admin.selectExercise}
            <select value={selectedId} disabled={catalog.pending} onChange={(event) => setSelectedId(event.currentTarget.value)}>
              <option value="">{admin.selectExercise}</option>
              {catalog.data?.map((item) => <option key={item.id} value={item.id}>{item.canonical_name}</option>)}
            </select>
          </label>
        </div>
        <ResourceFeedback {...catalog} />
        {catalog.data?.length === 0 && <p className="muted">{copy.noExercises}</p>}
        {selected && (
          <>
            <AliasEditor key={selected.id} exercise={selected} onRefresh={catalog.refresh} />
            <MuscleSection key={`muscles-${selected.id}`} exercise={selected} onSaved={(exercise) => {
              catalog.refresh()
              notify(admin.musclesSaved(exercise.canonical_name))
            }} />
            <button type="button" className="button secondary" onClick={() => setMerging(selected)}>
              <GitMerge size={17} aria-hidden="true" />{admin.merge}
            </button>
          </>
        )}
      </section>
      {editing && <ExerciseDialog request={editing === 'new' ? undefined : editing}
        exercise={editing === 'new' ? undefined : catalog.data?.find((item) => item.id === editing.exercise_id)}
        onClose={() => setEditing(null)} onSave={(exercise) => {
          setEditing(null)
          catalog.refresh()
          requests.refresh()
          notify(admin.saved(exercise.canonical_name))
        }} />}
      {merging && <MergeDialog source={merging} onClose={() => setMerging(null)} onMerge={(target) => {
        setMerging(null)
        setSelectedId('')
        catalog.refresh()
        requests.refresh()
        notify(admin.mergeComplete(target.canonical_name))
      }} />}
    </>
  )
}
