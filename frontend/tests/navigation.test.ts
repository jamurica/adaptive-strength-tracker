import { afterEach, describe, expect, it, vi } from 'vitest'
import { askBeforeLeaving, links, navigate, staysOnPage } from '../src/navigation'

const event = { oldURL: 'http://127.0.0.1:5173/#/workouts/new' }

function browser(answer: boolean) {
  const confirm = vi.fn(() => answer)
  const pushState = vi.fn()
  vi.stubGlobal('window', { confirm, history: { pushState }, location: { hash: '' } })
  return { confirm, pushState }
}

afterEach(() => {
  browser(true)
  navigate('#/')
  vi.unstubAllGlobals()
})

describe('leaving a page with unsaved entries', () => {
  it('asks nothing while there is nothing to lose', () => {
    const { confirm } = browser(false)
    expect(staysOnPage(event)).toBe(false)
    expect(confirm).not.toHaveBeenCalled()
  })

  it('stays and restores the address when the answer is no', () => {
    const { pushState } = browser(false)
    askBeforeLeaving('Lose them?')
    expect(staysOnPage(event)).toBe(true)
    expect(pushState).toHaveBeenCalledWith(null, '', event.oldURL)
    // The entries are still there, so the next link asks again.
    expect(staysOnPage(event)).toBe(true)
  })

  it('leaves once the loss is accepted, and never asks about its own steps', () => {
    const { confirm, pushState } = browser(true)
    askBeforeLeaving('Lose them?')
    expect(staysOnPage(event)).toBe(false)
    askBeforeLeaving('Lose them?')
    navigate(links.history)
    expect(staysOnPage(event)).toBe(false)
    expect(confirm).toHaveBeenCalledTimes(1)
    expect(pushState).not.toHaveBeenCalled()
  })
})

it('addresses the result of the workouts just saved', () => {
  expect(links.historySaved(['a-1', 'b-2'])).toBe('#/history/saved/a-1,b-2')
})
