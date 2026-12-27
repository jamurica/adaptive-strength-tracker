import { EyeOff } from 'lucide-react'
import { useRef, useState } from 'react'
import { messages } from './messages'
import type { PlanDraft } from './plan-draft'
import { afterText, hintSubject, hintText, optionText, previewLines, withHint } from './plan-hints-format'
import type { PlanHint, PlanHints } from './types'
import { Dialog } from './ui'

const text = messages.myPlan.hints

/** The module after the change. Only the button puts it into the form, and nothing is saved here. */
function HintPreview({ hint, draft, onUse, onClose }: {
  hint: PlanHint
  draft: PlanDraft
  onUse: (draft: PlanDraft, line: string) => void
  onClose: () => void
}) {
  const [chosen, setChosen] = useState(0)
  const option = hint.options[chosen]
  const module = draft.modules.find((item) => item.label === option.module)
  return (
    <Dialog title={text.preview} onClose={onClose}>
      <p>{hintText(hint)}</p>
      <label>{text.choose}
        <select value={chosen} disabled={hint.options.length === 1} onChange={(event) => setChosen(Number(event.currentTarget.value))}>
          {hint.options.map((item, index) => <option key={index} value={index}>{optionText(draft, hint, item)}</option>)}
        </select>
      </label>
      <h3>{text.module(option.module, module?.name.trim() ?? '')}</h3>
      <ol className="hint-preview">
        {previewLines(draft, hint, option).map((line) => (
          <li key={line.key} data-changed={line.change === null ? undefined : true}>
            <strong>{line.name}</strong><span className="muted">{line.detail}</span>{line.change !== null && <span>{line.change}</span>}
          </li>
        ))}
      </ol>
      <p>{option.after ? afterText(hint, option.after) : text.loadsGo}</p>
      <p className="muted">{text.notSaved}</p>
      <div className="actions">
        <button type="button" className="button primary" onClick={() => {
          const changed = withHint(draft, hint, option)
          if (changed) onUse(changed.draft, changed.line.key)
          else onClose()
        }}>{text.use}</button>
        <button type="button" className="button secondary" onClick={onClose}>{text.cancel}</button>
      </div>
    </Dialog>
  )
}

/** The hints for pasted text, only to read. In the form each one offers its change. */
export function PlanHintsNote({ found }: { found: PlanHints }) {
  if (found.hints.length === 0) return null
  return (
    <section className="own-hints" aria-labelledby="own-hints-note">
      <h3 id="own-hints-note">{text.title}</h3>
      <p className="hint">{text.intro} {text.inForm}</p>
      <ul>{found.hints.map((hint) => <li key={JSON.stringify(hint.key)}><p>{hintText(hint)}</p></li>)}</ul>
    </section>
  )
}

/**
 * At most three hints. Each can be hidden, and none of them changes or stops anything by itself. The
 * button that hides or shows them goes away, so the focus moves to the heading.
 */
export function PlanHintsPanel({ found, draft, busy, onHide, onShowHidden, onUse }: {
  found: PlanHints
  draft: PlanDraft
  /** The hints are from before the last change of the form, or are being hidden. */
  busy: boolean
  onHide: (hint: PlanHint) => void
  onShowHidden: () => void
  /** The form with the change, and the line that changed. */
  onUse: (draft: PlanDraft, line: string) => void
}) {
  const [open, setOpen] = useState<PlanHint | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  if (found.hints.length === 0 && found.hidden_now === 0) return null
  return (
    <section className="own-hints" aria-labelledby="own-hints">
      <h3 id="own-hints" ref={heading} tabIndex={-1}>{text.title}</h3>
      <p className="hint">{text.intro}</p>
      {found.hints.length > 0 && (
        <ul>
          {found.hints.map((hint) => (
            <li key={JSON.stringify(hint.key)}>
              <p>{hintText(hint)}{hint.options.length === 0 && ` ${text.full}`}</p>
              <span className="actions">
                {hint.options.length > 0 && (
                  <button type="button" className="button secondary small" aria-label={text.seeFor(hintSubject(hint))} disabled={busy} onClick={() => setOpen(hint)}>{text.see}</button>
                )}
                <button type="button" className="button subtle small" aria-label={text.hideFor(hintSubject(hint))} disabled={busy} onClick={() => { heading.current?.focus(); onHide(hint) }}>
                  <EyeOff size={16} aria-hidden="true" />{text.hide}
                </button>
              </span>
            </li>
          ))}
        </ul>
      )}
      {found.without_muscles.length > 0 && <p className="hint">{text.withoutMuscles(found.without_muscles.join(', '))}</p>}
      {found.hidden_now > 0 && (
        <p className="hint own-hints-hidden">{text.hidden(found.hidden_now)}
          <button type="button" className="button subtle small" disabled={busy} onClick={() => { heading.current?.focus(); onShowHidden() }}>{text.showHidden}</button>
        </p>
      )}
      {open && <HintPreview hint={open} draft={draft} onClose={() => setOpen(null)} onUse={(changed, line) => { setOpen(null); onUse(changed, line) }} />}
    </section>
  )
}
