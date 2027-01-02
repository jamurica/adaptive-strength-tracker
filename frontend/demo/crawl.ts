import type { Page } from '@playwright/test'

/**
 * Goes through the demo as a curious visitor: every page that some page links to, and on each page every
 * choice of every list and every button. It knows nothing about single pages, so a new page or a new
 * list is found by itself. What leads to no request is tried a few times and then left alone.
 */

/** Something on a page that can be used. A group of pressed buttons is a list, like a select. */
interface Control {
  id: string
  /** The same control on another page of this kind, or in another row. */
  kind: string
  place: string
  list: boolean
  options: number
  /** The chosen option. */
  chosen: number
}

interface Sight {
  /** How many requests the page has made since it was loaded, and how many of them only read. */
  made: number
  read: number
  text: string
  hash: string
  links: string[]
  downloads: string[]
  controls: Control[]
}

/** One step from the page as it opens: a button, or an option of a list. */
interface Step { id: string; option: number | null }

/** The combinations that were tried on a page. */
type States = Set<string>

export interface CrawlOptions {
  onPage: (page: Page, route: string) => Promise<void> | void
  /** Only open the pages, without using what is on them. */
  lookOnly?: boolean
}

declare global {
  /** Counted in the page itself (`hurry` in site.ts), so that a step is one question to the browser. */
  interface Window { crawl: { made: number; read: number; open: number } }
}

const wait = (page: Page, time: number) => page.evaluate((ms) => new Promise<void>((resolve) => setTimeout(resolve, ms)), time)
const mostStates = 600
/** The same button in many rows, such as one that removes a set. */
const mostOfAKind = 30

export const kindOfRoute = (route: string) => route.replace(/[0-9a-f]{8}-[0-9a-f-]{27}/g, ':id').replace(/\d{4}-\d{2}-\d{2}$/, ':day').replace(/\d{4}-\d{2}$/, ':month').replace(/(?<=\/year\/)\d{4}$/, ':year')

/** Waits until the page has every answer, and returns what is on it. Null: it still waits. Runs in the browser. */
async function lookAround(): Promise<Sight | null> {
  const count = window.crawl
  // Twice in a row, because an answer can lead to the next question.
  for (let round = 0, quiet = 0; quiet < 2; round += 1) {
    await new Promise((resolve) => setTimeout(resolve, 15))
    quiet = count.open === 0 && !document.querySelector('.loading, .demo-wait') ? quiet + 1 : 0
    if (round > 700) return null
  }
  const main = document.querySelector('main')!
  const place = (element: Element) => {
    const parts = []
    for (let at: Element | null = element; at && at !== main; at = at.parentElement) {
      parts.unshift([at.tagName.toLowerCase(), ...at.classList].join('.'))
    }
    return parts.join('>')
  }
  const label = (element: Element) => (
    element.getAttribute('aria-label') ?? element.closest('label')?.childNodes[0]?.textContent ?? element.textContent ?? ''
  ).trim().slice(0, 60).replace(/\d+/g, '0')
  const counts = new Map<string, number>()
  const controls: Control[] = []
  const add = (element: Element, list: boolean, options = 0, chosen = -1) => {
    const where = place(element)
    const kind = `${where}|${label(element)}`
    const number = counts.get(kind) ?? 0
    counts.set(kind, number + 1)
    element.setAttribute('data-crawl', `${kind}|${number}`)
    controls.push({ id: `${kind}|${number}`, kind, place: where, list, options, chosen })
  }
  const usable = 'select:enabled, .segmented[role=group], button:enabled, summary, input[type=radio]:enabled, input[type=checkbox]:enabled'
  for (const element of main.querySelectorAll(usable)) {
    if (!element.checkVisibility() || element.closest('.demo-note')) continue
    if (element instanceof HTMLSelectElement) add(element, true, element.options.length, element.selectedIndex)
    else if (element.matches('.segmented')) {
      const buttons = [...element.querySelectorAll('button')]
      add(element, true, buttons.length, buttons.findIndex((button) => button.ariaPressed === 'true'))
    } else if (!element.closest('.segmented[role=group]')) add(element, false)
  }
  return {
    made: count.made,
    read: count.read,
    text: main.innerText,
    hash: window.location.hash,
    links: [...document.querySelectorAll('a[href^="#/"]')].map((link) => link.getAttribute('href')!),
    downloads: [...document.querySelectorAll('a[download]')].map((link) => link.getAttribute('href')!),
    controls,
  }
}

function useControl({ id, option }: Step): boolean {
  const element = [...document.querySelectorAll('[data-crawl]')].find((item) => item.getAttribute('data-crawl') === id)
  if (!element) return false
  if (option === null) (element as HTMLElement).click()
  else if (element instanceof HTMLSelectElement) {
    if (!element.options[option] || element.options[option].disabled) return false
    element.selectedIndex = option
    element.dispatchEvent(new Event('change', { bubbles: true }))
  } else element.querySelectorAll('button')[option]?.click()
  return true
}

export class Crawler {
  readonly seen = new Set<string>()
  readonly downloads = new Set<string>()
  /** Milliseconds by kind of page, to see where the time goes. */
  readonly times = new Map<string, number>()
  private readonly queue: string[] = []
  private readonly tried = new Map<string, number>()
  private readonly asking = new Set<string>()
  private readonly options: CrawlOptions
  private dayFound = false

  constructor(start: string[], options: CrawlOptions) {
    this.options = options
    start.forEach((route) => this.find(route))
  }

  /** The pages share the work, and what one of them learned about a control. */
  async run(pages: Page[]) {
    let busy = 0
    await Promise.all(pages.map(async (page) => {
      for (;;) {
        const route = this.queue.shift()
        if (route === undefined) {
          if (busy === 0) return
          await wait(page, 50)
          continue
        }
        busy += 1
        const begun = Date.now()
        await this.visit(page, route)
        const kind = kindOfRoute(route)
        this.times.set(kind, (this.times.get(kind) ?? 0) + Date.now() - begun)
        busy -= 1
      }
    }))
  }

  private find(route: string) {
    if (this.seen.has(route)) return
    // A year links to each of its days, and all of them use the same two answers.
    if (kindOfRoute(route).endsWith('/:day')) {
      if (this.dayFound) return
      this.dayFound = true
    }
    this.seen.add(route)
    this.queue.push(route)
  }

  private async look(page: Page): Promise<Sight> {
    const sight = await page.evaluate(lookAround)
    if (!sight) throw new Error(`${page.url()} is still loading`)
    if (sight.hash.startsWith('#/')) sight.links.forEach((link) => this.find(link))
    sight.downloads.forEach((link) => this.downloads.add(link))
    return sight
  }

  private async open(page: Page, route: string, trail: Step[] = []): Promise<Sight> {
    // Another address in between, so that the page starts from the beginning.
    await page.evaluate(async (hash) => {
      window.location.hash = '#/nowhere'
      await new Promise((resolve) => setTimeout(resolve, 5))
      window.location.hash = hash
    }, route)
    let sight = await this.look(page)
    if (sight.hash !== route) throw new Error(`${route} did not open, but ${sight.hash}`)
    for (const step of trail) sight = (await this.use(page, step, sight)).sight
    return sight
  }

  private async use(page: Page, step: Step, before: Sight) {
    const done = await page.evaluate(useControl, step)
    const sight = await this.look(page)
    // A list in a form changes what the form sends. Only one that chooses what a page reads is a filter.
    // A list that leads to another page, such as from the calendar to the year, filters nothing either.
    return { done, sight, asked: step.option === null ? sight.made > before.made : sight.hash === before.hash && sight.read > before.read }
  }

  private async visit(page: Page, route: string) {
    const sight = await this.open(page, route)
    await this.options.onPage(page, route)
    if (this.options.lookOnly) return
    const states: States = new Set()
    await this.lists(page, route, [], sight, new Set(), states)
    if (!this.worth(route, sight, new Set()).length) return
    await this.open(page, route)
    await this.buttons(page, route, [], sight, states)
  }

  private learn(route: string, control: Control, asked: boolean) {
    for (const name of [control.kind, control.place].map((value) => `${kindOfRoute(route)} ${value}`)) {
      this.tried.set(name, (this.tried.get(name) ?? 0) + 1)
      if (asked) this.asking.add(name)
    }
  }

  private asks(route: string, control: Control) {
    return this.asking.has(`${kindOfRoute(route)} ${control.kind}`)
  }

  private unknown(route: string, control: Control) {
    const times = (value: string) => this.tried.get(`${kindOfRoute(route)} ${value}`) ?? 0
    return !this.asks(route, control) && times(control.kind) < 2
      && times(control.place) < (this.asking.has(`${kindOfRoute(route)} ${control.place}`) ? 40 : 8)
  }

  private worthUsing(route: string, control: Control) {
    const times = this.tried.get(`${kindOfRoute(route)} ${control.kind}`) ?? 0
    return !control.list && (this.asks(route, control) ? times < mostOfAKind : this.unknown(route, control))
  }

  private worth(route: string, sight: Sight, known: Set<string>) {
    return sight.controls.filter((item) => !known.has(item.id) && this.worthUsing(route, item))
  }

  /** Every combination of the lists that lead to a request. */
  private async lists(page: Page, route: string, trail: Step[], now: Sight, done: Set<string>, states: States) {
    let sight = now
    for (const control of sight.controls.filter((item) => item.list && !done.has(item.id) && this.unknown(route, item))) {
      for (let option = 0; option < Math.min(control.options, 4) && this.unknown(route, control); option += 1) {
        const result = await this.use(page, { id: control.id, option }, sight)
        sight = result.sight
        if (result.done) this.learn(route, control, result.asked)
      }
      sight = await this.open(page, route, trail)
    }
    const next = sight.controls.find((item) => item.list && !done.has(item.id) && this.asks(route, item))
    if (!next) return
    for (let option = 0; option < next.options; option += 1) {
      const step = { id: next.id, option }
      let result = await this.use(page, step, sight)
      if (!result.done) {
        // An earlier choice has taken this list away.
        result = await this.use(page, step, await this.open(page, route, trail))
      }
      if (!result.done) continue
      const chosen = new Map(result.sight.controls.filter((item) => item.list).map((item) => [item.id, item.chosen]))
      // A choice can set another list back, such as the gym when the plan is left. That list is then open again.
      const kept = trail.filter(({ id, option: wanted }) => !chosen.has(id) || chosen.get(id) === wanted).map(({ id }) => id)
      const fixed = new Set([...[...done].filter((id) => !trail.some((item) => item.id === id)), ...kept, next.id])
      const state = JSON.stringify([[...chosen], [...fixed].sort()])
      if (states.has(state)) continue
      states.add(state)
      if (states.size > mostStates) throw new Error(`${route} has more than ${mostStates} combinations of its lists`)
      await this.lists(page, route, [...trail, step], result.sight, fixed, states)
    }
  }

  /** Every button, and what appears after it. */
  private async buttons(page: Page, route: string, trail: Step[], before: Sight, states: States, known = new Set<string>()) {
    let clean = true
    let now = before
    for (const control of before.controls) {
      if (known.has(control.id) || !this.worthUsing(route, control)) continue
      if (!clean) now = await this.open(page, route, trail)
      const step = { id: control.id, option: null }
      const { done, sight, asked } = await this.use(page, step, now)
      now = sight
      if (!done) { clean = false; continue }
      this.learn(route, control, asked)
      clean = sight.hash === before.hash && sight.text === before.text && sight.controls.length === before.controls.length
      if (clean || sight.hash !== before.hash) continue
      const old = new Set([...known, ...before.controls.map((item) => item.id)])
      if (trail.length < 2 && sight.controls.some((item) => !old.has(item.id))) {
        // New data can make new combinations with the lists that were there before.
        await this.lists(page, route, [...trail, step], sight, asked ? new Set() : old, states)
        if (!this.worth(route, sight, old).length) { clean = false; continue }
        await this.open(page, route, [...trail, step])
        await this.buttons(page, route, [...trail, step], sight, states, old)
      }
    }
  }
}
