import { messages } from './messages'

const apiPrefix = '/api/v1'

/** A refusal of the server. Any other error of a request means that there was no answer. */
export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

function getErrorMessage(body: unknown): string {
  if (!body || typeof body !== 'object' || !('detail' in body)) return messages.requestError
  if (typeof body.detail === 'string') return body.detail
  if (!Array.isArray(body.detail)) return messages.requestError

  const issues = body.detail.flatMap((issue: unknown) => {
    if (!issue || typeof issue !== 'object' || !('msg' in issue) || typeof issue.msg !== 'string') {
      return []
    }
    return [issue.msg.replace(/^Value error, /, '')]
  })
  return [...new Set(issues)].join(' ') || messages.requestError
}

function parsed(text: string): unknown {
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

async function send<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(apiPrefix + path, options)
  } catch (error) {
    if (options?.signal?.aborted) throw error
    throw new Error(messages.connectionError, { cause: error })
  }
  if (!response.ok) {
    const text = await response.text().catch(() => '')
    // This is how the frontend's proxy answers when the API behind it has stopped.
    const stopped = response.status >= 500 && !text.trim()
    throw new ApiError(stopped ? messages.connectionError : getErrorMessage(parsed(text)), response.status)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export function read<T>(path: string, signal?: AbortSignal, headers?: Record<string, string>): Promise<T> {
  return send<T>(path, { signal, headers })
}

export function write<T>(
  path: string, method: 'POST' | 'PUT' | 'DELETE', body?: unknown, signal?: AbortSignal, headers?: Record<string, string>,
): Promise<T> {
  return send<T>(path, {
    method,
    signal,
    headers: body === undefined ? headers : { 'Content-Type': 'application/json', ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

/** Workout history (AST CSV v2) and body measurements (AST body CSV v1) transfer separately. */
export const transferPaths = {
  workouts: '/transfer/workouts.csv',
  bodyMeasurements: '/transfer/body-measurements.csv',
} as const
export type TransferKind = keyof typeof transferPaths

export function csvExportUrl(kind: TransferKind): string {
  return apiPrefix + transferPaths[kind]
}

export function uploadCsv<T>(kind: TransferKind, file: File): Promise<T> {
  return send<T>(transferPaths[kind], { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: file })
}

/** Everything of the owner in one file, "AST data" version 1. */
export const dataExportUrl = `${apiPrefix}/transfer/data.json`

export function uploadData<T>(file: File, step: 'preview' | 'import'): Promise<T> {
  const path = step === 'preview' ? '/transfer/data/preview' : '/transfer/data'
  return send<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: file })
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : messages.requestError
}
