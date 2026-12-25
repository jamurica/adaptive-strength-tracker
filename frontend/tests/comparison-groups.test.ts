import { describe, expect, it } from 'vitest'
import { entriesIn, groupNote, historyBeside } from '../src/comparison-groups'
import type { GroupKey } from '../src/comparison-groups'
import type { ComparisonGroupEntries, EquipmentHistory, Workout } from '../src/types'

const key = (equipment_id: string | null, changes: Partial<GroupKey> = {}): GroupKey => ({
  exercise_id: 'press', equipment_id, loading_convention: 'total', execution: 'bilateral', ...changes,
})
const group = (entries: number, of: GroupKey): ComparisonGroupEntries => ({ ...of, entries, last_used_on: '2026-11-05' })
const history = (...groups: ComparisonGroupEntries[]): EquipmentHistory => ({ groups, suggestions: [] })

describe('what the equipment means for the comparison group', () => {
  const unequipped = history(group(8, key(null)), group(4, key(null, { exercise_id: 'other' })))

  it('says that a separate group starts, with the number of earlier entries', () => {
    const note = groupNote(unequipped, key('a'))!
    expect(note.starts).toBe(true)
    expect(note.text).toContain('starts a separate comparison group')
    expect(note.text).toContain('Your 8 earlier entries of this exercise without equipment')
    expect(groupNote(history(group(1, key(null))), key('a'))!.text).toContain('Your 1 earlier entry of this exercise without equipment')
    expect(groupNote(history(group(8, key(null)), group(2, key('b'))), key('a'))!.text)
      .toContain('Your 10 earlier entries of this exercise (8 without equipment)')
    expect(groupNote(history(group(2, key('b'))), key('a'))!.text).toContain('Your 2 earlier entries of this exercise will not')
    // The same device loaded in another way is another group, too.
    expect(groupNote(history(group(2, key('a'))), key('a', { loading_convention: 'per_side' }))!.starts).toBe(true)
  })

  it('names the entries without equipment that a used device leaves behind', () => {
    const note = groupNote(history(group(8, key(null)), group(2, key('a'))), key('a'))!
    expect(note.starts).toBe(false)
    expect(note.text).toBe('Goes on with 2 earlier entries on this equipment. Your 8 entries without equipment are a separate comparison group.')
  })

  it('says nothing when the exercise goes on as before or is new', () => {
    expect(groupNote(unequipped, key(null))).toBeNull()
    expect(groupNote(history(group(8, key(null)), group(2, key('a'))), key(null))).toBeNull()
    expect(groupNote(history(group(2, key('a')), group(2, key('b'))), key('a'))).toBeNull()
    expect(groupNote(history(), key('a'))).toBeNull()
    expect(groupNote(null, key('a'))).toBeNull()
  })

  it('does not count the finished workout that is being edited', () => {
    const workout = { status: 'completed', exercises: [key(null), key('a')] } as Workout
    const beside = historyBeside(history(group(8, key(null)), group(1, key('a'))), workout)
    expect(entriesIn(beside, key(null))).toBe(7)
    expect(beside.groups).toHaveLength(1)
    expect(historyBeside(unequipped, { ...workout, status: 'draft' })).toBe(unequipped)
    expect(historyBeside(unequipped, undefined)).toBe(unequipped)
  })
})
