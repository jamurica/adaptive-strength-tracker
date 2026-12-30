import { describe, expect, it } from 'vitest'
import { cardioDraft, distanceText, draftValues, durationText, paceText, valuesText } from '../src/cardio-format'

describe('cardio values', () => {
  it('writes a time with the parts that it has', () => {
    expect([1500, 320, 3930, 4800, 45].map(durationText)).toEqual(['25 min', '5 min 20 s', '1 h 5 min 30 s', '1 h 20 min', '45 s'])
  })

  it('writes metres in the pool and kilometres elsewhere', () => {
    expect(distanceText(1500, 'pool')).toBe('1500 m')
    expect(distanceText(1200, 'treadmill')).toBe('1.2 km')
    expect(distanceText(800, 'run')).toBe('800 m')
  })

  it('writes the pace in its own unit', () => {
    expect(paceText({ value: 250, unit: 'per_100_m' })).toBe('4:10 min/100 m')
    expect(paceText({ value: 267, unit: 'per_km' })).toBe('4:27 min/km')
    expect(paceText({ value: 305, unit: 'per_km' })).toBe('5:05 min/km')
    expect(paceText({ value: 15, unit: 'km_per_hour' })).toBe('15 km/h')
    expect(valuesText({ duration_s: 1500, distance_m: 600, pace: { value: 250, unit: 'per_100_m' } }, 'pool')).toBe('25 min · 600 m · 4:10 min/100 m')
    expect(valuesText({ duration_s: 1500, distance_m: null, pace: null }, 'run')).toBe('25 min')
  })

  it('fills the fields and reads them back', () => {
    for (const [duration, distance, kind] of [[3930, 600, 'pool'], [320, 1234, 'run'], [null, 5000, 'bike'], [1500, null, null]] as const) {
      expect(draftValues(cardioDraft(duration, distance, kind), kind)).toEqual({ duration_s: duration, distance_m: distance })
    }
    expect(draftValues({ hours: '', minutes: '90', seconds: '', distance: '0' }, 'run')).toEqual({ duration_s: 5400, distance_m: null })
    // The preview of the notebook has no form that would refuse a part of a second.
    expect(draftValues({ hours: '', minutes: '1', seconds: '1.6', distance: '1.2345' }, 'run')).toEqual({ duration_s: 62, distance_m: 1235 })
  })
})
