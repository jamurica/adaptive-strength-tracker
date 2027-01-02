import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { build } from 'vite'
import type { Rollup } from 'vite'
import { describe, expect, it, vi } from 'vitest'
import { computingPaths, demoFetch, requestKey, searchKey } from '../src/demo/answers'
import type { DemoIndex } from '../src/demo/answers'
import { copy } from '../src/demo/copy'

const root = fileURLToPath(new URL('../', import.meta.url))
const sources = readdirSync(`${root}src`).filter((name) => /\.tsx?$/.test(name))

async function built(mode: string) {
  const { output } = await build({ root, mode, logLevel: 'silent', build: { write: false } }) as Rollup.RollupOutput
  return {
    modules: output.flatMap((item) => item.type === 'chunk' ? Object.keys(item.modules).map((name) => name.replaceAll('\\', '/')) : []),
    text: output.map((item) => item.type === 'chunk' ? item.code : String(item.source)).join('\n'),
  }
}

describe('the ordinary build', () => {
  // The same questions to the build of the demo show that they would find something.
  it.each([['production', false], ['demo', true]])('mode %s has the demo: %s', { timeout: 60_000 }, async (mode, expected) => {
    const { modules, text } = await built(mode)
    expect(modules.some((name) => name.endsWith('/src/app.tsx'))).toBe(true)
    expect(modules.some((name) => name.includes('/src/demo/'))).toBe(expected)
    for (const trace of ['demo/index.json', 'demo-bar', copy.data, copy.notSaved, 'Content-Security-Policy']) {
      expect(text.includes(trace), trace).toBe(expected)
    }
    expect(text).not.toContain('Synthetic demo data')
  })

  it('has no file of the demo in its public folder', () => {
    expect(readdirSync(`${root}public`)).toEqual(['favicon.svg'])
  })
})

describe('the answers of the demo', () => {
  const index: DemoIndex = {
    today: '2026-12-16', goal: 'g',
    answers: { 'GET /goals?as_of=2026-12-16&b=1': 'goals.json', 'GET /exercises?limit=500&q=': 'library.json' },
  }
  const files: Record<string, unknown> = {
    'demo/goals.json': ['goal'], 'demo/library.json': ['bench', 'row', 'press'], 'demo/search.json': { 'bench pr': [2, 0], 'zolw': [1] },
  }
  const original = vi.fn((address: string) => Promise.resolve(address in files ? Response.json(files[address]) : new Response('', { status: 404 })))
  const ask = demoFetch(index, original as unknown as typeof fetch)
  const answer = async (path: string, options?: RequestInit) => {
    const response = await ask(`/api/v1${path}`, options)
    return [response.status, await response.json()]
  }

  it('come from the files, whatever the order of the parameters', async () => {
    expect(await answer('/goals?b=1&as_of=2026-12-16')).toEqual([200, ['goal']])
    expect(requestKey('GET', '/a?c=2&b=1')).toBe(requestKey('GET', '/a?b=1&c=2'))
    expect(requestKey('POST', '/a', '{"x":1}')).not.toBe(requestKey('POST', '/a', '{"x":2}'))
  })

  it('refuse what was not prepared and everything that would change something', async () => {
    original.mockClear()
    expect(await answer('/goals?as_of=2026-12-17')).toEqual([404, { detail: copy.notPrepared }])
    expect(await answer('/plans/hints', { method: 'POST', body: '{}' })).toEqual([404, { detail: copy.notPrepared }])
    for (const method of ['POST', 'PUT', 'DELETE']) {
      expect(await answer('/goals', { method })).toEqual([403, { detail: copy.notSaved }])
    }
    expect(await answer('/log')).toEqual([403, { detail: copy.notSaved }])
    expect(await answer('/transfer/workouts.csv', { method: 'POST', body: new Blob(['x']) })).toEqual([403, { detail: copy.notSaved }])
    expect(original).not.toHaveBeenCalled()
  })

  it('say when a file could not be loaded', async () => {
    const broken = demoFetch({ ...index, answers: { 'GET /goals': 'gone.json' } }, original as unknown as typeof fetch)
    expect(await (await broken('/api/v1/goals')).json()).toEqual({ detail: copy.notLoaded })
  })

  it('search the library with the prepared results', async () => {
    expect(await answer('/exercises?q=%20Bench-PR&limit=12')).toEqual([200, ['press', 'bench']])
    expect(await answer('/exercises?q=bench%20pr&limit=1')).toEqual([200, ['press']])
    expect(await answer('/exercises?q=%C5%BB%C3%B3%C5%82w&limit=8')).toEqual([200, ['row']])
    expect(await answer('/exercises?q=zzz&limit=8')).toEqual([404, { detail: copy.notPrepared }])
    expect(await answer('/exercises?q=&limit=500')).toEqual([200, ['bench', 'row', 'press']])
    expect(searchKey('  Łydki, (stojąc)  ')).toBe('lydki stojac')
  })

  it('know every request with a body that only computes', () => {
    const asked = sources.flatMap((name) => [...readFileSync(`${root}src/${name}`, 'utf8').matchAll(/usePreview<[^(]*>\('([^']+)'/g)].map((found) => found[1]))
    expect([...new Set(asked)].sort()).toEqual(computingPaths)
    const calls = sources.flatMap((name) => [...readFileSync(`${root}src/${name}`, 'utf8').matchAll(/usePreview<[^(]*>\(/g)])
    expect(calls).toHaveLength(asked.length + 1) // hooks.ts defines it.
  })
})
