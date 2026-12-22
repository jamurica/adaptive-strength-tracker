import { removeStoppedServerFolders, RUN_ID_VARIABLE, type ServerFolderSweep } from './server-folders'

/**
 * Runs in Playwright's main process, after the web servers have started. It removes the folders of
 * earlier runs that were aborted, and removes this run's folders when the process exits. A global
 * teardown would be too early: Playwright stops the web servers after it.
 */
export default function globalSetup(): void {
  warn(removeStoppedServerFolders())
  const runId = process.env[RUN_ID_VARIABLE]
  process.once('exit', () => warn(removeStoppedServerFolders({ runId, waitMs: 10_000 })))
}

function warn({ running, failed }: ServerFolderSweep): void {
  for (const { path, reason } of failed) console.warn(`Could not remove test server folder ${path}: ${reason}`)
  for (const { path, ownRun } of running) {
    if (ownRun) console.warn(`Test server folder ${path} is still in use after the run`)
  }
}
