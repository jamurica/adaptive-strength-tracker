import { useState } from 'react'
import { dateKey, formatDate } from './dates'
import { useResource } from './hooks'
import { labels, locale, messages } from './messages'
import { links } from './navigation'
import { bodyMassOnlyNote, estimateGapText, missingEstimateReason, recordLabel } from './records-format'
import type {
  ComparisonGroup, E1RMEstimate, PersonalRecord, RecordUnit, RecordsData, RecordWindow, StrengthData,
} from './types'
import { Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.records
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const ratioFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 3 })

function formatValue(value: number, unit: RecordUnit) {
  if (unit === 'reps') return copy.reps(numberFormat.format(value), value)
  if (unit === 'ratio') return copy.ratio(ratioFormat.format(value))
  return copy.kg(numberFormat.format(value))
}

function groupKey(group: ComparisonGroup) {
  return [group.equipment_id ?? '', group.loading_convention, group.execution].join('|')
}

function groupTitle(group: ComparisonGroup) {
  return [
    group.equipment_name ?? copy.noEquipment,
    labels.convention[group.loading_convention],
    labels.execution[group.execution],
  ].join(' · ')
}

function EstimateCell({ estimate, gap }: { estimate: E1RMEstimate | null; gap: string | null }) {
  if (!estimate) {
    return (
      <span className="estimate-cell">
        <span className="muted">{copy.noEstimate}</span>
        {gap && <span className="muted">{gap}</span>}
      </span>
    )
  }
  const format = (value: number) => numberFormat.format(value)
  return (
    <span className="estimate-cell">
      <strong>{copy.kg(format(estimate.ensemble_kg))}</strong>
      <span className="muted">
        {copy.estimateDetail(format(estimate.epley_kg), format(estimate.brzycki_kg), format(estimate.model_divergence_kg))}
      </span>
      {estimate.confidence === 'low' && <span className="status-pill draft">{copy.lowConfidence}</span>}
    </span>
  )
}

function ChangeCell({ record }: { record: PersonalRecord }) {
  if (record.improvement === null) return <>{copy.none}</>
  const note = bodyMassOnlyNote(record)
  return (
    <span className="estimate-cell">
      <span>{`+${formatValue(record.improvement, record.unit)}`}</span>
      {note && <span className="muted">{note}</span>}
    </span>
  )
}

function ResultCell({ record }: { record: PersonalRecord }) {
  const estimate = record.holders[0]?.estimate
  return (
    <span className="estimate-cell">
      <strong>{formatValue(record.value, record.unit)}</strong>
      {estimate && (
        <span className="muted">
          {copy.fromSet(copy.kg(numberFormat.format(estimate.load_kg)), numberFormat.format(estimate.effective_repetitions))}
        </span>
      )}
    </span>
  )
}

export function RecordsPage({ exerciseId }: { exerciseId: string }) {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [period, setPeriod] = useState<RecordWindow>('all')
  const id = encodeURIComponent(exerciseId)
  const query = `as_of=${encodeURIComponent(asOf)}&window=${period}`
  const records = useResource<RecordsData>(asOf ? `/exercises/${id}/records?${query}` : null)
  const strength = useResource<StrengthData>(asOf ? `/exercises/${id}/strength?${query}` : null)
  const data = records.data
  const estimates = new Map(strength.data?.groups.map((item) => [groupKey(item.group), item]) ?? [])

  return (
    <>
      <PageHeader title={data ? copy.title(data.exercise_name) : copy.loadingTitle}>
        <a className="button secondary" href={links.library}>{copy.backToLibrary}</a>
      </PageHeader>
      <div className="panel history-controls">
        <label>{copy.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
        <label>{copy.window}
          <select value={period} onChange={(event) => setPeriod(event.currentTarget.value as RecordWindow)}>
            <Options labels={copy.windows} />
          </select>
        </label>
      </div>
      {!asOf && <p className="muted">{copy.dateRequired}</p>}
      <ResourceFeedback {...records} />
      {strength.error && <ResourceFeedback {...strength} pending={false} />}
      {data && (
        <>
          <p className="muted page-intro">
            {copy.explanation(data.model.version)} {copy.bodyMassPolicy(data.model.body_mass_max_age_days)}
          </p>
          {data.groups.length === 0 && <div className="panel empty-state"><p>{copy.empty}</p></div>}
          {data.groups.map(({ group, records: rows, excluded }) => {
            const title = groupTitle(group)
            const strengthGroup = estimates.get(groupKey(group))
            return (
              <section className="panel editor-section records-group" key={groupKey(group)} aria-label={title}>
                <h2>{title}</h2>
                {group.load_basis === 'effective' && <p className="hint">{copy.effectiveLoad}</p>}
                {rows.length === 0 ? <p className="muted">{copy.noRecords}</p> : (
                  // Focusable so keyboard users can scroll the table on narrow screens.
                  <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.recordsTable(title)}>
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th scope="col">{copy.columns.record}</th>
                          <th scope="col">{copy.columns.result}</th>
                          <th scope="col">{copy.columns.kind}</th>
                          <th scope="col">{copy.columns.date}</th>
                          <th scope="col">{copy.columns.previous}</th>
                          <th scope="col">{copy.columns.change}</th>
                          <th scope="col">{copy.columns.ties}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((record) => (
                          <tr key={`${record.metric}|${record.at_weight_kg}|${record.at_repetitions}`}>
                            <th scope="row">{recordLabel(record, group)}</th>
                            <td><ResultCell record={record} /></td>
                            <td><span className={`kind-badge ${record.kind}`}>{copy.kind[record.kind]}</span></td>
                            <td><time dateTime={record.performed_on}>{formatDate(record.performed_on)}</time></td>
                            <td>{record.previous
                              ? copy.previous(formatValue(record.previous.value, record.unit), formatDate(record.previous.performed_on))
                              : copy.none}</td>
                            <td><ChangeCell record={record} /></td>
                            <td>{copy.times(record.holders.length)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {excluded.length > 0 && (
                  <div className="excluded-notes">
                    <h3>{copy.excludedTitle}</h3>
                    <p className="hint">{copy.excludedNote}</p>
                    <ul>
                      {excluded.map((item) => {
                        // With a recorded load, a missing body mass only blocks relative strength.
                        const label = item.reason === 'no_body_mass' && group.load_basis === 'recorded'
                          ? copy.noBodyMassRecorded
                          : copy.exclusion[item.reason]
                        return <li key={item.reason}>{copy.exclusionCount(label, item.sets)}</li>
                      })}
                    </ul>
                  </div>
                )}
                {strengthGroup && strengthGroup.sets.length > 0 && (
                  <details className="editor-details">
                    <summary>{copy.estimatesTitle}</summary>
                    <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.estimatesTable(title)}>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th scope="col">{copy.columns.date}</th>
                            <th scope="col">{copy.estimateColumns.load}</th>
                            <th scope="col">{copy.estimateColumns.reps}</th>
                            <th scope="col">{copy.estimateColumns.rir}</th>
                            <th scope="col">{copy.estimateColumns.raw}</th>
                            <th scope="col">{copy.estimateColumns.adjusted}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {strengthGroup.sets.map((set) => {
                            const gap = (kind: 'raw' | 'rir_adjusted') => {
                              const reason = missingEstimateReason(set, kind, group)
                              return reason && estimateGapText(reason, data.model.low_confidence_max_effective_reps)
                            }
                            return (
                              <tr key={set.set_id}>
                                <td><time dateTime={set.performed_on}>{formatDate(set.performed_on)}</time></td>
                                <td>{set.load_kg === null ? copy.noLoad : copy.kg(numberFormat.format(set.load_kg))}</td>
                                <td>{set.repetitions}</td>
                                <td>{set.rir === null ? copy.none : numberFormat.format(set.rir)}</td>
                                <td><EstimateCell estimate={set.raw} gap={gap('raw')} /></td>
                                <td><EstimateCell estimate={set.rir_adjusted} gap={gap('rir_adjusted')} /></td>
                              </tr>
                            )
                          })}
                        </tbody>
                      </table>
                    </div>
                  </details>
                )}
              </section>
            )
          })}
        </>
      )}
    </>
  )
}
