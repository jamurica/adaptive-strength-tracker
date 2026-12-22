import { readdirSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

/**
 * Temporary folders of the API servers that Playwright starts (scripts/server_lifecycle.py). On
 * Windows Playwright stops its servers with `taskkill /T /F`, which runs no cleanup in Python, so
 * the folder is removed from Playwright's own process once its server has stopped.
 *
 * Only folders that carry the marker are touched. A folder whose server still runs belongs to
 * another suite running at the same time and is kept. A reused process ID only keeps a folder
 * longer, never removes a live one.
 */
export const SERVER_FOLDER_PREFIXES = ['ast-e2e-', 'ast-demo-'] as const
export const MARKER_NAME = 'ast-server.json'
export const RUN_ID_VARIABLE = 'AST_E2E_RUN_ID'

export interface ServerFolderSweep {
  removed: string[]
  /** Folders whose server still runs; `ownRun` when it belongs to `runId`. */
  running: { path: string; ownRun: boolean }[]
  /** Folders that could not be removed, with the reason. */
  failed: { path: string; reason: string }[]
}

export interface SweepOptions {
  /** The folder to search. Defaults to the system temporary folder. */
  parent?: string
  /** Wait until the servers of this run have stopped, at most `waitMs`. */
  runId?: string
  waitMs?: number
}

interface Marker {
  pid: number
  runId: string | null
}

export function isProcessRunning(pid: number): boolean {
  try {
    process.kill(pid, 0)
    return true
  } catch (error) {
    // EPERM: the process exists, but belongs to someone else.
    return (error as NodeJS.ErrnoException).code === 'EPERM'
  }
}

function readMarker(folder: string): Marker | null {
  try {
    const value: unknown = JSON.parse(readFileSync(join(folder, MARKER_NAME), 'utf8'))
    if (typeof value !== 'object' || value === null) return null
    const { pid, run_id: runId } = value as { pid?: unknown; run_id?: unknown }
    if (typeof pid !== 'number' || !Number.isInteger(pid) || pid <= 0) return null
    return { pid, runId: typeof runId === 'string' ? runId : null }
  } catch {
    return null
  }
}

/** Synchronous, so that it can run in a process `exit` handler. */
function sleep(milliseconds: number): void {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, milliseconds)
}

function waitForExit(pid: number, waitMs: number): boolean {
  const deadline = Date.now() + waitMs
  while (isProcessRunning(pid)) {
    if (Date.now() >= deadline) return false
    sleep(100)
  }
  return true
}

/** Remove the marked server folders whose server has stopped. */
export function removeStoppedServerFolders(options: SweepOptions = {}): ServerFolderSweep {
  const parent = options.parent ?? tmpdir()
  const sweep: ServerFolderSweep = { removed: [], running: [], failed: [] }
  let entries: string[]
  try {
    entries = readdirSync(parent)
  } catch {
    return sweep
  }
  for (const name of entries) {
    if (!SERVER_FOLDER_PREFIXES.some((prefix) => name.startsWith(prefix))) continue
    const folder = join(parent, name)
    const marker = readMarker(folder)
    if (marker === null) continue
    const ownRun = options.runId !== undefined && marker.runId === options.runId
    const stopped = ownRun ? waitForExit(marker.pid, options.waitMs ?? 0) : !isProcessRunning(marker.pid)
    if (!stopped) {
      sweep.running.push({ path: folder, ownRun })
      continue
    }
    try {
      // Retries: Windows may hold the database file for a moment after its process has ended.
      rmSync(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 })
      sweep.removed.push(folder)
    } catch (error) {
      sweep.failed.push({ path: folder, reason: (error as Error).message })
    }
  }
  return sweep
}
