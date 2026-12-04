import { useEffect, useState } from 'react'
import { errorMessage, read } from './api'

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
    error: current?.error ?? null,
    pending: path !== null && current === null,
    refresh: () => setRevision((value) => value + 1),
  }
}

export function useAction() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run<T>(action: () => Promise<T>, onSuccess: (value: T) => void) {
    if (pending) return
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
