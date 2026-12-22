import { spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { MARKER_NAME, removeStoppedServerFolders } from '../e2e/server-folders'

let parent: string

beforeEach(() => {
  parent = mkdtempSync(join(tmpdir(), 'ast-server-folders-test-'))
})

afterEach(() => {
  rmSync(parent, { recursive: true, force: true })
})

/** The ID of a process that has ended. */
function stoppedPid(): number {
  const result = spawnSync(process.execPath, ['-e', ''])
  return result.pid as number
}

/** A process that is not a child of this one (so it never lingers unreaped) and ends after `milliseconds`. */
function detachedPid(milliseconds: number): number {
  const launcher = `const c = require('node:child_process').spawn(process.execPath, ['-e', 'setTimeout(() => {}, ${milliseconds})'], { detached: true, stdio: 'ignore' }); c.unref(); console.log(c.pid)`
  const result = spawnSync(process.execPath, ['-e', launcher], { encoding: 'utf8' })
  return Number(result.stdout.trim())
}

function folder(name: string, marker?: unknown): string {
  const path = join(parent, name)
  mkdirSync(path)
  writeFileSync(join(path, 'synthetic.sqlite3'), 'synthetic')
  if (marker !== undefined) {
    writeFileSync(join(path, MARKER_NAME), typeof marker === 'string' ? marker : JSON.stringify(marker))
  }
  return path
}

describe('removeStoppedServerFolders', () => {
  it('removes marked folders of stopped servers and keeps running ones', () => {
    const stoppedE2e = folder('ast-e2e-stopped', { pid: stoppedPid(), run_id: 'earlier' })
    const stoppedDemo = folder('ast-demo-stopped', { pid: stoppedPid(), run_id: null })
    const running = folder('ast-e2e-running', { pid: process.pid, run_id: 'other suite' })

    const sweep = removeStoppedServerFolders({ parent })

    expect(sweep.removed.sort()).toEqual([stoppedDemo, stoppedE2e].sort())
    expect(sweep.running).toEqual([{ path: running, ownRun: false }])
    expect(sweep.failed).toEqual([])
    expect(existsSync(stoppedE2e)).toBe(false)
    expect(existsSync(stoppedDemo)).toBe(false)
    expect(existsSync(running)).toBe(true)
  })

  it('never touches folders without a valid marker or with another name', () => {
    const kept = [
      folder('ast-e2e-without-marker'),
      folder('ast-e2e-broken-marker', '{not json'),
      folder('ast-e2e-no-pid', { run_id: 'x' }),
      folder('ast-e2e-bad-pid', { pid: -4, run_id: 'x' }),
      folder('ast-e2e-text-pid', { pid: '12', run_id: 'x' }),
      folder('other-tool-stopped', { pid: stoppedPid(), run_id: 'x' }),
    ]

    const sweep = removeStoppedServerFolders({ parent })

    expect(sweep).toEqual({ removed: [], running: [], failed: [] })
    for (const path of kept) expect(existsSync(path)).toBe(true)
  })

  it("waits for the servers of its own run to stop, and only for those", () => {
    const own = folder('ast-e2e-own', { pid: detachedPid(700), run_id: 'this run' })
    const other = folder('ast-demo-other', { pid: process.pid, run_id: 'another run' })

    const sweep = removeStoppedServerFolders({ parent, runId: 'this run', waitMs: 10_000 })

    expect(sweep.removed).toEqual([own])
    expect(sweep.running).toEqual([{ path: other, ownRun: false }])
    expect(existsSync(own)).toBe(false)
  })

  it('reports its own folder as running when the wait runs out', () => {
    const own = folder('ast-e2e-own', { pid: process.pid, run_id: 'this run' })

    const sweep = removeStoppedServerFolders({ parent, runId: 'this run', waitMs: 200 })

    expect(sweep.running).toEqual([{ path: own, ownRun: true }])
    expect(existsSync(own)).toBe(true)
  })

  it('returns an empty sweep for a missing folder', () => {
    expect(removeStoppedServerFolders({ parent: join(parent, 'missing') })).toEqual({
      removed: [],
      running: [],
      failed: [],
    })
  })
})
