import { ArrowLeft } from 'lucide-react'
import { write } from './api'
import { formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { links } from './navigation'
import { ActionBadge } from './next-session'
import { aimLine, outcomeLine, targetLine } from './progression-format'
import { groupTitle } from './records-format'
import type { OutcomeDecision, SavedRecommendation } from './types'
import { Feedback, Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.progression
const history = copy.history

function DecisionCell({ item, onChange }: { item: SavedRecommendation; onChange: () => void }) {
  const action = useAction()
  const outcome = item.outcome
  if (!outcome) return <span className="muted">{labels.recommendationStatus.superseded}</span>
  const date = formatDate(item.generated_on)
  return (
    <div className="decision-cell">
      {outcome.computed_decision && <span>{history.computed(labels.outcomeDecision[outcome.computed_decision])}</span>}
      {outcome.result && <span>{history.result(labels.outcomeResult[outcome.result])}</span>}
      <label>{history.decision}
        <select
          aria-label={history.decisionLabel(item.group.exercise_name, date)}
          value={outcome.manual_decision ?? ''}
          disabled={action.pending}
          onChange={(event) => {
            const value = event.currentTarget.value
            void action.run(
              () => write<SavedRecommendation>(
                `/progression/recommendations/${encodeURIComponent(item.id)}/decision`, 'PUT',
                { decision: value === '' ? null : value as OutcomeDecision },
              ),
              onChange,
            )
          }}
        >
          <option value="">{history.useComputed}</option>
          <Options labels={labels.outcomeDecision} />
        </select>
      </label>
      <Feedback text={action.error} error />
    </div>
  )
}

export function ProgressionHistoryPage() {
  const resource = useResource<SavedRecommendation[]>('/progression/recommendations?limit=200')
  const items = resource.data
  return (
    <>
      <PageHeader title={copy.historyTitle}>
        <a className="button secondary" href={links.progression}>
          <ArrowLeft size={18} aria-hidden="true" />{copy.backToNext}
        </a>
      </PageHeader>
      <p className="muted page-intro">{history.intro}</p>
      <ResourceFeedback {...resource} />
      {items && items.length === 0 && <div className="panel empty-state"><p>{history.empty}</p></div>}
      {items && items.length > 0 && (
        <section className="panel editor-section records-group" aria-label={history.tableLabel}>
          <div className="table-scroll" role="region" tabIndex={0} aria-label={history.tableLabel}>
            <table className="data-table saved-table">
              <thead>
                <tr>
                  <th scope="col">{history.columns.exercise}</th>
                  <th scope="col">{history.columns.saved}</th>
                  <th scope="col">{history.columns.target}</th>
                  <th scope="col">{history.columns.session}</th>
                  <th scope="col">{history.columns.decision}</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const convention = item.group.loading_convention
                  const done = item.outcome ? outcomeLine(item.outcome, convention) : null
                  return (
                    <tr key={item.id}>
                      <th scope="row">
                        <a className="text-link" href={links.progress(item.group.exercise_id)}>{item.group.exercise_name}</a>
                        <span className="muted">{groupTitle(item.group)}</span>
                      </th>
                      <td>{history.generated(formatDate(item.generated_on))}</td>
                      <td>
                        <ActionBadge group={item} />
                        <span>{targetLine(item.target, convention, item.action)}</span>
                        <span className="muted">{aimLine(item.target)}</span>
                      </td>
                      <td>
                        {done ?? <span className="muted">{item.outcome ? history.pending : history.superseded}</span>}
                      </td>
                      <td><DecisionCell item={item} onChange={resource.refresh} /></td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}
