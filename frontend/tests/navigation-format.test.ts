import { describe, expect, it } from 'vitest'
import { links } from '../src/navigation'
import { currentPage } from '../src/navigation-format'

const entries = [
  { href: links.dashboard, label: 'Dashboard' },
  { href: links.history, label: 'History', section: '#/history/' },
  { href: links.nextWorkout, label: 'Next workout', section: links.progression },
  { href: links.library, label: 'Exercise library' },
]

describe('the name on the button of the menu', () => {
  it('is that of the entry, also on a page below it', () => {
    for (const [route, name] of [
      [links.dashboard, 'Dashboard'], [links.history, 'History'], [links.month('2026-12'), 'History'], [links.year('2026'), 'History'],
      [links.myPlan, 'Next workout'], [links.library, 'Exercise library'],
    ]) expect(currentPage(route, entries)).toBe(name)
  })

  it('is there for a page that no entry marks', () => {
    expect(currentPage(links.workoutNew, entries)).toBe('Enter workout')
    expect(currentPage(links.workout('1'), entries)).toBe('Edit workout')
    expect(currentPage(links.records('1'), entries)).toBe('Exercise library')
    expect(currentPage('#/nowhere', entries)).toBe('Page unavailable')
  })
})
