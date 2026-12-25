import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import { draftSets, issueText, loadText, previewStatus } from '../src/notation-format'
import { notationIssueCodes } from '../src/types'
import type { NotationIssue, ParsedSet } from '../src/types'
import { createDraft, workoutInput } from '../src/workout-draft'

// Synthetic sets as POST /notation/sets returns them.
const failureSet: ParsedSet = {
  set_type: 'working',
  status: 'completed',
  weight_kg: 80,
  repetitions: 8,
  rir: 0,
  muscular_failure: true,
  notes: '8.5 reps; belt',
  start: 0,
  end: 12,
}
const bodyweightSet: ParsedSet = { ...failureSet, weight_kg: null, rir: null, muscular_failure: null, notes: null }

function issue(code: NotationIssue['code'], severity: NotationIssue['severity'], line: number | null = null): NotationIssue {
  return { code, severity, message: 'English API text', token: ' 72,5x8 ', start: 0, end: 6, line, column: null }
}

describe('notation format', () => {
  it('has a text for every issue code of the parser', () => {
    expect(Object.keys(messages.notation.issues).sort()).toEqual([...notationIssueCodes].sort())
  })

  it('shows loads in the convention of the entry', () => {
    expect(loadText(72.5, 'total')).toBe('72.5 kg')
    expect(loadText(14, 'assistance')).toBe('14 kg assistance')
    expect(loadText(10, 'added')).toBe('+10 kg')
    expect(loadText(null, 'bodyweight')).toBe('Bodyweight')
    expect(loadText(0.1 + 0.2, 'per_hand')).toBe('0.3 kg')
  })

  it('names the issue with its own text, token and line', () => {
    expect(issueText(issue('ambiguous_decimal_comma', 'error'))).toBe(
      `${messages.notation.issues.ambiguous_decimal_comma} “72,5x8”`,
    )
    expect(issueText(issue('line_without_sets', 'warning', 4))).toBe(
      `Line 4: ${messages.notation.issues.line_without_sets} “72,5x8”`,
    )
  })

  it('summarizes the preview', () => {
    expect(previewStatus({ sets: [failureSet, failureSet], issues: [], has_errors: false })).toBe('2 sets ready to add.')
    expect(previewStatus({ sets: [], issues: [issue('invalid_rir', 'error')], has_errors: true }))
      .toBe('Nothing can be added: 1 problem to fix.')
  })

  it('turns parsed sets into editor rows that save as parsed', () => {
    const rows = draftSets([failureSet, bodyweightSet])
    expect(rows.map((row) => ({ ...row, key: 'key' }))).toEqual([
      {
        key: 'key', set_type: 'working', status: 'completed', weight_kg: '80', repetitions: '8', rir: '0',
        muscular_failure: true, notes: '8.5 reps; belt',
      },
      {
        key: 'key', set_type: 'working', status: 'completed', weight_kg: '', repetitions: '8', rir: '',
        muscular_failure: null, notes: null,
      },
    ])
    expect(new Set(rows.map((row) => row.key)).size).toBe(2)

    const draft = createDraft()
    draft.exercises = [{
      key: 'entry', exercise_id: 'exercise-id', exercise_name: 'Synthetic press', equipment_id: null,
      equipment_name: null, equipmentChoice: 'open', original_name: null, loading_convention: 'total', execution: 'bilateral',
      defaultConvention: 'total', defaultExecution: 'bilateral', notes: null, discomfort: null, sets: rows.slice(0, 1),
    }]
    expect(workoutInput(draft, 'completed').exercises[0].sets).toEqual([{
      id: draft.exercises[0].sets[0].key, set_type: 'working', status: 'completed', weight_kg: 80, repetitions: 8, rir: 0,
      muscular_failure: true, notes: '8.5 reps; belt',
    }])
  })
})
