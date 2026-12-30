import { Activity, CalendarDays, CalendarRange, ChartColumn, ClipboardList, Dumbbell, NotebookPen, Plus, Timer } from 'lucide-react'
import { differenceText, formatNumber as formatAmount, optionalKg } from './analytics-format'
import { distanceText, durationText } from './cardio-format'
import { dateKey, formatDate } from './dates'
import { NARROW, useMediaQuery, useResource } from './hooks'
import { labels, locale, messages } from './messages'
import { links } from './navigation'
import { NextWorkoutSummary } from './next-summary'
import { groupTitle } from './records-format'
import type { CountTile, DashboardData, TrainingOverviewData } from './types'
import { PageHeader, ResourceFeedback } from './ui'

const copy = messages.dash
const formatNumber = new Intl.NumberFormat(locale)

// "Sets logged" counts every attempted set, unlike the counted sets of training analytics below.
const metricDefinitions = [
  { key: 'completed_workouts', label: copy.completed, icon: CalendarDays, note: null },
  { key: 'logged_sets', label: copy.loggedSets, icon: Dumbbell, note: copy.loggedSetsNote },
  { key: 'draft_workouts', label: copy.drafts, icon: ClipboardList, note: null },
] as const

function TrainingActivity({ weeks }: { weeks: DashboardData['weekly_activity'] }) {
  const maximum = Math.max(1, ...weeks.flatMap((week) => [week.workouts, week.cardio]))
  const hasCardio = weeks.some((week) => week.cardio > 0)
  const hasActivity = hasCardio || weeks.some((week) => week.workouts > 0)
  const current = weeks[weeks.length - 1]
  const bar = (value: number, kind = '') => value > 0 && (
    <div className={`activity-bar${value / maximum < .2 ? ' small-bar' : ''}${kind}`} style={{ height: `${value / maximum * 100}%` }}>
      <span>{formatNumber.format(value)}</span>
    </div>
  )
  return (
    <section className="panel activity-panel">
      <header className="panel-heading">
        <h2><Activity size={20} aria-hidden="true" />{copy.activity}</h2>
        <span className="muted">{copy.activityPeriod}</span>
      </header>
      {hasCardio && (
        <ul className="activity-legend">
          <li><span className="activity-key" aria-hidden="true" />{copy.activityWorkouts}</li>
          <li><span className="activity-key cardio" aria-hidden="true" />{messages.cardio.title}</li>
        </ul>
      )}
      <ul className="activity-chart">
        {weeks.map((week) => {
          const date = formatDate(week.week_start, { month: 'short', day: 'numeric' })
          return (
            <li key={week.week_start} title={copy.weekCount(date, week.workouts, week.cardio)}>
              <span className="sr-only">{copy.weekCount(date, week.workouts, week.cardio)}</span>
              <div className="activity-column" aria-hidden="true">
                {bar(week.workouts)}
                {bar(week.cardio, ' cardio')}
              </div>
              <span className="activity-label" aria-hidden="true">{date}</span>
            </li>
          )
        })}
      </ul>
      {hasCardio && (
        <p className="activity-cardio">
          {copy.cardioWeek(current.cardio, [
            current.cardio_duration_s > 0 && durationText(current.cardio_duration_s),
            current.cardio_distance_m > 0 && distanceText(current.cardio_distance_m, null),
          ].filter(Boolean).join(' · '))}{' '}
          <a className="text-link" href={links.cardio}>{copy.openCardio}</a>
        </p>
      )}
      {!hasActivity && <p className="muted activity-empty">{copy.noActivity}</p>}
    </section>
  )
}

function CountMetric({ label, tile }: { label: string; tile: CountTile }) {
  return (
    <div className="panel metric">
      <dt>{label}</dt>
      <dd>
        <span className="metric-value">{formatNumber.format(tile.current)}</span>
        <span className="metric-note">{copy.previous(formatNumber.format(tile.previous))}</span>
        <span className="metric-note">{copy.difference(differenceText(tile.difference, 'count'))}</span>
      </dd>
    </div>
  )
}

/** Indicators from GET /analytics/overview, computed by the V0.2b rules (ast-training-v2). */
function TrainingOverview({ data }: { data: TrainingOverviewData }) {
  const maximum = Math.max(1, ...data.top_muscles.map((item) => item.weighted_sets))
  return (
    <section className="panel overview-panel" aria-labelledby="training-overview">
      <header className="panel-heading">
        <h2 id="training-overview"><ChartColumn size={20} aria-hidden="true" />{copy.analyticsTitle}</h2>
        <a className="text-link" href={links.analyticsVolume}>{copy.openAnalytics}</a>
      </header>
      <p className="muted overview-note">
        {copy.analyticsPeriod}. {messages.analytics.countedSets}{' '}
        {messages.analytics.rules(data.model.version, data.strength_model.version)}
      </p>
      <dl className="metrics">
        <CountMetric label={copy.sessionsTile} tile={data.sessions} />
        <CountMetric label={copy.setsTile} tile={data.sets} />
      </dl>
      <div className="overview-lower">
        <div className="overview-block">
          <h3>{copy.topMuscles}</h3>
          <p className="hint">{copy.topMusclesHint}</p>
          {data.top_muscles.length === 0 ? <p className="muted empty-copy">{copy.noTopMuscles}</p> : (
            <ul className="bar-list">
              {data.top_muscles.map((item) => (
                <li key={item.muscle}>
                  <span className="bar-label">{item.name}</span>
                  <span className="bar-value">{copy.topMuscleValue(formatAmount(item.weighted_sets), item.direct_sets)}</span>
                  <span className="bar-track" aria-hidden="true">
                    <span className="bar-fill" style={{ width: `${(item.weighted_sets / maximum) * 100}%` }} />
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="overview-block">
          <h3>{copy.latest}</h3>
          {data.recent.length === 0 ? <p className="muted empty-copy">{copy.noLatest}</p> : (
            <ul className="recent-list">
              {data.recent.map(({ group, sessions, session }) => (
                <li key={[group.exercise_id, groupTitle(group)].join('|')}>
                  <div>
                    <a href={links.progress(group.exercise_id)}>{group.exercise_name}</a>
                    <span className="muted">{groupTitle(group)}</span>
                    <time dateTime={session.performed_on}>
                      {formatDate(session.performed_on)} · {copy.latestSessions(sessions)}
                    </time>
                  </div>
                  <dl className="latest-bests">
                    {group.loading_convention !== 'bodyweight' && (
                      <div>
                        <dt>{copy.bestLoad} <span className="kind-badge measured">{messages.records.kind.measured}</span></dt>
                        <dd>{optionalKg(session.best_load?.value_kg)}</dd>
                      </div>
                    )}
                    <div>
                      <dt>{copy.bestE1rm} <span className="kind-badge estimated">{messages.records.kind.estimated}</span></dt>
                      <dd>{optionalKg(session.best_raw_e1rm?.value_kg)}</dd>
                    </div>
                  </dl>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}

export function Dashboard() {
  // On a phone sets are logged one by one. On a PC the notebook is entered after the workout (DECISIONS 078).
  const narrow = useMediaQuery(NARROW)
  const fullForm = (
    <a key="form" className="button secondary" href={links.workoutNew}>
      <Plus size={20} aria-hidden="true" />{messages.enterWorkout}
    </a>
  )
  const setBySet = (
    <a key="sets" className={`button ${narrow ? 'primary' : 'secondary'}`} href={links.train}>
      <Timer size={20} aria-hidden="true" />{messages.train.title}
    </a>
  )
  const notebook = (
    <a key="notebook" className={`button ${narrow ? 'secondary' : 'primary'}`} href={links.notebookImport}>
      <NotebookPen size={20} aria-hidden="true" />{messages.notebook.title}
    </a>
  )
  const before = <NextWorkoutSummary key="before" headingId="next-workout" open={copy.openNext} primary={!narrow} />
  const after = (
    <section key="after" aria-labelledby="after-workout">
      <h2 id="after-workout">{copy.afterTitle}</h2>
      <p>{copy.afterText}</p>
      <div className="actions">{narrow ? [setBySet, fullForm, notebook] : [notebook, fullForm, setBySet]}</div>
    </section>
  )
  const today = dateKey(new Date())
  const resource = useResource<DashboardData>(`/dashboard?as_of=${today}`)
  const overview = useResource<TrainingOverviewData>(`/analytics/overview?as_of=${today}`)
  const { data } = resource
  return (
    <>
      <PageHeader title={messages.dashboard}>
        <a className="button secondary" href={links.month()}><CalendarRange size={17} aria-hidden="true" />{messages.month.title}</a>
      </PageHeader>
      <div className="workout-hero">{narrow ? [after, before] : [before, after]}</div>
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <dl className="metrics">
            {metricDefinitions.map(({ key, label, icon: Icon, note }) => (
              <div key={key} className="panel metric">
                <dt><Icon size={18} aria-hidden="true" />{label}</dt>
                <dd>
                  <span className="metric-value">{formatNumber.format(data[key])}</span>
                  {note && <span className="metric-note">{note}</span>}
                </dd>
              </div>
            ))}
          </dl>
          <div className="dashboard-lower">
            <TrainingActivity weeks={data.weekly_activity} />
            <section className="panel recent-panel">
              <header className="panel-heading">
                <h2>{copy.recent}</h2>
                <a className="text-link" href={links.history}>{copy.viewHistory}</a>
              </header>
              {!data.recent_workouts.length ? <p className="muted empty-copy">{copy.empty}</p> : (
                <ul className="recent-list">
                  {data.recent_workouts.map((workout) => (
                    <li key={workout.id}>
                      <div>
                        <a href={links.workout(workout.id)}>{workout.title}</a>
                        <time dateTime={workout.performed_on}>{formatDate(workout.performed_on)}</time>
                      </div>
                      <span className={`status-pill ${workout.status}`}>{labels.workoutStatus[workout.status]}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
      {/* One loading status at a time: the overview's appears once the dashboard has loaded. */}
      {!resource.pending && <ResourceFeedback {...overview} />}
      {overview.data && <TrainingOverview data={overview.data} />}
    </>
  )
}
