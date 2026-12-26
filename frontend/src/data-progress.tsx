import { useResource } from './hooks'
import { labels, messages } from './messages'
import type { DataProgress } from './types'
import { ResourceFeedback } from './ui'

const copy = messages.settings.progress

/** What is recorded for the stages of the roadmap that wait for data. Numbers only, no judgment. */
export function DataProgressSection() {
  const progress = useResource<DataProgress>('/data-progress')
  const { data } = progress
  return (
    <section className="panel editor-section data-progress-section" aria-labelledby="settings-progress">
      <h2 id="settings-progress">{copy.title}</h2>
      <p className="muted settings-text">{copy.intro}</p>
      <ResourceFeedback {...progress} />
      {data && (
        <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.table}>
          <table className="data-table data-progress">
            <thead>
              <tr>
                <th scope="col">{copy.columns.what}</th><th scope="col">{copy.columns.recorded}</th>
                <th scope="col">{copy.columns.needed}</th><th scope="col">{copy.columns.missing}</th>
              </tr>
            </thead>
            <tbody>
              {data.counts.map((item) => (
                <tr key={item.key}>
                  <th scope="row">
                    {item.key === 'proposals_with_outcome'
                      ? copy.proposals(labels.trainingProfile[data.proposal_profile]) : copy.counts[item.key]}
                  </th>
                  <td>{item.recorded}</td><td>{item.needed}</td><td>{item.missing}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="hint settings-text">{copy.hint}</p>
    </section>
  )
}
