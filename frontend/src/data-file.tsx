import { Download, Upload } from 'lucide-react'
import { useState } from 'react'
import { dataExportUrl, uploadData } from './api'
import { dateKey, formatDate } from './dates'
import { useAction } from './hooks'
import { messages } from './messages'
import { addedRows, dataLines } from './settings-format'
import type { DataImportResult } from './types'
import { Dialog, Feedback } from './ui'

const copy = messages.settings.data

/** The file is checked first, and the dialog says what would be added before anything is stored. */
function ImportDialog({ onClose, onImport }: {
  onClose: () => void
  onImport: (result: DataImportResult) => void
}) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<DataImportResult | null>(null)
  const action = useAction()
  const added = preview ? addedRows(preview) : 0
  const differs = preview !== null && dataLines(preview).some((line) => line.different > 0)

  function choose(chosen: File | null) {
    setFile(chosen)
    setPreview(null)
    if (chosen) void action.run(() => uploadData<DataImportResult>(chosen, 'preview'), setPreview)
  }

  return (
    <Dialog title={copy.importTitle} onClose={onClose} busy={action.pending}>
      <div className="dialog-form">
        <p className="muted">{copy.importHelp}</p>
        <label>{copy.file}
          <input type="file" accept=".json,application/json" disabled={action.pending}
            onChange={(event) => choose(event.currentTarget.files?.[0] ?? null)} />
        </label>
        {action.pending && <p className="loading" role="status">{copy.reading}</p>}
        {preview && (
          <>
            <p>{copy.exportedAt(formatDate(dateKey(new Date(preview.exported_at))))}</p>
            <div className="table-scroll" tabIndex={0} role="region" aria-label={copy.tableLabel}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">{copy.columns.what}</th>
                    <th scope="col">{copy.columns.rows}</th>
                    <th scope="col">{copy.columns.added}</th>
                    <th scope="col">{copy.columns.present}</th>
                    <th scope="col">{copy.columns.different}</th>
                  </tr>
                </thead>
                <tbody>
                  {dataLines(preview).map((line) => (
                    <tr key={line.table}>
                      <th scope="row">{line.label}</th><td>{line.rows}</td><td>{line.added}</td><td>{line.present}</td><td>{line.different}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="hint">{copy.presentHint}{differs && ` ${copy.differentHint}`}</p>
            {preview.other_names.length > 0 && (
              <p className="hint">{copy.otherNames(preview.other_names.map((item) => copy.otherName(item.name, item.here)).join(', '))}</p>
            )}
            {preview.other_muscles.length > 0 && <p className="hint">{copy.otherMuscles(preview.other_muscles.join(', '))}</p>}
            {added === 0 && <p role="status">{differs ? copy.nothingToAdd : copy.nothingNew}</p>}
          </>
        )}
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="button" className="button primary" disabled={!file || !added || action.pending} onClick={() => {
            if (file) void action.run(() => uploadData<DataImportResult>(file, 'import'), onImport)
          }}>{copy.confirm}</button>
        </div>
      </div>
    </Dialog>
  )
}

export function DataFile({ notify, onImport }: { notify: (text: string) => void; onImport: () => void }) {
  const [importing, setImporting] = useState(false)
  return (
    <section className="panel editor-section" aria-labelledby="settings-data">
      <h2 id="settings-data">{copy.title}</h2>
      <p className="muted settings-text">{copy.intro}</p>
      <div className="actions">
        <a className="button secondary" href={dataExportUrl} download><Download size={17} aria-hidden="true" />{copy.export}</a>
        <button type="button" className="button secondary" onClick={() => setImporting(true)}>
          <Upload size={17} aria-hidden="true" />{copy.import}
        </button>
      </div>
      <p className="hint settings-text">{copy.notBackup}</p>
      {importing && (
        <ImportDialog onClose={() => setImporting(false)} onImport={(result) => {
          setImporting(false)
          notify(copy.imported(dataLines(result).filter((line) => line.added > 0).map((line) => `${line.label.toLowerCase()} ${line.added}`).join(', ')))
          onImport()
        }} />
      )}
    </section>
  )
}
