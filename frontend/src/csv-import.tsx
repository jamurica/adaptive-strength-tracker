import { useState } from 'react'
import type { FormEvent } from 'react'
import { uploadCsv } from './api'
import type { TransferKind } from './api'
import { useAction } from './hooks'
import { messages } from './messages'
import type { TransferResult } from './types'
import { Dialog, Feedback } from './ui'

/** Uploads one AST CSV export. Workout and body-measurement files use separate endpoints. */
export function CsvImportDialog({
  kind, title, help, fileLabel, onClose, onImport,
}: {
  kind: TransferKind
  title: string
  help: string
  fileLabel: string
  onClose: () => void
  onImport: (result: TransferResult) => void
}) {
  const [file, setFile] = useState<File | null>(null)
  const action = useAction()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (file) void action.run(() => uploadCsv<TransferResult>(kind, file), onImport)
  }

  return (
    <Dialog title={title} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={submit}>
        <p className="muted">{help}</p>
        <label>
          {fileLabel}
          <input type="file" accept=".csv,text/csv" required disabled={action.pending}
            onChange={(event) => setFile(event.currentTarget.files?.[0] ?? null)} />
        </label>
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" onClick={onClose} disabled={action.pending}>{messages.cancel}</button>
          <button type="submit" className="button primary" disabled={!file || action.pending}>
            {action.pending ? messages.saving : title}
          </button>
        </div>
      </form>
    </Dialog>
  )
}
