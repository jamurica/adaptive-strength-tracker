import { CalendarRange, ClipboardCopy, ClipboardPaste, LayoutTemplate, Plus, Save, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { RefObject } from 'react'
import { read, write } from './api'
import { formatDate } from './dates'
import { libraryPath } from './exercise-list'
import { useAction, usePreview, useResource, useUnsavedEntries } from './hooks'
import { messages } from './messages'
import { links, navigate } from './navigation'
import { carriedPlace, draftOf, draftOfText, draftProblem, hintsInput, newPlan, planInput, sameDraft } from './plan-draft'
import type { DraftProblem, PlanDraft } from './plan-draft'
import { PlanForm } from './plan-form'
import { PlanHintsPanel } from './plan-hints'
import { sameKey } from './plan-hints-format'
import { PlanPaste } from './plan-paste'
import { PlanPreviewPanel } from './plan-preview'
import type { PreviewSubject } from './plan-preview-format'
import { previewOf } from './plan-preview-format'
import { PlanTemplatePicker } from './plan-template-picker'
import { PlanTargetsPanel } from './plan-targets'
import { hasTargets } from './plan-targets-format'
import { PlanningTabs } from './planning-nav'
import type { Exercise, HiddenHint, OwnPlan, PlanHint, PlanHintKey, PlanHints, PlanProgress } from './types'
import { Dialog, Feedback, PageHeader, ResourceFeedback } from './ui'

const copy = messages.myPlan
const planPath = (id: string, action = '') => `/plans/${encodeURIComponent(id)}${action}`

function problemText(problem: DraftProblem): string {
  const text = copy.problems
  switch (problem.code) {
    case 'order': return text.order
    case 'empty': return text.empty(problem.module)
    case 'unpicked': return text.unpicked(problem.module, problem.text)
    case 'reps': return text.reps(problem.module, problem.text)
    case 'repeated': return text.repeated(problem.module, problem.text)
  }
}

/** Every saved plan. One of them can be on. */
function SavedPlans({ plans, selected, busy, onOpen, onNew, onSwitch, onRemove, onCopy, onPreview }: {
  plans: OwnPlan[]
  selected: string | null
  busy: boolean
  onOpen: (plan: OwnPlan) => void
  onNew: () => void
  onSwitch: (plan: OwnPlan) => void
  onRemove: (plan: OwnPlan) => void
  onCopy: (plan: OwnPlan) => void
  onPreview: (plan: OwnPlan) => void
}) {
  const text = copy.list
  return (
    <section className="panel editor-section own-plans" aria-labelledby="own-plans">
      <header className="panel-heading">
        <h2 id="own-plans">{text.title}</h2>
        <button type="button" className="button secondary small" disabled={busy} onClick={onNew}><Plus size={16} aria-hidden="true" />{text.new}</button>
      </header>
      <ul>
        {plans.map((plan) => (
          <li key={plan.id} aria-current={plan.id === selected || undefined}>
            <button type="button" className="text-link" aria-label={text.open(plan.name)} disabled={busy} onClick={() => onOpen(plan)}>{plan.name}</button>
            <span className="action-badge" data-tone={plan.active ? 'increase' : 'none'}>{plan.active ? text.on : text.off}</span>
            <span className="muted">{plan.order.join(', ')} · {text.revision(plan.revision)}</span>
            <span className="actions">
              <button type="button" className="button secondary small" disabled={busy}
                aria-label={text.forPlan(plan.active ? text.switchOff : text.switchOn, plan.name)} onClick={() => onSwitch(plan)}>
                {plan.active ? text.switchOff : text.switchOn}
              </button>
              <button type="button" className="button secondary small" disabled={busy} aria-label={copy.preview.openOf(plan.name)} onClick={() => onPreview(plan)}>
                <CalendarRange size={16} aria-hidden="true" />{copy.preview.open}
              </button>
              <button type="button" className="icon-button" disabled={busy} aria-label={text.forPlan(text.copy, plan.name)} title={text.copy} onClick={() => onCopy(plan)}>
                <ClipboardCopy size={18} aria-hidden="true" />
              </button>
              <button type="button" className="icon-button" disabled={busy} aria-label={text.forPlan(text.remove, plan.name)} title={text.remove} onClick={() => onRemove(plan)}>
                <Trash2 size={18} aria-hidden="true" />
              </button>
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Editor({ plan, start, plans, library, unsavedRef, hidden, onSaved, onAdded, onTemplate, onPreview }: {
  /** Null for a new plan. */
  plan: OwnPlan | null
  /** A new plan as a template filled it in. */
  start: PlanDraft | null
  plans: OwnPlan[]
  library: Exercise[]
  /** Tells the page whether leaving this form would lose something. */
  unsavedRef: RefObject<boolean>
  /** A preview stands in its place. What was typed stays. */
  hidden: boolean
  onSaved: (plan: OwnPlan, switchedOn: boolean) => void
  onAdded: (exercise: Exercise) => void
  /** A template was chosen. The page asks before anything that is not saved is lost. */
  onTemplate: (draft: PlanDraft) => void
  onPreview: (subject: PreviewSubject) => void
}) {
  const [saved] = useState(() => plan ? draftOf(plan) : newPlan())
  const [draft, setDraft] = useState<PlanDraft>(start ?? saved)
  // The place that the owner chose for the next workout. Null goes on where the plan is.
  const [chosen, setChosen] = useState<number | null>(null)
  const [pasting, setPasting] = useState(false)
  const [choosing, setChoosing] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const section = useRef<HTMLElement>(null)
  const action = useAction()
  const progress = useResource<PlanProgress>(plan ? planPath(plan.id, '/progress') : null)
  const changed = !sameDraft(draft, saved)
  // The hints of the saved plan, and those of the form as soon as it says something else.
  const savedHints = useResource<PlanHints>(plan ? planPath(plan.id, '/hints') : null)
  const inForm = plan === null || changed
  // What was hidden in the form, or shown again there, is saved with the plan and not before.
  const [hiddenHere, setHiddenHere] = useState<HiddenHint[]>([])
  const [keepHidden, setKeepHidden] = useState(true)
  const formHints = usePreview<PlanHints>('/plans/hints', inForm ? hintsInput(draft, plan?.id ?? null, hiddenHere, keepHidden) : null, 400)
  const hints = inForm ? formHints : savedHints
  const hiding = useAction()
  const dirty = changed || chosen !== null
  useUnsavedEntries(dirty)
  useEffect(() => {
    unsavedRef.current = dirty
    return () => { unsavedRef.current = false }
  }, [unsavedRef, dirty])
  useEffect(() => {
    // The form that a template filled in takes the focus, at its name.
    if (start) section.current?.querySelector<HTMLElement>('[data-plan-name]')?.focus()
  }, [start])
  const other = plans.find((item) => item.active && item.id !== plan?.id)
  const automatic = progress.latest ? carriedPlace(progress.latest.order, progress.latest.next_place, draft.order) : 0
  const last = progress.latest?.last

  function change(next: PlanDraft) {
    setProblem(null)
    setDraft(next)
  }

  const hideSaved = (hidden: PlanHintKey[]) => plan && void hiding.run(
    () => write(planPath(plan.id, '/hidden-hints'), 'PUT', { revision: plan.revision, hidden }), savedHints.refresh,
  )

  function hide({ key, subject }: PlanHint) {
    if (inForm) setHiddenHere([...hiddenHere.filter((item) => !sameKey(item.key, key)), { key, subject }])
    else hideSaved([...savedHints.latest?.hidden ?? [], key])
  }

  function showHidden() {
    if (!inForm) return hideSaved([])
    setHiddenHere([])
    setKeepHidden(false)
  }

  function forgetHiding() {
    setHiddenHere([])
    setKeepHidden(true)
  }

  /** The form with the change of a hint. The changed line gets the focus, so that it is in sight. */
  function applyHint(next: PlanDraft, line: string) {
    change(next)
    window.setTimeout(() => section.current?.querySelector<HTMLElement>(`[data-line="${line}"] [data-field="sets"]`)?.focus())
  }

  /** Whether the form can be used. The first field that keeps it from that gets the focus. */
  function ready(): boolean {
    const found = draftProblem(draft)
    if (found) {
      setProblem(problemText(found))
      const target = found.code === 'empty' ? `[data-module="${found.module}"] [data-field="name"]`
        : found.code === 'order' ? '.own-places-add button' : `[data-line="${found.line}"] [data-field="${found.code === 'reps' ? 'reps' : 'name'}"]`
      section.current?.querySelector<HTMLElement>(target)?.focus()
      return false
    }
    // A number that is no number, such as 11 sets, is explained by the browser at its field.
    const invalid = [...(section.current?.querySelectorAll('input') ?? [])].find((field) => !field.validity.valid)
    if (invalid) {
      invalid.reportValidity()
      return false
    }
    setProblem(null)
    return true
  }

  function save(switchOn: boolean) {
    if (!ready()) return
    const body = planInput(draft, chosen, inForm ? hiddenHere : [])
    void action.run(async () => {
      if (!plan) return write<OwnPlan>('/plans', 'POST', { ...body, activate: switchOn })
      const result = await write<OwnPlan>(planPath(plan.id), 'PUT', { ...body, revision: plan.revision, keep_hidden: keepHidden || !changed })
      return switchOn ? write<OwnPlan>(planPath(plan.id, '/activate'), 'POST') : result
    }, (result) => {
      // The form stays open when the plan kept its revision, as with a new name.
      forgetHiding()
      savedHints.refresh()
      onSaved(result, switchOn)
    })
  }

  return (
    <div className="own-editor-area" hidden={hidden}>
      {pasting && (
        <PlanPaste replaces={!sameDraft(draft, newPlan())} onClose={() => setPasting(false)} onUse={(text) => {
          change(draftOfText(text, draft.name))
          setChosen(null)
          setPasting(false)
          window.setTimeout(() => section.current?.querySelector<HTMLElement>(text.ready ? '.own-save .primary' : '[aria-invalid="true"]')?.focus())
        }} />
      )}
      {choosing && (
        <PlanTemplatePicker library={library} note={plan && copy.templates.ofPlan(plan.name)} onUse={onTemplate} onPreview={onPreview} onClose={() => {
          setChoosing(false)
          window.setTimeout(() => section.current?.querySelector<HTMLElement>('[data-templates]')?.focus())
        }} />
      )}
      <section ref={section} className="panel editor-section own-editor" aria-labelledby="own-editor" hidden={pasting || choosing}>
        <header className="panel-heading">
          <h2 id="own-editor">{plan ? copy.form.edit(plan.name) : copy.form.new}</h2>
          <div className="actions">
            <button type="button" className="button secondary small" data-templates disabled={action.pending} onClick={() => setChoosing(true)}>
              <LayoutTemplate size={16} aria-hidden="true" />{copy.templates.open}
            </button>
            <button type="button" className="button secondary small" onClick={() => setPasting(true)}>
              <ClipboardPaste size={16} aria-hidden="true" />{copy.paste.open}
            </button>
          </div>
        </header>
        {/* What is typed while the plan is being saved would be lost with the form that follows. */}
        <div inert={action.pending}>
          <PlanForm draft={draft} library={library} onAdded={onAdded} onChange={change} onOrder={(next) => { setChosen(null); change(next) }} />
        </div>
        {hints.latest && (
          <PlanHintsPanel found={hints.latest} draft={draft} busy={hiding.pending || hints.data === null}
            onHide={hide} onShowHidden={showHidden} onUse={applyHint} />
        )}
        <Feedback text={hiding.error} error />
        <div className="own-save">
          <label>{copy.next.label}
            <select value={chosen ?? automatic} onChange={(event) => {
              const place = Number(event.currentTarget.value)
              setChosen(place === automatic ? null : place)
            }}>
              {draft.order.map((label, index) => (
                <option key={`${label}-${index}`} value={index}>
                  {copy.next.option(index + 1, label, draft.modules.find((module) => module.label === label)?.name.trim() || null)}
                </option>
              ))}
            </select>
          </label>
          <div className="actions">
            {plan?.active ? (
              <button type="button" className="button primary" disabled={action.pending || !dirty} onClick={() => save(false)}>
                <Save size={18} aria-hidden="true" />{copy.form.save}
              </button>
            ) : (
              <>
                <button type="button" className="button primary" disabled={action.pending} onClick={() => save(true)}>
                  <Save size={18} aria-hidden="true" />{copy.form.saveOn}
                </button>
                <button type="button" className="button secondary" disabled={action.pending || (plan !== null && !dirty)} onClick={() => save(false)}>
                  {copy.form.saveOnly}
                </button>
              </>
            )}
            <button type="button" className="button secondary" disabled={action.pending} onClick={() => { if (ready()) onPreview(previewOf(draft, plan?.id ?? null, chosen)) }}>
              <CalendarRange size={18} aria-hidden="true" />{copy.preview.open}
            </button>
            {plan && dirty && (
              <button type="button" className="button subtle" disabled={action.pending} onClick={() => { setChosen(null); forgetHiding(); change(saved) }}>{copy.form.discard}</button>
            )}
          </div>
          <p className="hint">
            {plan && progress.latest && (last?.module ? copy.next.last(last.module, formatDate(last.performed_on)) : copy.next.first)}
            {other && !plan?.active && ` ${copy.form.switchesOff(other.name)}`}
          </p>
          <Feedback text={problem ?? action.error} error />
        </div>
      </section>
    </div>
  )
}

function withSaved(list: OwnPlan[] | null, saved: OwnPlan | null) {
  if (!list || !saved) return list
  return list.some((plan) => plan.id === saved.id) ? list.map((plan) => plan.id === saved.id ? saved : plan) : [...list, saved]
}

export function MyPlanPage({ notify }: { notify: (text: string) => void }) {
  const plans = useResource<OwnPlan[]>('/plans')
  const library = useResource<Exercise[]>(libraryPath())
  const [added, setAdded] = useState<Exercise[]>([])
  // Undefined until the owner chooses: the plan that is on, else the first one.
  const [selected, setSelected] = useState<string | null | undefined>(undefined)
  // A template makes a new plan, so a saved one is never changed by it. The number gives each choice its own form.
  const [template, setTemplate] = useState<{ number: number; draft: PlanDraft } | null>(null)
  const [shownText, setShownText] = useState<{ name: string; text: string } | null>(null)
  const action = useAction()
  // The plan just saved, until the list is read again. Its form is there at once, so that what is typed next stays.
  const [justSaved, setJustSaved] = useState<OwnPlan | null>(null)
  const list = plans.pending ? withSaved(plans.latest, justSaved) : plans.latest
  const known = library.latest
  const shown = selected === null ? null
    : list?.find((plan) => plan.id === selected) ?? list?.find((plan) => plan.active) ?? list?.[0] ?? null
  const exercises = known ? [...known, ...added.filter((item) => !known.some((other) => other.id === item.id))] : null
  const unsaved = useRef(false)
  const [preview, setPreview] = useState<PreviewSubject | null>(null)
  // The button that opened the preview. It gets the focus back.
  const opener = useRef<Element | null>(null)

  function show(subject: PreviewSubject) {
    opener.current = document.activeElement
    setPreview(subject)
  }

  function closePreview() {
    setPreview(null)
    window.setTimeout(() => { if (opener.current instanceof HTMLElement) opener.current.focus() })
  }

  /** Another plan takes the place of the form, so unsaved entries are asked about first. */
  function open(id: string | null) {
    if (id !== null && id === shown?.id) return setPreview(null)
    if (unsaved.current && !window.confirm(copy.form.confirmDiscard)) return
    setPreview(null)
    setTemplate(null)
    setSelected(id)
  }

  function fillFrom(draft: PlanDraft) {
    if (unsaved.current && !window.confirm(copy.templates.confirmReplace)) return
    setTemplate((former) => ({ number: (former?.number ?? 0) + 1, draft }))
    setSelected(null)
    notify(copy.templates.filled(draft.name))
  }

  function done(text: string, saved: OwnPlan | null = null) {
    notify(text)
    setPreview(null)
    setJustSaved(saved)
    plans.refresh()
  }

  /** Another plan was switched on or removed. A form with unsaved entries stays on the page. */
  function keepForm(removed?: OwnPlan) {
    if (removed && removed.id === shown?.id) setSelected(undefined)
    else if (unsaved.current) setSelected(shown?.id ?? null)
  }

  return (
    <>
      <PageHeader title={copy.title} tabs={<PlanningTabs current={links.myPlan} />} />
      <p className="muted page-intro">{copy.intro}</p>
      {!list && <ResourceFeedback {...plans} />}
      {!exercises && list && <ResourceFeedback {...library} />}
      <Feedback text={action.error} error />
      {list && list.length > 0 && (
        <SavedPlans plans={list} selected={shown?.id ?? null} busy={action.pending || plans.pending} onOpen={(plan) => open(plan.id)} onNew={() => open(null)}
          onPreview={(plan) => show(previewOf(draftOf(plan), plan.id, null))}
          onSwitch={(plan) => void action.run(() => write<OwnPlan>(planPath(plan.id, plan.active ? '/deactivate' : '/activate'), 'POST'),
            () => { keepForm(); done(plan.active ? copy.list.switchedOff(plan.name) : copy.list.switchedOn(plan.name)) })}
          onRemove={(plan) => {
            if (!window.confirm(copy.list.confirmRemove(plan.name))) return
            void action.run(() => write(planPath(plan.id), 'DELETE'), () => { keepForm(plan); done(copy.list.removed(plan.name)) })
          }}
          onCopy={(plan) => void action.run(async () => {
            const { text } = await read<{ text: string }>(planPath(plan.id, '/text'))
            try {
              await navigator.clipboard.writeText(text)
              return null
            } catch {
              return text
            }
          }, (text) => { if (text === null) notify(copy.list.copied(plan.name)); else setShownText({ name: plan.name, text }) })} />
      )}
      {preview && <PlanPreviewPanel key={JSON.stringify(preview)} subject={preview} onClose={closePreview} />}
      {list && exercises && (
        <Editor key={shown ? `${shown.id}-${shown.revision}` : `new-${template?.number ?? 0}`} plan={shown} start={shown ? null : template?.draft ?? null}
          onTemplate={fillFrom} onPreview={show} hidden={preview !== null} plans={list} library={exercises} unsavedRef={unsaved}
          onAdded={(exercise) => setAdded((current) => [...current, exercise])}
          onSaved={(plan, switchedOn) => {
            setTemplate(null)
            setSelected(plan.id)
            done(switchedOn ? copy.form.savedOn(plan.name) : copy.form.saved(plan.name), plan)
            // What it is for comes next: the workout of its first module.
            if (switchedOn) navigate(links.nextWorkout)
          }} />
      )}
      {shown && !preview && hasTargets(shown) && <PlanTargetsPanel key={`${shown.id}-${shown.revision}-targets`} plan={shown} />}
      {shownText && (
        <Dialog title={copy.list.text(shownText.name)} onClose={() => setShownText(null)}>
          <p>{copy.list.notCopied}</p>
          <textarea rows={12} readOnly value={shownText.text} aria-label={copy.list.text(shownText.name)} onFocus={(event) => event.currentTarget.select()} />
        </Dialog>
      )}
    </>
  )
}
