import { fileURLToPath } from 'node:url'
import type { Page } from '@playwright/test'
import { links } from '../src/navigation'

const apiPort = process.env.AST_E2E_API_PORT || 8540
/** The backend on the database of the demo, for the recording and to compare with. */
export const backend = `http://127.0.0.1:${apiPort}`
export const api = `${backend}/api/v1`
export const site = fileURLToPath(new URL('../dist-demo/', import.meta.url))
/** What the recording found, for the tests. It is no part of the published files, and a next run keeps it. */
export const routesFile = fileURLToPath(new URL('../node_modules/.ast-demo/routes.json', import.meta.url))

/** The pages of src/navigation.ts that stand on their own. The others need an identity, so links lead to them. */
export const startRoutes = Object.values(links).filter((link) => typeof link === 'string')

/** Pages that no link leads to, because they come after something was saved. */
export async function examples(): Promise<Partial<Record<keyof typeof links, string>>> {
  const workouts = await (await fetch(`${api}/workouts`)).json() as { id: string; status: string }[]
  return { historySaved: links.historySaved([workouts.find((item) => item.status === 'completed')!.id]) }
}

/** The pages with an identity that nobody has opened: each needs a link or an example. */
export function unreachedPages(seen: Iterable<string>): string[] {
  const routes = [...seen]
  return Object.entries(links).flatMap(([name, link]) => {
    if (typeof link === 'string') return []
    const address = (link as (value: unknown) => string)(name === 'historySaved' ? ['SAMPLE'] : 'SAMPLE')
    const pattern = new RegExp(`^${address.replace('SAMPLE', '[^/]+')}$`)
    return routes.some((route) => pattern.test(route)) ? [] : [name]
  })
}

/** Timers do not wait longer than necessary, nothing prints, and the page counts its requests for the crawler. */
export async function hurry(page: Page) {
  await page.addInitScript(() => {
    const later = window.setTimeout.bind(window)
    window.setTimeout = ((work: TimerHandler, time = 0, ...values: unknown[]) => later(work, Math.min(time, 25), ...values)) as typeof window.setTimeout
    window.print = () => {}
    const count = { made: 0, read: 0, open: 0 }
    window.crawl = count
    const ask = window.fetch.bind(window)
    window.fetch = async (address, options) => {
      count.made += 1
      const live = typeof options?.body === 'string' ? JSON.parse(options.body) as { method: string; path: string } : null
      // The lists of a preview choose what it reads. Its plan is only too long for an address.
      if (!live || live.method === 'GET' || live.path === '/plans/preview') count.read += 1
      count.open += 1
      try {
        const response = await ask(address, options)
        await response.clone().arrayBuffer()
        return response
      } finally {
        // After the page has read the answer and shown it.
        later(() => { count.open -= 1 }, 10)
      }
    }
  })
  // "Leave this page?" Yes. Nothing can be lost or deleted in the demo.
  page.on('dialog', (dialog) => void dialog.accept().catch(() => {}))
}
