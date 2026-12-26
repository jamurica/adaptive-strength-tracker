import { Check, FileText, Printer, Repeat2, Save, Timer, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { write } from './api'
import { dateKey, formatDate } from './dates'
import { NARROW, useAction, useMediaQuery, useResource } from './hooks'
import { labels, messages, planLabels } from './messages'
import { links } from './navigation'
import {
  changeLines, exerciseCounts, formatSets, itemOutcomeText, nextWorkoutPath, noChoice, plannedAim, plannedLine,
  planNoteText, planOutcomeText, planReasonText, saveInput, setCounts, shownNotes, sizeOption, withChoice,
  withCurrentProfile,
} from './planning-format'
import type { PlanChoice } from './planning-format'
import { PlanningTabs } from './planning-nav'
import { warmUpText } from './progression-format'
import { groupTitle } from './records-format'
import { useStartWorkout } from './start-action'
import type {
  EquipmentType, NextWorkoutData, PlanGym, PlanItem, ProposalStatus, RegionBalance, WorkoutProposal,
} from './types'
import { Dialog, Feedback, PageHeader, ResourceFeedback } from './ui'
import { fromProposal, isAccepted } from './workout-start'

const copy = messages.planning

const proposalPath = (id: string, action = '') => `/planning/proposals/${encodeURIComponent(id)}${action}`

function StatusBadge({ status }: { status: ProposalStatus | null }) {
  const tone = status === 'accepted' || status === 'modified' ? 'increase' : status === 'proposed' ? 'recalibrate' : 'none'
  return (
    <span className="action-badge" data-tone={tone}>{status ? planLabels.status[status] : copy.notSaved}</span>
  )
}

/** The equipment types of the chosen gym. They decide which exercises can be proposed there. */
function GymEquipment({ gym, onSaved }: { gym: PlanGym; onSaved: (gym: PlanGym) => void }) {
  const [types, setTypes] = useState<EquipmentType[]>(gym.equipment_types)
  const action = useAction()
  const text = copy.gymTypes
  const options = Object.entries(labels.equipmentType).filter(([value]) => value !== 'unknown') as [EquipmentType, string][]

  function submit(event: FormEvent) {
    event.preventDefault()
    void action.run(
      () => write<PlanGym>(`/planning/gyms/${encodeURIComponent(gym.id)}/equipment-types`, 'PUT', { equipment_types: types }),
      onSaved,
    )
  }

  return (
    <details className="plan-gym">
      <summary>{text.summary(gym.name)}{gym.assumed && ` ${text.none}`}</summary>
      <form onSubmit={submit} aria-label={text.summary(gym.name)}>
        <p className="muted">
          {gym.assumed ? text.assumed : text.saved}{gym.devices > 0 && ` ${text.devices(gym.devices)}`}
        </p>
        <fieldset className="plan-types" disabled={action.pending}>
          <legend className="field-legend">{text.legend}</legend>
          {options.map(([value, label]) => (
            <label key={value} className="checkbox">
              <input type="checkbox" checked={types.includes(value)} onChange={(event) => {
                const checked = event.currentTarget.checked
                setTypes((current) => checked ? [...current, value] : current.filter((item) => item !== value))
              }} />{label}
            </label>
          ))}
        </fieldset>
        <div className="actions">
          <button type="submit" className="button secondary small" disabled={action.pending || types.length === 0}>{text.save}</button>
          {types.length === 0 && <span className="hint">{text.required}</span>}
        </div>
        <Feedback text={action.error} error />
      </form>
    </details>
  )
}

function ItemRow({ item, position, disabled, onSwap }: {
  item: PlanItem
  position: number
  disabled: boolean
  onSwap: (exerciseId: string, name: string) => void
}) {
  const name = item.group.exercise_name
  const warmUps = warmUpText(item.warm_ups)
  const aim = plannedAim(item)
  // The exercises swapped out here can come back, unless they are among the substitutes again.
  const offered = new Set([item.group.exercise_id, ...item.substitutes.map((found) => found.group.exercise_id)])
  const earlier = item.replaced.filter((found, index) => !offered.has(found.exercise_id)
    && item.replaced.findIndex((other) => other.exercise_id === found.exercise_id) === index)
  return (
    <li className="target-row plan-item" aria-label={copy.itemLabel(position, name)}>
      <div className="target-heading">
        <h3>{position}. <a className="text-link" href={links.progress(item.group.exercise_id)}>{name}</a></h3>
        <p className="muted plan-group">{groupTitle(item.group)}</p>
        <span className="plan-place">{planLabels.place[item.place]}</span>
      </div>
      <dl className="target-lines">
        {warmUps && <div><dt>{copy.warmUp}</dt><dd>{warmUps}</dd></div>}
        <div>
          <dt>{copy.target}</dt>
          <dd><strong>{plannedLine(item)}</strong></dd>
          {aim && <dd>{aim}</dd>}
        </div>
        <div className="plan-why">
          <dt>{copy.why}</dt>
          <dd>
            <ul className="plan-reasons">
              {item.reasons.map((reason, index) => <li key={`${reason.code}-${index}`}>{planReasonText(reason)}</li>)}
            </ul>
          </dd>
        </div>
        <div className="plan-others">
          <dt>{copy.substitutes}</dt>
          <dd>
            {item.substitutes.length === 0 && <span className="muted">{copy.noSubstitutes}</span>}
            <ul className="plan-substitutes">
              {item.substitutes.map((found) => (
                <li key={found.group.exercise_id}>
                  <span>
                    <strong>{found.group.exercise_name}</strong>
                    {found.other_equipment && <span className="muted"> · {copy.otherEquipment}</span>}
                    <span className="plan-line">{plannedLine(found, true)}</span>
                  </span>
                  <button type="button" className="button secondary small" disabled={disabled}
                    aria-label={copy.useLabel(found.group.exercise_name, name)}
                    onClick={() => onSwap(found.group.exercise_id, found.group.exercise_name)}>
                    <Repeat2 size={16} aria-hidden="true" />{copy.use}
                  </button>
                </li>
              ))}
            </ul>
          </dd>
        </div>
      </dl>
      {item.replaced.length > 0 && (
        <div className="plan-swapped">
          <span className="saved-note">{copy.swappedFrom([...new Set(item.replaced.map((found) => found.exercise_name))].join(', '))}</span>
          {earlier.map((found) => (
            <button key={found.exercise_id} type="button" className="button subtle small" disabled={disabled}
              onClick={() => onSwap(found.exercise_id, found.exercise_name)}>{copy.back(found.exercise_name)}</button>
          ))}
        </div>
      )}
    </li>
  )
}

function RejectDialog({ proposal, onClose, onReject }: {
  proposal: WorkoutProposal
  onClose: () => void
  onReject: (reason: string, avoid: string[]) => Promise<void>
}) {
  const [reason, setReason] = useState('')
  const [avoid, setAvoid] = useState<string[]>([])
  const action = useAction()
  const text = copy.rejectDialog
  return (
    <Dialog title={text.title} onClose={onClose} busy={action.pending}>
      <form className="dialog-form" onSubmit={(event) => {
        event.preventDefault()
        void action.run(() => onReject(reason, avoid), onClose)
      }}>
        <p className="muted">{text.intro}</p>
        <fieldset className="plan-types" disabled={action.pending}>
          <legend className="field-legend">{text.avoid}</legend>
          {proposal.items.map(({ group }) => (
            <label key={group.exercise_id} className="checkbox">
              <input type="checkbox" checked={avoid.includes(group.exercise_id)} onChange={(event) => {
                const checked = event.currentTarget.checked
                setAvoid((current) => checked
                  ? [...current, group.exercise_id]
                  : current.filter((item) => item !== group.exercise_id))
              }} />{group.exercise_name}
            </label>
          ))}
        </fieldset>
        <label>{text.reason}
          <textarea rows={2} maxLength={500} value={reason} disabled={action.pending}
            onChange={(event) => setReason(event.currentTarget.value)} />
        </label>
        <Feedback text={action.error} error />
        <div className="actions end">
          <button type="button" className="button secondary" disabled={action.pending} onClick={onClose}>{messages.cancel}</button>
          <button type="submit" className="button danger" disabled={action.pending}>{text.confirm}</button>
        </div>
      </form>
    </Dialog>
  )
}

function BalanceTable({ regions }: { regions: RegionBalance[] }) {
  const text = copy.balance
  return (
    <section className="panel editor-section records-group" aria-labelledby="plan-balance">
      <h2 id="plan-balance">{text.title}</h2>
      <p className="muted">{text.intro} <a className="text-link" href={links.analyticsMap}>{text.map}</a></p>
      <div className="table-scroll" role="region" tabIndex={0} aria-label={text.table}>
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">{text.region}</th><th scope="col">{text.sets}</th><th scope="col">{text.share}</th>
              <th scope="col">{text.last}</th><th scope="col">{text.plan}</th>
            </tr>
          </thead>
          <tbody>
            {regions.map((region) => (
              <tr key={region.slug}>
                <th scope="row">{labels.bodyRegion[region.slug]}</th>
                <td>{formatSets(region.weekly_sets)}</td>
                <td>{formatSets(region.weekly_target)}</td>
                <td>{text.days(region.days_since)}</td>
                <td>{region.planned_sets > 0 ? `+${formatSets(region.planned_sets)}` : '–'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

/** Saved proposals other than the one shown, each with the workout that followed it. */
function SavedProposals({ items }: { items: WorkoutProposal[] }) {
  const text = copy.history
  return (
    <section className="panel editor-section" aria-label={text.title}>
      <h2>{text.title}</h2>
      {items.length === 0 && <p className="muted">{text.empty}</p>}
      <ul className="target-list plan-history">
        {items.map((proposal) => (
          <li key={proposal.id} className="target-row" aria-label={text.label(formatDate(proposal.as_of))}>
            <div className="target-heading">
              <h3>{copy.statusFor(formatDate(proposal.as_of))}{proposal.gym && ` · ${proposal.gym.name}`}</h3>
              <StatusBadge status={proposal.status} />
            </div>
            {proposal.outcome ? (
              <p>
                {planOutcomeText(proposal.outcome)}{' '}
                <a className="text-link" href={links.workout(proposal.outcome.workout_id)}>{text.openWorkout}</a>
              </p>
            ) : proposal.status !== 'rejected' && proposal.status !== 'superseded' && <p className="muted">{text.pending}</p>}
            {proposal.decision_reason && <p>{text.reason(proposal.decision_reason)}</p>}
            <ul className="plan-reasons">
              {proposal.items.map((item) => {
                const outcome = itemOutcomeText(item)
                return (
                  <li key={item.id}>
                    {item.group.exercise_name}
                    {outcome && <span className="muted"> – {outcome}</span>}
                    {item.avoided && <span className="muted"> – {text.avoided}</span>}
                  </li>
                )
              })}
            </ul>
          </li>
        ))}
      </ul>
    </section>
  )
}

/** The workout with its substitutes. On paper there is a column to write in; a photograph needs none. */
function SheetTable({ proposal, toWrite }: { proposal: WorkoutProposal; toWrite: boolean }) {
  return (
      <table>
        <thead>
          <tr>
            <th scope="col">{copy.exercise}</th><th scope="col">{copy.warmUp}</th><th scope="col">{copy.target}</th>
            <th scope="col">{copy.substitutes}</th>{toWrite && <th scope="col">{copy.done}</th>}
          </tr>
        </thead>
        <tbody>
          {proposal.items.map((item, index) => (
            <tr key={item.group.exercise_id}>
              <th scope="row">{index + 1}. {item.group.exercise_name}<span>{groupTitle(item.group)}</span></th>
              <td>{warmUpText(item.warm_ups) ?? copy.noWarmUp}</td>
              <td><strong>{plannedLine(item, true)}</strong><span>{plannedAim(item)}</span></td>
              <td>
                {item.substitutes.map((found) => (
                  <span key={found.group.exercise_id}>{found.group.exercise_name}: {plannedLine(found, true)}</span>
                ))}
              </td>
              {toWrite && <td className="done-cell" />}
            </tr>
          ))}
        </tbody>
      </table>
  )
}

/** Printed instead of the page. */
function PrintSheet({ proposal }: { proposal: WorkoutProposal }) {
  return (
    <section className="print-sheet">
      <h1>{copy.printHeading(formatDate(proposal.as_of), proposal.gym?.name ?? null)}</h1>
      <p>{copy.printNote(proposal.version)}</p>
      <SheetTable proposal={proposal} toWrite />
    </section>
  )
}

export function NextWorkoutPage({ notify }: { notify: (text: string) => void }) {
  const [choice, setChoice] = useState<PlanChoice>(noChoice)
  const [rejecting, setRejecting] = useState(false)
  const [sheet, setSheet] = useState(false)
  const narrow = useMediaQuery(NARROW)
  const resource = useResource<NextWorkoutData>(nextWorkoutPath(choice))
  const gyms = useResource<PlanGym[]>('/planning/gyms')
  const saved = useResource<WorkoutProposal[]>('/planning/proposals?limit=10')
  const action = useAction()
  const starting = useStartWorkout()
  const data = resource.latest
  const proposal = data?.proposal ?? null
  const gym = proposal?.gym ? gyms.latest?.find((item) => item.id === proposal.gym?.id) : undefined
  const busy = action.pending || resource.pending
  const changes = data ? changeLines(data.changes) : []
  // A decision removes the button that made it. The focus then goes to what replaced it, not to the top.
  const section = useRef<HTMLElement>(null)
  const focusNext = useRef<string | null>(null)
  const printNext = useRef(false)
  const isStored = Boolean(proposal?.id)
  useEffect(() => {
    if (busy) return
    if (focusNext.current !== null) {
      const target = section.current?.querySelector<HTMLElement>(focusNext.current)
      focusNext.current = null
      if (document.activeElement === document.body) target?.focus()
    }
    if (printNext.current) {
      printNext.current = false
      // Only now the page shows the stored proposal, which is the one to compare the workout with.
      if (isStored) window.print()
    }
  }, [busy, isStored])

  const refresh = () => { resource.refresh(); saved.refresh() }
  const change = (shown: WorkoutProposal, value: Partial<PlanChoice>) => setChoice(withChoice(choice, shown, value))

  /**
   * A refused write means that the page is outdated, or that a proposal was stored just before, so
   * the page reads the current one and keeps the error.
   */
  async function decide<T>(work: () => Promise<T>): Promise<T> {
    try {
      return await work()
    } catch (error) {
      refresh()
      throw error
    }
  }

  /** A decision needs a stored proposal, so an unsaved one is stored first, exactly as shown. */
  async function stored(shown: WorkoutProposal, accept = false): Promise<WorkoutProposal> {
    return shown.id ? shown : write<WorkoutProposal>('/planning/proposals', 'POST', saveInput(shown, accept))
  }

  async function accept(shown: WorkoutProposal) {
    const current = await stored(shown, true)
    if (current.status === 'proposed') await write(proposalPath(current.id!, '/accept'), 'POST')
  }

  function decideToAccept(shown: WorkoutProposal, print: boolean) {
    void action.run(() => decide(() => accept(shown)), () => {
      notify(copy.accepted)
      focusNext.current = '.plan-actions .button'
      printNext.current = print
      refresh()
    })
  }

  async function swap(shown: WorkoutProposal, position: number, exerciseId: string) {
    const current = await stored(shown)
    await write(proposalPath(current.id!, '/swap'), 'POST', { item_id: current.items[position].id, exercise_id: exerciseId })
  }

  async function reject(shown: WorkoutProposal, reason: string, avoid: string[]) {
    const current = await stored(shown)
    await write(proposalPath(current.id!, '/reject'), 'POST', { reason: reason || null, avoid })
  }

  return (
    <>
      <div className="screen-only next-workout">
        <PageHeader title={copy.title} tabs={<PlanningTabs current={links.nextWorkout} />} />
        <p className="muted plan-intro">{copy.intro} {copy.difference}</p>

        {proposal && (
          <section className="panel history-controls plan-controls" aria-label={copy.controls}>
            <label>{copy.date}
              <input type="date" value={choice.asOf ?? proposal.as_of}
                onChange={(event) => change(proposal, { asOf: event.currentTarget.value || null })} />
            </label>
            <label className="plan-gym-choice">{copy.gym}
              <select value={proposal.gym?.id ?? 'any'} onChange={(event) => change(proposal, { gym: event.currentTarget.value })}>
                <option value="any">{copy.anyGym}</option>
                {gyms.latest?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
              </select>
            </label>
            <label>{copy.exercises}
              <select value={proposal.size.exercises_chosen ? proposal.size.exercises : ''}
                onChange={(event) => change(proposal, { exercises: Number(event.currentTarget.value) || null })}>
                <option value="">{sizeOption(proposal, 'exercises')}</option>
                {exerciseCounts.map((value) => <option key={value} value={value}>{value}</option>)}
              </select>
            </label>
            <label>{copy.sets}
              <select value={proposal.size.sets_chosen ? proposal.size.sets : ''}
                onChange={(event) => change(proposal, { sets: Number(event.currentTarget.value) || null })}>
                <option value="">{sizeOption(proposal, 'sets')}</option>
                {setCounts.map((value) => <option key={value} value={value}>{value}</option>)}
              </select>
            </label>
            <p className="hint">
              {proposal.size.workouts
                ? copy.sizeUsual(proposal.size.workouts, formatSets(proposal.size.sessions_per_week))
                : copy.sizeDefault}
              {(proposal.size.exercises_from_settings || proposal.size.sets_from_settings) && <>
                {' '}{copy.sizeOwn} <a className="text-link" href={links.settings}>{messages.settings.title}</a>.
              </>}
              {proposal.size.sets_from_profile && <>
                {' '}{copy.sizeProfile(labels.trainingProfile[proposal.profile])}{' '}
                <a className="text-link" href={links.settings}>{messages.settings.title}</a>.
              </>}
              {!proposal.gym && ` ${copy.anyGymHint}`}
            </p>
            {gym && (
              <GymEquipment key={`${gym.id}-${gym.equipment_types.join()}-${gym.assumed}`} gym={gym} onSaved={(value) => {
                notify(copy.gymTypes.done(value.name))
                gyms.refresh()
                resource.refresh()
              }} />
            )}
          </section>
        )}
        {!data && <ResourceFeedback {...resource} />}
        <Feedback text={action.error ?? starting.error} error />

        {proposal && proposal.items.length === 0 && <div className="panel empty-state"><p>{copy.empty}</p></div>}
        {proposal && proposal.items.length > 0 && (
          <section ref={section} className="panel editor-section target-section" aria-label={copy.itemsLabel} aria-busy={busy}>
            <h2>{copy.statusFor(formatDate(proposal.as_of))}{proposal.gym && ` · ${proposal.gym.name}`}</h2>
            {data && data.regenerated.length > 0 && <p className="muted">{copy.regenerated.short}</p>}
            {data && data.profile !== proposal.profile && (
              <div className="plan-profile">
                <p>{copy.otherProfile(labels.trainingProfile[proposal.profile], labels.trainingProfile[data.profile])}</p>
                <button type="button" className="button secondary small" disabled={busy}
                  onClick={() => setChoice(withCurrentProfile(choice, proposal, dateKey(new Date())))}>
                  {copy.withProfile(labels.trainingProfile[data.profile])}
                </button>
              </div>
            )}
            {data?.regenerated.includes('profile_changed') && choice.currentProfile && (
              <div className="plan-profile">
                <button type="button" className="button secondary small" disabled={busy}
                  onClick={() => setChoice(noChoice)}>{copy.backToSaved}</button>
              </div>
            )}
            {/* In sight all the time, because a swap is made far below. */}
            <div className="actions plan-actions">
              {isAccepted(proposal) && (
                <button type="button" className={`button ${narrow ? 'secondary' : 'primary'}`} disabled={busy} onClick={() => window.print()}>
                  <Printer size={18} aria-hidden="true" />{copy.print}
                </button>
              )}
              {isAccepted(proposal) && (
                <button type="button" className={`button ${narrow ? 'primary' : 'secondary'}`} disabled={busy || starting.pending}
                  onClick={() => starting.start((context) => fromProposal(proposal, context))}>
                  <Timer size={18} aria-hidden="true" />{messages.train.title}
                </button>
              )}
              {(proposal.status === null || proposal.status === 'proposed') && (
                <>
                  <button type="button" className="button primary" disabled={busy} onClick={() => decideToAccept(proposal, true)}>
                    <Printer size={18} aria-hidden="true" />{copy.acceptPrint}
                  </button>
                  <button type="button" className="button secondary" disabled={busy} onClick={() => decideToAccept(proposal, false)}>
                    <Check size={18} aria-hidden="true" />{copy.accept}
                  </button>
                </>
              )}
              <button type="button" className="button secondary" onClick={() => setSheet(true)}>
                <FileText size={18} aria-hidden="true" />{copy.sheet}
              </button>
              {!proposal.id && (
                <button type="button" className="button secondary" disabled={busy} onClick={() => {
                  void action.run(() => decide(() => stored(proposal)), () => { notify(copy.saved); refresh() })
                }}><Save size={18} aria-hidden="true" />{copy.save}</button>
              )}
              <button type="button" className="button secondary" disabled={busy} onClick={() => setRejecting(true)}>
                <X size={18} aria-hidden="true" />{copy.reject}
              </button>
              <StatusBadge status={proposal.status} />
            </div>
            <ol className="target-list">
              {proposal.items.map((item, index) => (
                <ItemRow key={item.place + index} item={item} position={index + 1} disabled={busy} onSwap={(exerciseId, name) => {
                  void action.run(() => decide(() => swap(proposal, index, exerciseId)), () => {
                    notify(copy.swapped(name, item.group.exercise_name))
                    focusNext.current = `.plan-item:nth-child(${index + 1}) h3 a`
                    refresh()
                  })
                }} />
              ))}
            </ol>
            <p className="hint">{proposal.id && `${copy.waiting} `}{copy.substituteHint}</p>
          </section>
        )}
        {data && data.regenerated.length > 0 && (
          <section className="panel editor-section plan-changes" aria-label={copy.regenerated.title}>
            <h2>{copy.regenerated.title}</h2>
            <ul className="plan-reasons">
              {data.regenerated.map((item) => <li key={item}>{copy.regenerated.reasons[item]}</li>)}
            </ul>
            {changes.length > 0 && (
              <>
                <h3>{copy.regenerated.changes}</h3>
                <ul className="plan-reasons">{changes.map((line) => <li key={line}>{line}</li>)}</ul>
              </>
            )}
          </section>
        )}
        {proposal && shownNotes(proposal).length > 0 && (
          <section className="panel editor-section" aria-label={copy.notesTitle}>
            <h2>{copy.notesTitle}</h2>
            <ul className="plan-reasons">
              {shownNotes(proposal).map((note, index) => <li key={`${note.code}-${index}`}>{planNoteText(note)}</li>)}
            </ul>
          </section>
        )}
        {proposal && <BalanceTable regions={proposal.regions} />}
        {!saved.latest && <ResourceFeedback {...saved} />}
        {saved.latest && <SavedProposals items={saved.latest.filter((item) => item.id !== proposal?.id)} />}
        {proposal && <p className="muted page-intro">{copy.rules(labels.trainingProfile[proposal.profile], proposal.version)}</p>}
      </div>
      {sheet && proposal && (
        <Dialog wide title={copy.sheetTitle} onClose={() => setSheet(false)}>
          <div className="sheet-view">
            <h3>{copy.printHeading(formatDate(proposal.as_of), proposal.gym?.name ?? null)}</h3>
            <SheetTable proposal={proposal} toWrite={false} />
          </div>
        </Dialog>
      )}
      {rejecting && proposal && (
        <RejectDialog proposal={proposal} onClose={() => setRejecting(false)} onReject={async (reason, avoid) => {
          await decide(() => reject(proposal, reason, avoid))
          notify(copy.rejected)
          refresh()
        }} />
      )}
      {proposal && proposal.items.length > 0 && <PrintSheet proposal={proposal} />}
    </>
  )
}
