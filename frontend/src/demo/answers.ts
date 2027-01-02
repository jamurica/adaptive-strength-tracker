import { copy } from './copy'

/** `demo/index.json`, written by demo/record.spec.ts. */
export interface DemoIndex {
  /** The day on which the clock of the demo stands. */
  today: string
  /** The goal that the bar opens. */
  goal: string
  /** The file of each prepared answer, by `requestKey`. */
  answers: Record<string, string>
  /** While the answers are being recorded every request goes to the backend instead. */
  live?: boolean
}

const api = '/api/v1'
const folder = 'demo/'
const libraryKey = 'GET /exercises?limit=500&q='
export const searchFile = 'search.json'
/** Only a workout that is about to be kept in the browser asks for it, and the demo keeps none. */
const logPath = '/log'

/** Requests with a body that compute and store nothing. Every other one is a change. tests/demo.test.ts compares them with the pages. */
export const computingPaths = ['/goals/preview', '/notation/sets', '/notebook/preview', '/plans/hints', '/plans/parse', '/plans/preview']

/** A short checksum (cyrb53) that tells the bodies of requests apart. */
export function checksum(text: string): string {
  let first = 0xdeadbeef
  let second = 0x41c6ce57
  for (const character of text) {
    const code = character.codePointAt(0)!
    first = Math.imul(first ^ code, 2654435761)
    second = Math.imul(second ^ code, 1597334677)
  }
  first = Math.imul(first ^ (first >>> 16), 2246822507) ^ Math.imul(second ^ (second >>> 13), 3266489909)
  second = Math.imul(second ^ (second >>> 16), 2246822507) ^ Math.imul(first ^ (first >>> 13), 3266489909)
  return (4294967296 * (2097151 & second) + (first >>> 0)).toString(16).padStart(14, '0')
}

/** The same request gives the same key, whatever the order of its parameters. */
export function requestKey(method: string, path: string, body: string | null = null): string {
  const [address, query = ''] = path.split('?')
  const parameters = new URLSearchParams(query)
  parameters.sort()
  return `${method} ${address}${query && `?${parameters}`}${body === null ? '' : `#${checksum(body)}`}`
}

/** As the backend reads a search (`personal_name_key`): small letters without marks, and single spaces. */
export function searchKey(text: string): string {
  return text.toLowerCase().replaceAll('ł', 'l').replaceAll('đ', 'd').replaceAll('ø', 'o').normalize('NFKD')
    .replace(/\p{M}/gu, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim()
}

const refusal = (text: string, status: number) => Response.json({ detail: text }, { status })

/** Answers the requests of the application from files. It never reaches a server of AST. */
export function demoFetch(index: DemoIndex, original: typeof fetch): typeof fetch {
  async function file(name: string, signal?: AbortSignal | null): Promise<Response> {
    try {
      const response = await original(folder + name, { signal })
      if (response.ok) return response
    } catch (error) {
      if (signal?.aborted) throw error
    }
    return refusal(copy.notLoaded, 503)
  }

  const prepared = (key: string, signal?: AbortSignal | null) => (
    Object.hasOwn(index.answers, key) ? file(index.answers[key], signal) : Promise.resolve(refusal(copy.notPrepared, 404))
  )

  async function search(words: string, limit: number, signal?: AbortSignal | null): Promise<Response> {
    const [results, library] = await Promise.all([file(searchFile, signal), prepared(libraryKey, signal)])
    if (!results.ok || !library.ok) return results.ok ? library : results
    const places = (await results.json() as Record<string, number[]>)[words]
    if (!places) return refusal(copy.notPrepared, 404)
    const exercises = await library.json() as unknown[]
    return Response.json(places.slice(0, limit).map((place) => exercises[place]))
  }

  return async (input, init) => {
    const address = String(input instanceof Request ? input.url : input)
    if (!address.startsWith(`${api}/`)) return original(input, init)
    const path = address.slice(api.length)
    const method = init?.method ?? 'GET'
    const body = typeof init?.body === 'string' ? init.body : null
    const [name, query] = path.split('?')
    if (name === logPath || (method !== 'GET' && !computingPaths.includes(name))) return refusal(copy.notSaved, 403)
    if (index.live) {
      return original(`${folder}live`, { method: 'POST', body: JSON.stringify({ method, path, body }), signal: init?.signal })
    }
    const parameters = new URLSearchParams(query)
    const words = name === '/exercises' ? searchKey(parameters.get('q') ?? '') : ''
    if (words) return search(words, Number(parameters.get('limit') ?? 500), init?.signal)
    return prepared(requestKey(method, path, body), init?.signal)
  }
}
