import { Download, Pencil, Plus, Ruler, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { csvExportUrl, write } from './api'
import { CsvImportDialog } from './csv-import'
import { dateKey, formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { circumferenceFields } from './types'
import type { BodyMeasurement, BodyMeasurementInput, CircumferenceField } from './types'
import { Dialog, Feedback, PageHeader, ResourceFeedback } from './ui'

const copy = messages.bodyPage
type NumberField = 'body_mass_kg' | CircumferenceField
type MeasurementDraft = { measured_on: string; notes: string } & Record<NumberField, string>

const numberFields: NumberField[] = ['body_mass_kg', ...circumferenceFields]

function measurementDraft(existing?: BodyMeasurement): MeasurementDraft {
  const values = Object.fromEntries(numberFields.map((field) => {
    const value = existing?.[field]
    return [field, value === null || value === undefined ? '' : String(value)]
  })) as Record<NumberField, string>
  return { ...values, measured_on: existing?.measured_on ?? dateKey(new Date()), notes: existing?.notes ?? '' }
}

function measurementInput(draft: MeasurementDraft): BodyMeasurementInput {
  const values = Object.fromEntries(numberFields.map((field) => {
    const text = draft[field].trim()
    return [field, text === '' ? null : Number(text)]
  })) as Record<NumberField, number | null>
  return { ...values, measured_on: draft.measured_on, notes: draft.notes.trim() || null }
}

function MeasurementDialog({
  existing, onClose, onSave,
}: {
  existing?: BodyMeasurement
  onClose: () => void
  onSave: (measurement: BodyMeasurement) => void
}) {
  const [draft, setDraft] = useState(() => measurementDraft(existing))
  const [validation, setValidation] = useState<string | null>(null)
  const action = useAction()

  function update(field: keyof MeasurementDraft, value: string) {
    setDraft((current) => ({ ...current, [field]: value }))
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload = measurementInput(draft)
    if (numberFields.every((field) => payload[field] === null)) {
      setValidation(copy.required)
      return
    }
    setValidation(null)
    void action.run(
      () => existing
        ? write<BodyMeasurement>(`/body-measurements/${existing.id}`, 'PUT', payload)
        : write<BodyMeasurement>('/body-measurements', 'POST', payload),
      onSave,
    )
  }

  return (
    <Dialog title={existing ? copy.edit : copy.add} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={save}>
        <fieldset className="field-grid" disabled={action.pending}>
          <label>{copy.date}
            <input type="date" required value={draft.measured_on} onChange={(event) => update('measured_on', event.currentTarget.value)} />
          </label>
          <label>{copy.bodyMass}
            <input type="number" min="0.1" max="500" step="any" inputMode="decimal" value={draft.body_mass_kg}
              onChange={(event) => update('body_mass_kg', event.currentTarget.value)} />
          </label>
          <fieldset className="field-grid full-width">
            <legend className="field-legend">{copy.circumferences}</legend>
            {circumferenceFields.map((field) => (
              <label key={field}>{labels.circumference[field]}
                <input type="number" min="0.1" max="300" step="any" inputMode="decimal" value={draft[field]}
                  onChange={(event) => update(field, event.currentTarget.value)} />
              </label>
            ))}
          </fieldset>
          <label className="full-width">{copy.notes}
            <textarea rows={2} value={draft.notes} onChange={(event) => update('notes', event.currentTarget.value)} />
          </label>
        </fieldset>
        <Feedback text={validation ?? action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={action.pending}>{action.pending ? messages.saving : copy.save}</button>
        </div>
      </form>
    </Dialog>
  )
}

function DeleteMeasurementDialog({
  measurement, onClose, onDelete,
}: {
  measurement: BodyMeasurement
  onClose: () => void
  onDelete: () => void
}) {
  const action = useAction()
  return (
    <Dialog title={copy.delete} onClose={onClose} busy={action.pending}>
      <p className="muted">{copy.deleteWarning(formatDate(measurement.measured_on))}</p>
      <Feedback text={action.error} error />
      <div className="actions end">
        <button className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
        <button className="button danger" disabled={action.pending}
          onClick={() => void action.run(() => write<void>(`/body-measurements/${measurement.id}`, 'DELETE'), onDelete)}>
          {copy.delete}
        </button>
      </div>
    </Dialog>
  )
}

export function BodyMeasurementsPage({ notify }: { notify: (message: string) => void }) {
  const resource = useResource<BodyMeasurement[]>('/body-measurements')
  const [editing, setEditing] = useState<BodyMeasurement | 'new' | null>(null)
  const [deleting, setDeleting] = useState<BodyMeasurement | null>(null)
  const [importing, setImporting] = useState(false)

  return (
    <>
      <PageHeader title={messages.bodyMeasurements}>
        <button className="button secondary" onClick={() => setImporting(true)}><Upload size={17} aria-hidden="true" />{copy.importCsv}</button>
        <a className="button secondary" href={csvExportUrl('bodyMeasurements')} download><Download size={17} aria-hidden="true" />{copy.exportCsv}</a>
        <button className="button primary" onClick={() => setEditing('new')}><Plus size={18} aria-hidden="true" />{copy.add}</button>
      </PageHeader>
      <p className="muted page-intro">{copy.policy}</p>
      <ResourceFeedback {...resource} />
      {resource.data && (resource.data.length === 0 ? (
        <div className="panel empty-state"><Ruler size={26} aria-hidden="true" /><p>{copy.empty}</p></div>
      ) : (
        <ul className="collection-grid">
          {resource.data.map((measurement) => {
            const date = formatDate(measurement.measured_on)
            return (
              <li className="panel collection-card" key={measurement.id}>
                <div className="panel-heading">
                  <h2><time dateTime={measurement.measured_on}>{date}</time></h2>
                  <div className="actions">
                    <button className="icon-button" aria-label={copy.editLabel(date)} onClick={() => setEditing(measurement)}>
                      <Pencil size={17} aria-hidden="true" />
                    </button>
                    <button className="icon-button" aria-label={copy.deleteLabel(date)} onClick={() => setDeleting(measurement)}>
                      <Trash2 size={17} aria-hidden="true" />
                    </button>
                  </div>
                </div>
                <dl className="description-list">
                  {measurement.body_mass_kg !== null && (
                    <div><dt>{copy.bodyMass}</dt><dd>{copy.massDisplay(measurement.body_mass_kg)}</dd></div>
                  )}
                  {circumferenceFields.map((field) => {
                    const value = measurement[field]
                    return value !== null && (
                      <div key={field}><dt>{labels.circumference[field]}</dt><dd>{copy.lengthDisplay(value)}</dd></div>
                    )
                  })}
                  {measurement.notes && <div><dt>{copy.notes}</dt><dd>{measurement.notes}</dd></div>}
                </dl>
              </li>
            )
          })}
        </ul>
      ))}
      {editing && (
        <MeasurementDialog existing={editing === 'new' ? undefined : editing} onClose={() => setEditing(null)}
          onSave={(measurement) => {
            notify(copy.saved(formatDate(measurement.measured_on)))
            setEditing(null)
            resource.refresh()
          }} />
      )}
      {importing && (
        <CsvImportDialog kind="bodyMeasurements" title={copy.importCsv} help={copy.csvHelp} fileLabel={copy.csvFile}
          onClose={() => setImporting(false)} onImport={(result) => {
            setImporting(false)
            resource.refresh()
            notify(copy.imported(result.created, result.skipped))
          }} />
      )}
      {deleting && (
        <DeleteMeasurementDialog measurement={deleting} onClose={() => setDeleting(null)} onDelete={() => {
          notify(copy.deleted(formatDate(deleting.measured_on)))
          setDeleting(null)
          resource.refresh()
        }} />
      )}
    </>
  )
}
