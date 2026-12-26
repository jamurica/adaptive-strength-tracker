import { useEffect, useRef, useState } from 'react'
import { write } from './api'
import { formatDate } from './dates'
import { useAction, useResource } from './hooks'
import { labels, messages } from './messages'
import { formatSets, plannedLine } from './planning-format'
import { formatShare, rangeChangeText, sameWorkout, valueText, weightGroups } from './settings-format'
import type { PreviewExercise, ProfileName, ProfilePreview, SettingsRead, TrainingProfile } from './types'
import { Feedback, ResourceFeedback } from './ui'

const copy = messages.settings.profile
const names = labels.trainingProfile

function AllValues({ profile }: { profile: TrainingProfile }) {
  return (
    <details className="editor-details">
      <summary>{copy.all(names[profile.name])}</summary>
      <div className="profile-values">
        <h3>{copy.weightsTitle}</h3>
        <dl>
          {weightGroups(profile).map(({ weight, regions }) => (
            <div key={weight}><dt>{copy.weight(weight)}</dt><dd>{regions}</dd></div>
          ))}
        </dl>
        <h3>{copy.rangesTitle}</h3>
        <dl>
          {profile.ranges.map(({ low, high, exercises }) => (
            <div key={`${low}-${high}`}>
              <dt>{messages.settings.ranges.reps(low, high)}</dt><dd>{exercises.join(', ')}</dd>
            </div>
          ))}
          <div><dt>{messages.settings.ranges.reps(profile.low, profile.high)}</dt><dd>{copy.otherExercises}</dd></div>
        </dl>
        {profile.max_rise !== null && <p>{copy.maxRise(formatShare(profile.max_rise))}</p>}
        <h3>{copy.limitsTitle}</h3>
        <p>
          {profile.map_limits
            ? copy.limits(String(profile.map_limits[0]), String(profile.map_limits[1])) : copy.noLimits}
        </p>
        <p className="muted">{copy.version(profile.version)}</p>
      </div>
    </details>
  )
}

function Workout({ title, items }: { title: string; items: PreviewExercise[] }) {
  return (
    <div>
      <h5>{title}</h5>
      {items.length === 0 ? <p className="muted">{copy.noWorkout}</p> : (
        <ol>
          {items.map((item) => (
            <li key={item.exercise_name}>
              <strong>{item.exercise_name}</strong>{' '}
              <span>{plannedLine({ ...item, group: { loading_convention: item.loading_convention } }, true)}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

/** What the profile would change. It can be used only from here, so nobody chooses it without seeing this. */
function Changes({ name, maxRise, current, pending, onUse, onKeep }: {
  name: ProfileName
  maxRise: number | null
  current: ProfileName
  pending: boolean
  onUse: () => void
  onKeep: () => void
}) {
  const preview = useResource<ProfilePreview>(`/settings/profiles/${name}/preview`)
  const data = preview.data
  const saved = data && copy.staysSaved(data.open_targets, data.waiting_proposals)
  return (
    <section className="profile-changes" aria-labelledby="profile-changes" aria-busy={preview.pending}>
      <h3 id="profile-changes">{copy.changesTitle(names[name])}</h3>
      <ResourceFeedback {...preview} />
      {data && (
        <>
          <p className="muted">{copy.changesIntro}</p>
          <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.valuesTable}>
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">{copy.value}</th><th scope="col">{copy.with(names[current])}</th>
                  <th scope="col">{copy.with(names[name])}</th>
                </tr>
              </thead>
              <tbody>
                {data.values.map((item) => (
                  <tr key={item.name}>
                    <th scope="row">{copy.names[item.name]}</th><td>{valueText(item.now)}</td><td>{valueText(item.then)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h4>{copy.rangesTitle}</h4>
          <p>
            {copy.ranges(data.ranges.length, data.trained_exercises)}
            {data.ranges.length > 0 && maxRise !== null && ` ${copy.maxRise(formatShare(maxRise))}`}
            {data.own_ranges > 0 && ` ${copy.ownRanges(data.own_ranges)}`}
          </p>
          {data.ranges.length > 0 && (
            <ul className="profile-list">
              {data.ranges.map((item) => (
                <li key={item.exercise_id}><strong>{item.exercise_name}</strong> <span>{rangeChangeText(item)}</span></li>
              ))}
            </ul>
          )}
          <h4>{copy.workoutTitle(formatDate(data.workout_on))}</h4>
          {sameWorkout(data) ? <p>{copy.sameWorkout}</p> : (
            <div className="profile-workouts">
              <Workout title={copy.with(names[current])} items={data.workout_now} />
              <Workout title={copy.with(names[name])} items={data.workout_then} />
            </div>
          )}
          <h4>{copy.levelsTitle}</h4>
          {data.levels.length === 0 ? <p>{copy.sameLevels}</p> : (
            <ul className="profile-list">
              {data.levels.map((item) => (
                <li key={item.region}>
                  {copy.level(
                    labels.bodyRegion[item.region], labels.volumeLevel[item.now], labels.volumeLevel[item.then],
                    formatSets(item.weighted_sets_per_week),
                  )}
                </li>
              ))}
            </ul>
          )}
          <h4>{copy.staysTitle}</h4>
          <p>{copy.stays}{saved && ` ${saved}`}</p>
          <div className="actions">
            <button type="button" className="button primary" disabled={pending} onClick={onUse}>
              {pending ? messages.saving : copy.use(names[name])}
            </button>
            <button type="button" className="button secondary" disabled={pending} onClick={onKeep}>
              {copy.keep(names[current])}
            </button>
          </div>
        </>
      )}
    </section>
  )
}

/** `revision` changes with the owner's values and ranges, so that an open preview is read again. */
export function TrainingProfiles({ settings, revision, notify, onChange }: {
  settings: SettingsRead
  revision: string
  notify: (text: string) => void
  onChange: (settings: SettingsRead) => void
}) {
  const current = settings.profile.name
  const [picked, setPicked] = useState<ProfileName | null>(null)
  const shown = picked ?? current
  const choices = useRef<HTMLFieldSetElement>(null)
  const action = useAction()
  const caution = copy.caution[shown]
  const profile = settings.profiles.find((item) => item.name === shown)

  // The buttons of the preview go away with it, so the focus returns to the choice once it can be used again.
  const focusNext = useRef(false)
  useEffect(() => {
    if (!focusNext.current || action.pending) return
    focusNext.current = false
    choices.current?.querySelector<HTMLInputElement>('input:checked')?.focus()
  }, [shown, current, action.pending])

  return (
    <section className="panel editor-section records-group" aria-labelledby="settings-profile">
      <h2 id="settings-profile">{copy.title}</h2>
      <p className="muted settings-text">{copy.intro}</p>
      <p>{copy.current(names[current], copy.source[settings.profile.source])}</p>
      <fieldset ref={choices} className="profile-choices" disabled={action.pending}>
        <legend className="hidden-text">{copy.choose}</legend>
        {settings.profiles.map((item) => (
          <label key={item.name} className="profile-choice">
            <input type="radio" name="training-profile" value={item.name} checked={item.name === shown}
              aria-describedby={`profile-${item.name}`} onChange={() => setPicked(item.name)} />
            <span className="profile-name">
              {names[item.name]}{item.name === current && <span className="action-badge">{copy.inUse}</span>}
            </span>
            <span id={`profile-${item.name}`} className="hint">
              {copy.about[item.name]} <span>{copy.facts(copy.sets(item.sets), item.low, item.high)}</span>
            </span>
          </label>
        ))}
      </fieldset>
      {caution && <p className="settings-text">{caution}</p>}
      {profile && <AllValues key={profile.name} profile={profile} />}
      <Feedback text={action.error} error />
      {shown !== current && (
        <Changes key={`${shown}-${revision}`} name={shown} maxRise={profile?.max_rise ?? null} current={current} pending={action.pending}
          onKeep={() => { focusNext.current = true; setPicked(null) }}
          onUse={() => {
            void action.run(() => write<SettingsRead>('/settings/profile', 'PUT', { profile: shown }), (result) => {
              focusNext.current = true
              setPicked(null)
              onChange(result)
              notify(copy.used(names[shown]))
            })
          }} />
      )}
    </section>
  )
}
