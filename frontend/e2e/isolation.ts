import type { TestInfo } from '@playwright/test'

/**
 * All projects, retries and repeats (`--repeat-each`) of one run share one test database. A slot is
 * a number that no other execution of the same test in that run has, so names, dates and years
 * derived from it never collide.
 */
export function runSlot(testInfo: TestInfo): number {
  const projects = testInfo.config.projects.map((project) => project.name)
  const attempts = testInfo.project.retries + 1
  return (testInfo.repeatEachIndex * attempts + testInfo.retry) * projects.length
    + projects.indexOf(testInfo.project.name)
}

/** A readable, unique suffix for synthetic names: project, repeat and attempt. */
export function runLabel(testInfo: TestInfo): string {
  return `${testInfo.project.name} ${testInfo.repeatEachIndex + 1}-${testInfo.retry + 1}`
}
