import { Pencil, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { write } from './api'
import { useAction, useResource } from './hooks'
import { messages } from './messages'
import { namesMatching } from './settings-format'
import type { RememberedName } from './types'
import { Dialog, Feedback, ResourceFeedback } from './ui'
import { ExercisePicker } from './workout'

const copy = messages.settings.names
/** From so many names on, a field to find one is worth its place. */
const SEARCH_FROM = 8

const pathOf = (name: RememberedName) => `/notebook/names/${encodeURIComponent(name.id)}`

function ExerciseDialog({ name, onClose, onSave }: {
  name: RememberedName
  onClose: () => void
  onSave: (name: RememberedName) => void
}) {
  const action = useAction()
  return (
    <Dialog title={copy.changeTitle(name.name)} onClose={onClose} busy={action.pending}>
      <p className="muted">{copy.now(name.exercise.name)}</p>
      <ExercisePicker catalogOnly enterPicks onPick={(exercise) => {
        void action.run(() => write<RememberedName>(pathOf(name), 'PUT', { exercise_id: exercise.id }), onSave)
      }} />
      <Feedback text={action.error} error />
    </Dialog>
  )
}

/** `focused` moves the focus here, for a link that leads to the names and not to the whole page. */
export function RememberedNames({ notify, focused }: { notify: (text: string) => void; focused: boolean }) {
  const names = useResource<RememberedName[]>('/notebook/names')
  const [query, setQuery] = useState('')
  const [editing, setEditing] = useState<RememberedName | null>(null)
  const action = useAction()
  const heading = useRef<HTMLHeadingElement>(null)
  const shown = names.latest
  const ready = shown !== null
  useEffect(() => {
    if (!focused || !ready) return
    heading.current?.focus({ preventScroll: true })
    heading.current?.scrollIntoView({ block: 'start' })
  }, [focused, ready])

  const found = namesMatching(shown ?? [], query)
  return (
    <section className="panel editor-section" aria-labelledby="settings-names">
      <h2 id="settings-names" ref={heading} tabIndex={-1}>{copy.title}</h2>
      <p className="muted">{copy.intro}</p>
      {!shown && <ResourceFeedback {...names} />}
      {shown && shown.length >= SEARCH_FROM && (
        <label className="settings-search">{copy.search}
          <input type="search" value={query} onChange={(event) => setQuery(event.currentTarget.value)} />
        </label>
      )}
      {shown?.length === 0 && <p className="muted">{copy.empty}</p>}
      {shown && shown.length > 0 && found.length === 0 && <p className="muted" role="status">{copy.noMatch}</p>}
      {found.length > 0 && (
        <ul className="settings-list" aria-label={copy.title}>
          {found.map((name) => (
            <li key={name.id}>
              <span className="settings-name">
                <strong>{name.name}</strong>
                <span>{name.exercise.name}</span>
                {name.catalog_exercise && name.catalog_exercise.id !== name.exercise.id && (
                  <span className="hint">{copy.catalogKnows(name.catalog_exercise.name)}</span>
                )}
              </span>
              <span className="actions">
                <button type="button" className="icon-button" aria-label={copy.change(name.name)}
                  onClick={() => setEditing(name)}><Pencil size={17} aria-hidden="true" /></button>
                <button type="button" className="icon-button" disabled={action.pending} aria-label={copy.remove(name.name)}
                  onClick={() => {
                    void action.run(() => write<void>(pathOf(name), 'DELETE'), () => {
                      notify(copy.removed(name.name))
                      names.refresh()
                    })
                  }}><Trash2 size={17} aria-hidden="true" /></button>
              </span>
            </li>
          ))}
        </ul>
      )}
      <Feedback text={action.error} error />
      {editing && (
        <ExerciseDialog name={editing} onClose={() => setEditing(null)} onSave={(saved) => {
          notify(copy.changed(saved.name, saved.exercise.name))
          setEditing(null)
          names.refresh()
        }} />
      )}
    </section>
  )
}
