import { ArrowDown, ArrowUp, Plus, Trash2, X } from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'
import { write } from './api'
import { useAction, useResource } from './hooks'
import { messages } from './messages'
import {
  MAX_LINES, MAX_MODULES, MAX_PLACES, isBlankLine, isPicked, moved, nameOptions, newLine, oneRound, shownReps, withModule,
  withOption, withText, withoutModule,
} from './plan-draft'
import type { LibraryEntry, LineDraft, ModuleDraft, NameOption, PlanDraft } from './plan-draft'
import type { Exercise } from './types'
import { Feedback } from './ui'

const copy = messages.myPlan

/** Server search finds a name with a typing error, which the plain one here does not. */
const FUZZY_FROM = 3

/** One field for an exercise or a muscle, with suggestions while a name is typed. */
function NameField({ line, label, library, onChange, onPicked, onEmptyEnter, onAdded }: {
  line: LineDraft
  label: string
  library: LibraryEntry[]
  onChange: (line: LineDraft) => void
  /** The name stands, so the next field is due. */
  onPicked: () => void
  onEmptyEnter: () => void
  onAdded: (exercise: Exercise) => void
}) {
  const [open, setOpen] = useState(false)
  const [marked, setMarked] = useState(0)
  const listId = useId()
  const adding = useAction()
  const typed = line.text.trim()
  const picked = isPicked(line)
  const near = open && !picked ? nameOptions(typed, library) : []
  const search = open && !picked && near.length === 0 && typed.length >= FUZZY_FROM
  const found = useResource<Exercise[]>(search ? `/exercises?q=${encodeURIComponent(typed)}&limit=6` : null, 200)
  const options: NameOption[] = near.length > 0 ? near : (found.data ?? []).map((item) => ({
    kind: 'exercise', id: item.id, name: item.canonical_name, pending: item.status === 'pending',
  }))
  const canAdd = open && !picked && typed.length >= FUZZY_FROM && !found.pending
    && !options.some((option) => option.name.toLowerCase() === typed.toLowerCase())
  const at = Math.min(marked, options.length - 1)

  function pick(option: NameOption) {
    onChange(withOption(line, option))
    setOpen(false)
    onPicked()
  }

  function add() {
    void adding.run(() => write<Exercise>('/exercise-requests', 'POST', { name: typed }), (exercise) => {
      onAdded(exercise)
      pick({ kind: 'exercise', id: exercise.id, name: exercise.canonical_name, pending: exercise.status === 'pending' })
    })
  }

  function keyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      event.preventDefault()
      if (!typed) onEmptyEnter()
      else if (picked) onPicked()
      else if (options[at]) pick(options[at])
    } else if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && options.length > 0) {
      event.preventDefault()
      setMarked((at + (event.key === 'ArrowDown' ? 1 : options.length - 1)) % options.length)
    } else if (event.key === 'Escape' && open) {
      event.preventDefault()
      setOpen(false)
    }
  }

  return (
    <div className="own-name" onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false) }}>
      <input type="text" role="combobox" aria-label={label} aria-expanded={options.length > 0} aria-controls={listId} aria-autocomplete="list"
        aria-activedescendant={options[at] ? `${listId}-${at}` : undefined} aria-invalid={Boolean(typed) && !picked && !open}
        autoComplete="off" autoCapitalize="off" spellCheck={false} maxLength={120} value={line.text} placeholder={copy.form.exercise}
        data-field="name" disabled={adding.pending}
        onFocus={(event) => { event.currentTarget.select(); if (!picked) setOpen(true) }}
        onChange={(event) => { setOpen(true); setMarked(0); onChange(withText(line, event.currentTarget.value)) }}
        onKeyDown={keyDown} />
      {(options.length > 0 || canAdd) && (
        <div className="own-options">
          <ul id={listId} role="listbox" aria-label={copy.form.suggestions}>
            {options.map((option, index) => (
              <li key={option.kind === 'muscle' ? option.muscle : option.id} id={`${listId}-${index}`} role="option" aria-selected={index === at}
                // The field keeps the focus, or it would close the list before the click.
                onMouseDown={(event) => event.preventDefault()} onClick={() => pick(option)}>
                {option.name}{option.kind === 'exercise' && option.pending && <span className="muted"> · {copy.form.pending}</span>}
              </li>
            ))}
          </ul>
          {canAdd && (
            <button type="button" className="button subtle small" disabled={adding.pending} onClick={add}>
              <Plus size={16} aria-hidden="true" />{copy.form.add(typed)}
            </button>
          )}
        </div>
      )}
      {!open && typed && !picked && <span className="own-open">{copy.form.unpicked}</span>}
      <Feedback text={adding.error} error />
    </div>
  )
}

function Line({ line, module, index, library, onChange, onNext, onMove, onRemove, onAdded }: {
  line: LineDraft
  module: ModuleDraft
  index: number
  library: LibraryEntry[]
  onChange: (line: LineDraft) => void
  onNext: (from: 'name' | 'reps') => void
  onMove: (by: number) => void
  onRemove: () => void
  onAdded: (exercise: Exercise) => void
}) {
  const row = useRef<HTMLLIElement>(null)
  const field = (name: string) => copy.form.field(name, module.label, index + 1)
  const go = (name: string) => row.current?.querySelector<HTMLInputElement>(`[data-field="${name}"]`)?.focus()
  const onEnter = (event: KeyboardEvent<HTMLInputElement>, then: () => void) => {
    if (event.key !== 'Enter') return
    event.preventDefault()
    if (event.currentTarget.reportValidity()) then()
  }
  const load = (name: 'target' | 'start', label: string) => (
    <label><span>{label}</span>
      <input type="number" step="any" min="0" max="1000" inputMode="decimal" aria-label={field(label)} data-field={name} value={line[name]}
        disabled={line.muscle !== null} onChange={(event) => onChange({ ...line, [name]: event.currentTarget.value })}
        onKeyDown={(event) => onEnter(event, () => onNext('reps'))} />
    </label>
  )
  return (
    <li ref={row} className="own-line" data-line={line.key}>
      <span className="set-number" aria-hidden="true">{index + 1}</span>
      <NameField line={line} label={field(copy.form.exercise)} library={library} onChange={onChange} onPicked={() => go('sets')}
        onEmptyEnter={() => onNext('name')} onAdded={onAdded} />
      <label><span>{copy.form.sets}</span>
        <input type="number" min="1" max="10" step="1" inputMode="numeric" aria-label={field(copy.form.sets)} data-field="sets" value={line.sets}
          onChange={(event) => onChange({ ...line, sets: event.currentTarget.value })} onKeyDown={(event) => onEnter(event, () => go('reps'))} />
      </label>
      <label><span>{copy.form.reps}</span>
        <input type="text" maxLength={7} aria-label={field(copy.form.reps)} data-field="reps" value={line.reps} title={copy.form.repsHint}
          autoComplete="off" onChange={(event) => onChange({ ...line, reps: event.currentTarget.value })}
          // The range that was read is always in sight: 10 becomes 8-10.
          onBlur={() => { if (shownReps(line.reps) !== line.reps) onChange({ ...line, reps: shownReps(line.reps) }) }}
          onKeyDown={(event) => onEnter(event, () => onNext('reps'))} />
      </label>
      {load('target', copy.form.target)}
      {load('start', copy.form.start)}
      {line.target !== '' && (
        <div className="own-by">
          <label><span>{copy.form.by}</span>
            <input type="date" aria-label={field(copy.form.by)} data-field="by" value={line.by}
              onChange={(event) => onChange({ ...line, by: event.currentTarget.value })} onKeyDown={(event) => onEnter(event, () => onNext('reps'))} />
          </label>
        </div>
      )}
      <div className="own-line-actions">
        <button type="button" className="icon-button" aria-label={copy.form.up(index + 1, module.label)} disabled={index === 0} onClick={() => onMove(-1)}>
          <ArrowUp size={17} aria-hidden="true" />
        </button>
        <button type="button" className="icon-button" aria-label={copy.form.down(index + 1, module.label)}
          disabled={index === module.lines.length - 1} onClick={() => onMove(1)}>
          <ArrowDown size={17} aria-hidden="true" />
        </button>
        <button type="button" className="icon-button" aria-label={copy.form.removeLine(index + 1, module.label)} onClick={onRemove}>
          <Trash2 size={17} aria-hidden="true" />
        </button>
      </div>
    </li>
  )
}

function OrderField({ draft, onChange }: { draft: PlanDraft; onChange: (order: string[]) => void }) {
  const { order, modules } = draft
  const round = oneRound(order)
  const left = modules.filter((module) => !order.includes(module.label)).map((module) => module.label)
  const labelId = useId()
  return (
    <div className="own-order" role="group" aria-labelledby={labelId}>
      <h3 id={labelId}>{copy.order.title}</h3>
      <div className="own-places">
        {order.map((label, index) => (
          <button key={`${label}-${index}`} type="button" className="button secondary small" aria-label={copy.order.remove(label, index + 1)}
            title={copy.order.remove(label, index + 1)} onClick={() => onChange(order.filter((_label, place) => place !== index))}>
            {label}<X size={14} aria-hidden="true" />
          </button>
        ))}
        <span className="own-places-add">
          {modules.map((module) => (
            <button key={module.key} type="button" className="button subtle small" aria-label={copy.order.add(module.label)}
              disabled={order.length >= MAX_PLACES} onClick={() => onChange([...order, module.label])}>
              <Plus size={14} aria-hidden="true" />{module.label}
            </button>
          ))}
        </span>
      </div>
      <p className="hint" role="status">
        {order.length === 0 ? copy.order.empty
          : round.length < order.length ? copy.order.round(round.join(', ')) : copy.order.repeats([...order, order[0]].join(' → '))}
        {left.length > 0 && ` ${copy.order.left(left.join(', '))}`}
      </p>
    </div>
  )
}

/** The modules of a plan and their order. It can be filled in from the keyboard alone. */
export function PlanForm({ draft, library, onChange, onOrder, onAdded }: {
  draft: PlanDraft
  library: LibraryEntry[]
  onChange: (draft: PlanDraft) => void
  onOrder: (draft: PlanDraft) => void
  onAdded: (exercise: Exercise) => void
}) {
  const form = useRef<HTMLDivElement>(null)
  // The line that takes the focus once it is on the page.
  const focusNext = useRef<string | null>(null)
  useEffect(() => {
    if (focusNext.current === null) return
    form.current?.querySelector<HTMLInputElement>(`[data-line="${focusNext.current}"] [data-field="name"]`)?.focus()
    focusNext.current = null
  }, [draft])

  const setLines = (label: string, lines: LineDraft[]) => onChange({
    ...draft, modules: draft.modules.map((module) => module.label === label ? { ...module, lines } : module),
  })
  const addLine = (module: ModuleDraft) => {
    const line = newLine()
    focusNext.current = line.key
    setLines(module.label, [...module.lines, line])
  }

  /** Enter goes on: to the next line, to a new one, or from an empty last line out of the module. */
  function goOn(module: ModuleDraft, index: number, from: 'name' | 'reps') {
    const next = module.lines[index + 1]
    if (next) form.current?.querySelector<HTMLInputElement>(`[data-line="${next.key}"] [data-field="name"]`)?.focus()
    else if (from === 'reps' && !isBlankLine(module.lines[index]) && module.lines.length < MAX_LINES) addLine(module)
    else {
      const following = draft.modules[draft.modules.indexOf(module) + 1]
      const target = following ? `[data-module="${following.label}"] input` : '.own-add-module'
      form.current?.querySelector<HTMLElement>(target)?.focus()
      if (module.lines.length > 1 && isBlankLine(module.lines[index])) setLines(module.label, module.lines.slice(0, -1))
    }
  }

  function addModule() {
    const changed = withModule(draft)
    const added = changed.modules[changed.modules.length - 1]
    onOrder(changed)
    window.setTimeout(() => form.current?.querySelector<HTMLInputElement>(`[data-module="${added.label}"] input`)?.focus())
  }

  return (
    <div ref={form} className="own-form">
      <label className="own-plan-name">{copy.form.name}
        <input value={draft.name} maxLength={120} placeholder={copy.form.namePlaceholder} data-plan-name
          onChange={(event) => onChange({ ...draft, name: event.currentTarget.value })}
          onKeyDown={(event) => {
            if (event.key !== 'Enter') return
            event.preventDefault()
            form.current?.querySelector<HTMLInputElement>('[data-module] input')?.focus()
          }} />
      </label>
      <OrderField draft={draft} onChange={(order) => onOrder({ ...draft, order })} />
      <p className="hint">{copy.form.keys}</p>
      {draft.modules.map((module) => (
        <fieldset key={module.key} className="own-module" data-module={module.label}>
          <legend className="sr-only">{copy.form.module(module.label)}</legend>
          <div className="own-module-heading">
            <span className="own-label" aria-hidden="true">{module.label}</span>
            <input value={module.name} maxLength={120} aria-label={copy.form.moduleName(module.label)} placeholder={copy.form.moduleNamePlaceholder}
              onChange={(event) => onChange({
                ...draft, modules: draft.modules.map((item) => item.key === module.key ? { ...item, name: event.currentTarget.value } : item),
              })}
              onKeyDown={(event) => {
                if (event.key !== 'Enter') return
                event.preventDefault()
                form.current?.querySelector<HTMLInputElement>(`[data-module="${module.label}"] [data-field="name"]`)?.focus()
              }} />
            {draft.modules.length > 1 && (
              <button type="button" className="icon-button" aria-label={copy.form.removeModule(module.label)} onClick={() => onOrder(withoutModule(draft, module.label))}>
                <Trash2 size={18} aria-hidden="true" />
              </button>
            )}
          </div>
          <div className="own-line own-head" aria-hidden="true">
            <span /><span>{copy.form.exercise}</span><span>{copy.form.sets}</span><span>{copy.form.reps}</span>
            <span>{copy.form.target}</span><span>{copy.form.start}</span><span />
          </div>
          <ol className="own-lines">
            {module.lines.map((line, index) => (
              <Line key={line.key} line={line} module={module} index={index} library={library} onAdded={onAdded}
                onChange={(changed) => setLines(module.label, module.lines.map((item) => item.key === line.key ? changed : item))}
                onNext={(from) => goOn(module, index, from)} onMove={(by) => setLines(module.label, moved(module.lines, index, index + by))}
                onRemove={() => {
                  const lines = module.lines.filter((item) => item.key !== line.key)
                  const left = lines.length > 0 ? lines : [newLine()]
                  focusNext.current = left[Math.min(index, left.length - 1)].key
                  setLines(module.label, left)
                }} />
            ))}
          </ol>
          {module.lines.length < MAX_LINES && (
            <button type="button" className="button subtle small" aria-label={copy.form.addLineTo(module.label)} onClick={() => addLine(module)}>
              <Plus size={16} aria-hidden="true" />{copy.form.addLine}
            </button>
          )}
        </fieldset>
      ))}
      {draft.modules.length < MAX_MODULES && (
        <button type="button" className="button secondary own-add-module" aria-label={copy.form.addModuleLabel} onClick={addModule}>
          <Plus size={17} aria-hidden="true" />{copy.form.addModule}
        </button>
      )}
      <p className="hint">{copy.form.loadHint}</p>
    </div>
  )
}

