import { AlertCircle, X } from 'lucide-react'
import { useContext, useEffect, useId, useRef } from 'react'
import type { ReactNode } from 'react'
import { FeedbackNote } from './feedback-note'
import { usePageTitle } from './hooks'
import { messages } from './messages'

export function PageHeader({ title, tabs, children }: { title: string; tabs?: ReactNode; children?: ReactNode }) {
  usePageTitle(title)
  return (
    <header className="page-heading">
      <h1>{title}</h1>
      {tabs}
      {children && <div className="actions">{children}</div>}
    </header>
  )
}

/** Links between the views of one page. Each view is its own route, so these are links, not ARIA tabs. */
export function ViewTabs({ label, tabs, current }: {
  label: string
  tabs: { href: string; label: string }[]
  current: string
}) {
  return (
    <nav className="segmented view-tabs" aria-label={label}>
      {tabs.map((tab) => (
        <a key={tab.href} href={tab.href} aria-current={current === tab.href ? 'page' : undefined}>{tab.label}</a>
      ))}
    </nav>
  )
}

export function Feedback({ text, error = false }: { text: string | null; error?: boolean }) {
  const note = useContext(FeedbackNote)(text ?? '')
  if (!text) return null
  if (note) return note
  return (
    <p className={error ? 'feedback feedback-error' : 'feedback'} role={error ? 'alert' : 'status'}>
      {error && <AlertCircle size={18} aria-hidden="true" />}
      {text}
    </p>
  )
}

export function ResourceFeedback({
  pending, error, refresh,
}: {
  pending: boolean
  error: string | null
  refresh: () => void
}) {
  const note = useContext(FeedbackNote)(error ?? '')
  if (pending) return <p className="loading" role="status">{messages.loading}</p>
  if (error === null) return null
  // What no second attempt would change.
  if (note) return note
  return (
    <div className="resource-error">
      <Feedback text={error} error />
      <button type="button" className="button secondary" onClick={refresh}>{messages.retry}</button>
    </div>
  )
}

/** Where the keyboard starts in a dialog: the first field, or without one the button that changes nothing. */
function firstPlace(dialog: HTMLDialogElement): HTMLElement | null {
  return dialog.querySelector<HTMLElement>('input:enabled, select:enabled, textarea:enabled')
    ?? dialog.querySelector<HTMLElement>('.actions button.secondary:enabled')
}

export function Dialog({
  title, onClose, children, busy = false, wide = false,
}: {
  title: string
  onClose: () => void
  children: ReactNode
  busy?: boolean
  wide?: boolean
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useEffect(() => {
    const element = dialog.current
    const before = document.activeElement
    if (element) {
      element.showModal()
      // The browser takes the first button, which is Close. React asks for autoFocus before the dialog is open.
      firstPlace(element)?.focus()
    }
    return () => {
      element?.close()
      // The keyboard goes on where the dialog was opened, unless closing it has put the focus somewhere.
      if (document.activeElement === document.body && before instanceof HTMLElement && before.isConnected) before.focus()
    }
  }, [])
  return (
    <dialog
      className={wide ? 'dialog wide' : 'dialog'}
      ref={dialog}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault()
        if (!busy) onClose()
      }}
    >
      <header className="panel-heading">
        <h2 id={titleId}>{title}</h2>
        <button type="button" className="icon-button" aria-label={messages.close} disabled={busy} onClick={onClose}>
          <X size={20} aria-hidden="true" />
        </button>
      </header>
      {children}
    </dialog>
  )
}

export function Options({ labels }: { labels: Record<string, string> }) {
  return Object.entries(labels).map(([value, label]) => <option key={value} value={value}>{label}</option>)
}
