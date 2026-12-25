import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { errorMessage, read, write } from './api'
import { messages } from './messages'
import { askBeforeLeaving } from './navigation'

interface Resource<T> {
  data: T | null
  error: string | null
}

export function useResource<T>(path: string | null, delay = 0) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<(Resource<T> & { path: string; revision: number }) | null>(null)

  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    const timeout = window.setTimeout(async () => {
      try {
        const data = await read<T>(path, controller.signal)
        if (!controller.signal.aborted) setResult({ path, revision, data, error: null })
      } catch (error) {
        if (!controller.signal.aborted) {
          setResult({ path, revision, data: null, error: errorMessage(error) })
        }
      }
    }, delay)
    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [path, delay, revision])

  const current = result?.path === path && result.revision === revision ? result : null
  return {
    data: current?.data ?? null,
    /** The last result, also while a newer one is pending, so a page can keep its content and focus. */
    latest: path === null ? null : result?.data ?? null,
    error: current?.error ?? null,
    pending: path !== null && current === null,
    refresh: () => setRevision((value) => value + 1),
  }
}

/**
 * The result of a POST that computes without storing anything, such as a notation preview. It is
 * requested again, after `delay` milliseconds, whenever the body changes; a null body requests nothing.
 *
 * `data` is the result for the current body only. `latest` is the last successful result while a
 * body is given, also while a newer one is pending, so a page can keep its form mounted and focused.
 */
export function usePreview<T>(path: string, body: unknown, delay = 0) {
  const key = body === null ? null : JSON.stringify(body)
  const [result, setResult] = useState<(Resource<T> & { key: string }) | null>(null)
  const [latest, setLatest] = useState<T | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (key === null) return
    const controller = new AbortController()
    const timeout = window.setTimeout(async () => {
      try {
        const data = await write<T>(path, 'POST', JSON.parse(key), controller.signal)
        if (!controller.signal.aborted) {
          setResult({ key, data, error: null })
          setLatest(data)
        }
      } catch (error) {
        if (!controller.signal.aborted) setResult({ key, data: null, error: errorMessage(error) })
      }
    }, delay)
    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [path, key, delay, attempt])

  const current = result?.key === key ? result : null
  return {
    data: current?.data ?? null,
    latest: key === null ? null : current?.data ?? latest,
    error: current?.error ?? null,
    pending: key !== null && current === null,
    /** Asks again for the same body: after an error, or when the stored data may have changed. */
    refresh: () => {
      setResult(null)
      setAttempt((value) => value + 1)
    },
  }
}

/** Asks before entries that are not saved are lost: by a link, the Back button, a reload or closing the tab. */
export function useUnsavedEntries(unsaved: boolean) {
  useEffect(() => {
    if (!unsaved) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    askBeforeLeaving(messages.leaveUnsaved)
    window.addEventListener('beforeunload', warn)
    return () => {
      askBeforeLeaving(null)
      window.removeEventListener('beforeunload', warn)
    }
  }, [unsaved])
}

/** The title of the browser tab, which is also the name of a printed page. */
export function usePageTitle(title: string) {
  useEffect(() => { document.title = messages.pageTitle(title) }, [title])
}

/** The layout with the navigation on top (styles.css): a phone, also held sideways. */
export const NARROW = '(max-width: 55.99rem)'

/** Follows a media query, for the few differences between screens that are not only a matter of style. */
export function useMediaQuery(query: string): boolean {
  const subscribe = useCallback((change: () => void) => {
    const list = window.matchMedia(query)
    list.addEventListener('change', change)
    return () => list.removeEventListener('change', change)
  }, [query])
  return useSyncExternalStore(subscribe, () => window.matchMedia(query).matches)
}

export function useAction() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // The button is disabled meanwhile and loses the focus. After a failure it is needed again.
  const button = useRef<Element | null>(null)
  useEffect(() => {
    if (pending || button.current === null) return
    if (error !== null && document.activeElement === document.body && button.current instanceof HTMLElement) button.current.focus()
    button.current = null
  }, [pending, error])

  async function run<T>(action: () => Promise<T>, onSuccess: (value: T) => void) {
    if (pending) return
    button.current = document.activeElement
    setPending(true)
    setError(null)
    try {
      const value = await action()
      onSuccess(value)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return { pending, error, run }
}
