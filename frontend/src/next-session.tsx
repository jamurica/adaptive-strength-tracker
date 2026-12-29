import { History, Printer, Save } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { dateKey, formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { OrdinaryTargetsNote } from './lighter-week'
import { labels, messages } from './messages'
import { links } from './navigation'
import { PlanningTabs } from './planning-nav'
import {
  aboveRangeText, actionLabel, actionTone, aimLine, mainReason, reasonText, savedNote, setsText, targetLine, targetSections,
  warmUpText,
} from './progression-format'
import type { GroupTarget, NextSessionData, ProfileName, RepRangeSetting, SaveTargetsResult } from './types'
import { Feedback, PageHeader, ResourceFeedback } from './ui'
import { stagnationLine } from './goals-format'
import { groupTitle } from './records-format'

const copy = messages.progression

export function ActionBadge({ group }: { group: Pick<GroupTarget, 'action'> }) {
  return <span className="action-badge" data-tone={actionTone(group.action)}>{actionLabel(group.action)}</span>
}

function RangeEditor({ group, profile, notify, onChange }: {
  group: GroupTarget
  profile: ProfileName
  notify: (text: string) => void
  onChange: () => void
}) {
  const [low, setLow] = useState(String(group.rep_range.low))
  const [high, setHigh] = useState(String(group.rep_range.high))
  const action = useAction()
  const name = group.group.exercise_name
  const path = `/progression/rep-ranges/${encodeURIComponent(group.group.exercise_id)}`

  function submit(event: FormEvent) {
    event.preventDefault()
    void action.run(
      () => write<RepRangeSetting>(path, 'PUT', { rep_min: Number(low), rep_max: Number(high) }),
      () => { notify(copy.range.saved(name)); onChange() },
    )
  }

  return (
    <form className="range-editor" aria-label={copy.range.label(name)} onSubmit={submit}>
      <h3>{copy.range.title}</h3>
      <p className="muted">
        {copy.range.current(
          group.rep_range.low, group.rep_range.high,
          group.rep_range.from_profile
            ? copy.range.profile(labels.trainingProfile[profile]) : labels.rangeSource[group.rep_range.source],
        )}
      </p>
      <div className="inline-form">
        <label>{copy.range.min}
          <input type="number" inputMode="numeric" min={1} max={19} step={1} required value={low}
            onChange={(event) => setLow(event.currentTarget.value)} />
        </label>
        <label>{copy.range.max}
          <input type="number" inputMode="numeric" min={2} max={20} step={1} required value={high}
            onChange={(event) => setHigh(event.currentTarget.value)} />
        </label>
        <button type="submit" className="button secondary small" disabled={action.pending}>{copy.range.save}</button>
        {group.rep_range.source === 'user' && (
          <button type="button" className="button subtle small" disabled={action.pending} onClick={() => {
            void action.run(() => write<void>(path, 'DELETE'), () => { notify(copy.range.removed(name)); onChange() })
          }}>{copy.range.reset}</button>
        )}
      </div>
      <p className="hint">{copy.range.hint}</p>
      <Feedback text={action.error} error />
    </form>
  )
}

function TargetRow({ group, profile, notify, onChange }: {
  group: GroupTarget
  profile: ProfileName
  notify: (text: string) => void
  onChange: () => void
}) {
  const convention = group.group.loading_convention
  const name = group.group.exercise_name
  const warmUps = group.target ? warmUpText(group.target.warm_ups) : null
  const reason = mainReason(group.reasons, convention, group.action)
  const saved = savedNote(group)
  const stalled = stagnationLine(group.stagnation)
  const above = aboveRangeText(group.target, group.action, group.reasons)
  const last = group.last_session
  return (
    <li className="target-row">
      <div className="target-heading">
        <h3><a className="text-link" href={links.progress(group.group.exercise_id)}>{name}</a></h3>
        <ActionBadge group={group} />
      </div>
      <p className="muted">{groupTitle(group.group)}</p>
      {group.target ? (
        <dl className="target-lines">
          {warmUps && <div><dt>{copy.warmUp}</dt><dd>{warmUps}</dd></div>}
          <div>
            <dt>{copy.target}</dt>
            <dd><strong>{targetLine(group.target, convention, group.action)}</strong></dd>
            <dd>{aimLine(group.target)}</dd>
          </div>
        </dl>
      ) : <p><strong>{copy.noTarget}</strong></p>}
      {reason && <p className="target-reason">{reason}</p>}
      {stalled && <p className="stagnation-line">{stalled}</p>}
      {saved && <p className={saved.differs ? 'saved-note differs' : 'saved-note'}>{saved.text}</p>}
      <details className="editor-details">
        <summary aria-label={copy.whyLabel(name)}>{copy.why}</summary>
        <div className="target-why">
          <ul className="reason-list">
            {group.reasons.map((item, index) => <li key={`${item.code}-${index}`}>{reasonText(item, convention, group.action)}</li>)}
            {above && <li>{above}</li>}
            {stalled && <li>{stalled}</li>}
          </ul>
          <h3>{copy.lastSession}</h3>
          {last ? (
            <p>
              {formatDate(last.performed_on)}: {setsText(last.sets, convention)}
              {last.discomfort !== null && <span className="muted"> · {copy.discomfort(last.discomfort)}</span>}
            </p>
          ) : <p className="muted">{copy.noLastSession}</p>}
          <p className="muted">
            {copy.rhythm(String(group.rhythm.rhythm_days), group.rhythm.days_since_last)}
          </p>
          <RangeEditor key={`${group.rep_range.low}-${group.rep_range.high}-${group.rep_range.source}`}
            group={group} profile={profile} notify={notify} onChange={onChange} />
        </div>
      </details>
    </li>
  )
}

/** Printed instead of the page: one table with a blank column to write down what was done. */
function PrintSheet({ data }: { data: NextSessionData }) {
  return (
    <section className="print-sheet">
      <h1>{copy.printHeading(formatDate(data.as_of))}</h1>
      <p>{copy.printNote(data.version)}</p>
      {targetSections(data.groups).map((section) => (
        <table key={section.title}>
          <caption>{copy.sectionTitle(section.title, formatDate(section.lastTrained))}</caption>
          <thead>
            <tr>
              <th scope="col">{copy.exercise}</th>
              <th scope="col">{copy.warmUp}</th>
              <th scope="col">{copy.target}</th>
              <th scope="col">{copy.done}</th>
            </tr>
          </thead>
          <tbody>
            {section.groups.map((group) => (
              <tr key={[group.group.exercise_id, group.group.equipment_id, group.group.loading_convention, group.group.execution].join('|')}>
                <th scope="row">{group.group.exercise_name}<span>{groupTitle(group.group)}</span></th>
                <td>{(group.target && warmUpText(group.target.warm_ups)) ?? copy.noWarmUp}</td>
                <td>
                  {group.target ? (
                    <>
                      <strong>{targetLine(group.target, group.group.loading_convention, group.action)}</strong>
                      <span>{aimLine(group.target)}</span>
                    </>
                  ) : actionLabel(group.action)}
                </td>
                <td className="done-cell" />
              </tr>
            ))}
          </tbody>
        </table>
      ))}
    </section>
  )
}

export function NextSessionPage({ notify }: { notify: (text: string) => void }) {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const resource = useResource<NextSessionData>(
    asOf ? `/progression/next-session?as_of=${encodeURIComponent(asOf)}` : null,
  )
  const save = useAction()
  const data = resource.data
  const savable = data?.groups.some((group) => group.target !== null) ?? false

  return (
    <>
      <div className="screen-only next-session">
        <PageHeader title={messages.planning.title} tabs={<PlanningTabs current={links.progression} />}>
          <a className="button secondary" href={links.progressionHistory}>
            <History size={18} aria-hidden="true" />{copy.historyLink}
          </a>
          <button type="button" className="button secondary" disabled={!data} onClick={() => window.print()}>
            <Printer size={18} aria-hidden="true" />{copy.print}
          </button>
        </PageHeader>
        <p className="muted page-intro">{copy.intro} {copy.whatToTrain}</p>
        <div className="panel history-controls">
          <label>{copy.asOf}
            <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
          </label>
          <button type="button" className="button primary" disabled={!savable || save.pending || resource.pending}
            onClick={() => {
              void save.run(
                () => write<SaveTargetsResult>('/progression/recommendations', 'POST', { as_of: asOf }),
                (result) => { notify(copy.saved(result.saved.length, result.superseded)); resource.refresh() },
              )
            }}>
            <Save size={18} aria-hidden="true" />{save.pending ? messages.saving : copy.save}
          </button>
        </div>
        <Feedback text={save.error} error />
        {!asOf && <p className="muted">{copy.dateRequired}</p>}
        {asOf && <OrdinaryTargetsNote day={asOf} />}
        <ResourceFeedback {...resource} />
        {data && data.groups.length === 0 && <div className="panel empty-state"><p>{copy.empty}</p></div>}
        {data && data.groups.length > 0 && !savable && <p className="muted">{copy.nothingToSave}</p>}
        {data && targetSections(data.groups).map((section) => (
          <section key={section.title} className="panel editor-section target-section" aria-label={copy.sectionLabel(section.title)}>
            <h2>{copy.sectionTitle(section.title, formatDate(section.lastTrained))}</h2>
            <ul className="target-list">
              {section.groups.map((group) => (
                <TargetRow
                  key={[group.group.exercise_id, group.group.equipment_id, group.group.loading_convention, group.group.execution].join('|')}
                  group={group} profile={data.profile} notify={notify} onChange={resource.refresh}
                />
              ))}
            </ul>
          </section>
        ))}
        {data && <p className="muted page-intro">{copy.rules(labels.trainingProfile[data.profile], data.version, data.strength_version)}</p>}
      </div>
      {data && <PrintSheet data={data} />}
    </>
  )
}
