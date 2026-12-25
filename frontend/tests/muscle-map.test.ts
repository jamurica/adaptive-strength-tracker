import { describe, expect, it } from 'vitest'
import { effortParts, mapLegend, mapPeriodText, periodTotal, regionLabel, regionStates } from '../src/analytics-format'
import { bodyRegions, bodyViews, regionShapes } from '../src/body-shapes'
import { labels } from '../src/messages'
import type { MapRegion, MapRules } from '../src/types'

const rules: MapRules = { version: 'ast-muscle-map-v2', moderate_from: 10, high_above: 20, effort_rir_limit: 4 }

// Synthetic region.
function region(changes: Partial<MapRegion> = {}): MapRegion {
  return {
    region: 'chest', views: ['front'], level: 'low', sets: 10, sessions: 2,
    weighted_sets: 9.5, weighted_sets_per_week: 9.5,
    effort: { within_limit: 6, above_limit: 1, not_recorded: 3 }, muscles: [], exercises: [], ...changes,
  }
}

describe('body figure', () => {
  it('draws every region at least once and names it', () => {
    const drawn = bodyViews.flatMap((view) => regionShapes[view].map((shape) => shape.region))
    expect(new Set(drawn)).toEqual(new Set(bodyRegions))
    expect(Object.keys(labels.bodyRegion)).toEqual([...bodyRegions])
  })
})

describe('muscle map text', () => {
  it('takes the legend thresholds from the response', () => {
    expect(mapLegend(rules)).toEqual([
      { level: 'none', text: 'None: 0' },
      { level: 'low', text: 'Low: under 10' },
      { level: 'moderate', text: 'Moderate: 10 to 20' },
      { level: 'high', text: 'High: over 20' },
    ])
    expect(mapLegend({ ...rules, moderate_from: 7.5, high_above: 15 }).map((item) => item.text)).toEqual([
      'None: 0', 'Low: under 7.5', 'Moderate: 7.5 to 15', 'High: over 15',
    ])
    // Equal limits: only that value is moderate.
    expect(mapLegend({ ...rules, high_above: 10 }).map((item) => item.text)).toEqual([
      'None: 0', 'Low: under 10', 'Moderate: 10', 'High: over 10',
    ])
  })

  it('names a region with its value and level in words', () => {
    expect(regionLabel(region())).toBe('Chest: 9.5 weighted sets per week, low')
    expect(regionStates([region({ region: 'lats', level: 'none', weighted_sets_per_week: 0 })]).lats)
      .toEqual({ level: 'none', label: 'Lats: 0 weighted sets per week, none' })
  })

  it('splits sets by RIR and keeps a missing RIR apart', () => {
    expect(effortParts(region().effort, rules)).toEqual([
      { label: 'RIR 4 or less', sets: 6 },
      { label: 'RIR over 4', sets: 1 },
      { label: 'RIR not recorded', sets: 3 },
    ])
  })

  it('says that 28 days are weekly averages', () => {
    const period = { kind: '7', start: '2026-12-04', end: '2026-12-10', days: 7, complete: true } as const
    expect(mapPeriodText(period)).toBe('Dec 4, 2026 – Dec 10, 2026.')
    expect(mapPeriodText({ ...period, kind: '28', start: '2026-11-13', days: 28 }))
      .toBe('Nov 13, 2026 – Dec 10, 2026. Values are averages per week over 4 weeks.')
  })

  it('labels sums over 28 days as such, and sums over a week as before', () => {
    const period = { kind: '7', start: '2026-12-04', end: '2026-12-10', days: 7, complete: true } as const
    expect(periodTotal('Weighted sets', period)).toBe('Weighted sets')
    expect(periodTotal('Weighted sets', { ...period, kind: 'week', days: 4, complete: false })).toBe('Weighted sets')
    expect(periodTotal('Direct sets', { ...period, kind: '28', start: '2026-11-13', days: 28 }))
      .toBe('Direct sets in 28 days')
  })
})
