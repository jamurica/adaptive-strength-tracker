import { ArrowDown, ArrowUp, Printer } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { usePreview } from './hooks'
import { messages } from './messages'
import {
  basisText, emptyLines, loadChanges, missingLines, perWeekChoices, previewModules, previewSentence, scenarios, targetLines, weeksOff,
} from './plan-preview-format'
import type { PreviewCell, PreviewModule, PreviewSubject } from './plan-preview-format'
import type { PlanPreview, PreviewScenario } from './types'
import { ResourceFeedback } from './ui'

const text = messages.myPlan.preview

function Cell({ cell }: { cell: PreviewCell }) {
  const Arrow = cell.change === 'harder' ? ArrowUp : ArrowDown
  return (
    <div className="preview-cell" data-change={cell.change ?? undefined}>
      <span>{cell.value}{cell.change && <><Arrow size={14} aria-hidden="true" /><span className="sr-only"> {text[cell.change]}</span></>}</span>
      {cell.notes.map((note) => <small key={note}>{note}</small>)}
    </div>
  )
}

function ModuleTable({ module, off }: { module: PreviewModule; off: number[] }) {
  return (
    <section className="preview-module">
      <h3>{text.module(module.title)}</h3>
      <div className="table-scroll" role="region" tabIndex={0} aria-label={text.tableLabel(module.title)}>
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">{text.exercise}</th>
              {module.rows[0]?.weeks.map((_, index) => (
                <th key={index} scope="col">{text.week(index + 1)}{off.includes(index + 1) && ` ${text.off}`}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {module.rows.map((row) => (
              <tr key={row.key}>
                <th scope="row">{row.name}<span>{row.size}</span></th>
                {row.weeks.map((cells, index) => <td key={index}>{cells.map((cell) => <Cell key={cell.workout} cell={cell} />)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function Found({ preview }: { preview: PlanPreview }) {
  const changes = loadChanges(preview)
  const targets = targetLines(preview)
  const missing = missingLines(preview)
  const empty = emptyLines(preview)
  const off = weeksOff(preview)
  return (
    <>
      <p className="preview-sentence">{previewSentence(preview)}</p>
      {previewModules(preview).map((module) => <ModuleTable key={module.label} module={module} off={off} />)}
      <p className="hint">{text.legend} {basisText(preview)}</p>
      {(missing.length > 0 || empty.length > 0) && (
        <section className="preview-list" aria-labelledby="preview-missing">
          <h3 id="preview-missing">{text.missing}</h3>
          <ul>
            {missing.map(({ name, why }) => <li key={name}><strong>{name}</strong> {why}</li>)}
            {empty.map((line) => <li key={line}>{line}</li>)}
          </ul>
          {missing.length > 0 && <p>{text.missingHelp}</p>}
        </section>
      )}
      {(changes.lines.length > 0 || changes.unchanged.length > 0) && (
        <section className="preview-list" aria-labelledby="preview-changes">
          <h3 id="preview-changes">{text.changes}</h3>
          <ul>{changes.lines.map(({ key, name, steps }) => <li key={key}><strong>{name}</strong> {steps.join(' · ')}</li>)}</ul>
          {changes.unchanged.length > 0 && <p>{text.unchanged(changes.unchanged.join(', '), changes.lighter)}</p>}
        </section>
      )}
      {targets.length > 0 && (
        <section className="preview-list" aria-labelledby="preview-targets">
          <h3 id="preview-targets">{text.targets}</h3>
          <ul>{targets.map(({ aim, result }) => <li key={aim}>{aim} – <strong>{result}</strong></li>)}</ul>
        </section>
      )}
    </>
  )
}

/** A plan over 8 weeks by the rules of Next workout, on an assumption that the owner chooses. It saves nothing. */
export function PlanPreviewPanel({ subject, onClose }: { subject: PreviewSubject; onClose: () => void }) {
  const [perWeek, setPerWeek] = useState(subject.perWeek)
  const [scenario, setScenario] = useState<PreviewScenario>('as_aimed')
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus(), [])
  const found = usePreview<PlanPreview>('/plans/preview', { ...subject.plan, per_week: perWeek, scenario })
  return (
    <section className="panel editor-section plan-preview" aria-labelledby="plan-preview" aria-busy={found.pending}>
      <header className="panel-heading">
        <h2 id="plan-preview" tabIndex={-1} ref={heading}>{text.title(subject.name)}</h2>
        <div className="actions screen-only">
          <button type="button" className="button secondary small" disabled={!found.data} onClick={() => window.print()}>
            <Printer size={16} aria-hidden="true" />{text.print}
          </button>
          <button type="button" className="button secondary small" onClick={onClose}>{text.close}</button>
        </div>
      </header>
      <div className="preview-choices screen-only">
        <label>{text.perWeek}
          <select value={perWeek} onChange={(event) => setPerWeek(Number(event.currentTarget.value))}>
            {perWeekChoices.map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
        <label>{text.scenario}
          <select value={scenario} onChange={(event) => setScenario(event.currentTarget.value as PreviewScenario)}>
            {scenarios.map((value) => <option key={value} value={value}>{text.scenarios[value]}</option>)}
          </select>
        </label>
      </div>
      {/* The tables of the former choice would stand under the new one, so they go at once. */}
      {found.data ? <Found preview={found.data} />
        : found.error ? <ResourceFeedback {...found} /> : <p className="loading" role="status">{text.pending}</p>}
    </section>
  )
}
