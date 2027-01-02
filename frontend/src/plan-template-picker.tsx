import { CalendarRange } from 'lucide-react'
import { useEffect, useMemo, useRef } from 'react'
import { messages } from './messages'
import type { LibraryEntry, PlanDraft } from './plan-draft'
import { previewOf } from './plan-preview-format'
import type { PreviewSubject } from './plan-preview-format'
import { draftOfTemplate, planTemplates, setsOf } from './plan-templates'

const copy = messages.myPlan.templates

/** Ready plans, each with its modules, sets and whom it is for. Choosing one only fills in the form. */
export function PlanTemplatePicker({ library, note, onUse, onPreview, onClose }: {
  library: LibraryEntry[]
  /** What becomes of the plan that is open now. */
  note: string | null
  onUse: (draft: PlanDraft) => void
  onPreview: (subject: PreviewSubject) => void
  onClose: () => void
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus(), [])
  const plans = useMemo(() => planTemplates.map((template) => ({ template, draft: draftOfTemplate(template, library) })), [library])
  return (
    <section className="panel editor-section plan-templates" aria-labelledby="plan-templates">
      <header className="panel-heading">
        <h2 id="plan-templates" tabIndex={-1} ref={heading}>{copy.title}</h2>
        <button type="button" className="button secondary small" onClick={onClose}>{messages.cancel}</button>
      </header>
      <p>{copy.intro}</p>
      <p className="hint">{copy.heuristic}{note && ` ${note}`}</p>
      <ul className="plan-template-list">
        {plans.map(({ template, draft }) => {
          const text = copy.plans[template.id]
          return (
            <li key={template.id} aria-labelledby={`template-${template.id}`}>
              <h3 id={`template-${template.id}`}>{text.name}</h3>
              <p>{text.forWhom}</p>
              <p className="muted">{copy.size(template.modules.length, setsOf(template.modules.flatMap((module) => module.items)))}</p>
              <div className="plan-template-modules">
                {template.modules.map((module, index) => (
                  <div key={module.label} className="plan-read-module">
                    <h4>{copy.module(module.label, text.modules[index], setsOf(module.items))}</h4>
                    <ol>
                      {draft.modules[index].lines.map((line) => (
                        <li key={line.key}><span>{line.text}</span><span className="muted">{copy.line(line.sets, line.reps)}</span></li>
                      ))}
                    </ol>
                  </div>
                ))}
              </div>
              <div className="actions">
                <button type="button" className="button primary" aria-label={copy.useOf(text.name)} onClick={() => onUse(draft)}>{copy.use}</button>
                <button type="button" className="button secondary" aria-label={messages.myPlan.preview.openOf(text.name)}
                  onClick={() => onPreview(previewOf(draft, null, null, template.modules.length))}>
                  <CalendarRange size={18} aria-hidden="true" />{messages.myPlan.preview.open}
                </button>
              </div>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
