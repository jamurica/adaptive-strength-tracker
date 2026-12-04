import { Activity, CalendarDays, ClipboardList, Dumbbell, Plus } from 'lucide-react'
import { dateKey, formatDate } from './dates'
import { useResource } from './hooks'
import { labels, locale, messages } from './messages'
import { links } from './navigation'
import type { DashboardData } from './types'
import { PageHeader, ResourceFeedback } from './ui'

const copy = messages.dash
const formatNumber = new Intl.NumberFormat(locale)

const metricDefinitions = [
  { key: 'completed_workouts', label: copy.completed, icon: CalendarDays },
  { key: 'logged_sets', label: copy.loggedSets, icon: Dumbbell },
  { key: 'draft_workouts', label: copy.drafts, icon: ClipboardList },
] as const

function TrainingActivity({ weeks }: { weeks: DashboardData['weekly_activity'] }) {
  const maximum = Math.max(1, ...weeks.map((week) => week.workouts))
  const hasActivity = weeks.some((week) => week.workouts > 0)
  return (
    <section className="panel activity-panel">
      <header className="panel-heading">
        <h2><Activity size={20} aria-hidden="true" />{copy.activity}</h2>
        <span className="muted">{copy.activityPeriod}</span>
      </header>
      <ul className="activity-chart">
        {weeks.map((week) => {
          const date = formatDate(week.week_start, { month: 'short', day: 'numeric' })
          return (
            <li key={week.week_start} title={copy.weekCount(date, week.workouts)}>
              <span className="sr-only">{copy.weekCount(date, week.workouts)}</span>
              <div className="activity-column" aria-hidden="true">
                {week.workouts > 0 && (
                  <div className={`activity-bar${week.workouts / maximum < .2 ? ' small-bar' : ''}`} style={{ height: `${week.workouts / maximum * 100}%` }}>
                    <span>{formatNumber.format(week.workouts)}</span>
                  </div>
                )}
              </div>
              <span className="activity-label" aria-hidden="true">{date}</span>
            </li>
          )
        })}
      </ul>
      {!hasActivity && <p className="muted activity-empty">{copy.noActivity}</p>}
    </section>
  )
}

export function Dashboard() {
  const resource = useResource<DashboardData>(`/dashboard?as_of=${dateKey(new Date())}`)
  const { data } = resource
  return (
    <>
      <PageHeader title={messages.dashboard} />
      <section className="workout-hero">
        <div>
          <h2>{copy.heroTitle}</h2>
          <p>{copy.heroText}</p>
        </div>
        <a className="button primary" href={links.workoutNew}>
          <Plus size={20} aria-hidden="true" />{messages.startWorkout}
        </a>
      </section>
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <dl className="metrics">
            {metricDefinitions.map(({ key, label, icon: Icon }) => (
              <div key={key} className="panel metric">
                <dt><Icon size={18} aria-hidden="true" />{label}</dt>
                <dd>{formatNumber.format(data[key])}</dd>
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
    </>
  )
}
