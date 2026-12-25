import { useEffect, useId, useRef, useState } from 'react'
import { AnalyticsTabs } from './analytics-nav'
import {
  effortParts, formatNumber, mapLegend, mapPeriodText, periodTotal, regionStates,
} from './analytics-format'
import { BodyFigure } from './body-figure'
import { bodyViews } from './body-shapes'
import type { BodyRegion } from './body-shapes'
import { dateKey } from './dates'
import { ExcludedNotes } from './excluded-notes'
import { useResource } from './hooks'
import { labels, messages } from './messages'
import { links } from './navigation'
import type { MapPeriodKind, MapRegion, MapRules, MuscleMapData, VolumeLevel } from './types'
import { Options, PageHeader, ResourceFeedback } from './ui'

const copy = messages.map
const tooltipExercises = 4
/** Height in pixels to keep free below a region before its tooltip moves above it. */
const tooltipSpace = 320
/** Milliseconds a tooltip stays after the pointer leaves its region, so the pointer can move onto it. */
const tooltipGrace = 300

function LevelMark({ level }: { level: VolumeLevel }) {
  return <span className="level-mark"><span className="level-key" data-level={level} aria-hidden="true" />{labels.volumeLevel[level]}</span>
}

/** Value, total of a longer period, performed sets and the effort split. Shared by tooltip and panel. */
function RegionNumbers({ row, data }: { row: MapRegion; data: MuscleMapData }) {
  return (
    <dl className="region-numbers">
      <div><dt>{copy.columns.perWeek}</dt><dd>{formatNumber(row.weighted_sets_per_week)}</dd></div>
      {data.period.kind === '28' && (
        <div><dt>{periodTotal(copy.columns.weighted, data.period)}</dt><dd>{formatNumber(row.weighted_sets)}</dd></div>
      )}
      <div><dt>{copy.columns.level}</dt><dd><LevelMark level={row.level} /></dd></div>
      <div><dt>{periodTotal(copy.columns.sets, data.period)}</dt><dd>{row.sets}</dd></div>
      {effortParts(row.effort, data.map_rules).map(({ label, sets }) => (
        <div key={label} className="effort-part"><dt>{label}</dt><dd>{sets}</dd></div>
      ))}
    </dl>
  )
}

function Legend({ rules }: { rules: MapRules }) {
  return (
    <div className="map-legend">
      <h3>{copy.legendTitle}</h3>
      <ul className="chart-legend">
        {mapLegend(rules).map(({ level, text }) => (
          <li key={level}><span className="level-key" data-level={level} aria-hidden="true" />{text}</li>
        ))}
      </ul>
      <p className="hint">{copy.heuristic}</p>
    </div>
  )
}

function RegionDetail({ row, data }: { row: MapRegion | null; data: MuscleMapData }) {
  if (!row) {
    return (
      <section className="panel editor-section map-detail" aria-label={copy.detailTitle}>
        <h2>{copy.detailTitle}</h2>
        <p className="muted">{copy.selectHint}</p>
      </section>
    )
  }
  const name = labels.bodyRegion[row.region]
  // Exercises and muscles are sums over the period, also over 28 days.
  const total = (label: string) => periodTotal(label, data.period)
  return (
    <section className="panel editor-section map-detail" aria-label={copy.detailLabel(name)}>
      <h2>{name}</h2>
      <RegionNumbers row={row} data={data} />
      <p className="hint">{copy.effortHint}</p>
      <h3>{copy.exercisesTitle}</h3>
      {row.exercises.length === 0 ? <p className="muted">{copy.noExercises}</p> : (
        <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.exercisesLabel(name)}>
          <table className="data-table volume-table">
            <thead>
              <tr>
                <th scope="col">{copy.exercise}</th>
                <th scope="col">{total(copy.columns.sets)}</th>
                <th scope="col">{total(copy.columns.weighted)}</th>
              </tr>
            </thead>
            <tbody>
              {row.exercises.map((item) => (
                <tr key={item.exercise_id}>
                  <th scope="row"><a className="text-link" href={links.progress(item.exercise_id)}>{item.exercise_name}</a></th>
                  <td>{item.sets}</td>
                  <td>{formatNumber(item.weighted_sets)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <h3>{copy.musclesTitle}</h3>
      {row.muscles.length > 1 && <p className="hint">{copy.musclesHint}</p>}
      <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.musclesLabel(name)}>
        <table className="data-table volume-table">
          <thead>
            <tr>
              <th scope="col">{copy.muscle}</th>
              <th scope="col">{total(copy.columns.direct)}</th>
              <th scope="col">{total(copy.columns.weighted)}</th>
            </tr>
          </thead>
          <tbody>
            {row.muscles.map((item) => (
              <tr key={item.muscle}>
                <th scope="row">{item.name}</th>
                <td>{item.direct_sets}</td>
                <td>{formatNumber(item.weighted_sets)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

/** The same numbers as the figure, for every region, so nothing depends on seeing the colors. */
function RegionTable({ data, selected, onSelect }: {
  data: MuscleMapData
  selected: BodyRegion | null
  onSelect: (region: BodyRegion) => void
}) {
  return (
    <section className="panel editor-section records-group" aria-label={copy.tableTitle}>
      <h2>{copy.tableTitle}</h2>
      <div className="table-scroll" role="region" tabIndex={0} aria-label={copy.tableLabel}>
        <table className="data-table volume-table map-table">
          <thead>
            <tr>
              <th scope="col">{copy.region}</th>
              <th scope="col">{copy.columns.perWeek}</th>
              <th scope="col">{copy.columns.level}</th>
              {data.period.kind === '28' && <th scope="col">{periodTotal(copy.columns.weighted, data.period)}</th>}
              <th scope="col">{periodTotal(copy.columns.sets, data.period)}</th>
              {effortParts(data.regions[0].effort, data.map_rules).map(({ label }) => <th key={label} scope="col">{label}</th>)}
              <th scope="col">{periodTotal(copy.columns.sessions, data.period)}</th>
            </tr>
          </thead>
          <tbody>
            {data.regions.map((row) => (
              <tr key={row.region} className={row.region === selected ? 'selected-row' : undefined}>
                <th scope="row">
                  <button
                    type="button" className="text-link" aria-pressed={row.region === selected}
                    onClick={() => onSelect(row.region)}
                  >{labels.bodyRegion[row.region]}</button>
                </th>
                <td><strong>{formatNumber(row.weighted_sets_per_week)}</strong></td>
                <td><LevelMark level={row.level} /></td>
                {data.period.kind === '28' && <td>{formatNumber(row.weighted_sets)}</td>}
                <td>{row.sets}</td>
                {effortParts(row.effort, data.map_rules).map(({ label, sets }) => <td key={label}>{sets}</td>)}
                <td>{row.sessions}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data.unassigned.sets > 0 && (
        <p className="hint">{copy.unassigned(data.unassigned.sets, data.unassigned.exercises.map((item) => item.exercise_name).join(', '))}</p>
      )}
      <ExcludedNotes excluded={data.excluded} />
    </section>
  )
}

interface Preview {
  region: BodyRegion
  left: number
  top: number
  above: boolean
}

export function MuscleMapPage() {
  const [asOf, setAsOf] = useState(() => dateKey(new Date()))
  const [period, setPeriod] = useState<MapPeriodKind>('7')
  const [selected, setSelected] = useState<BodyRegion | null>(null)
  const [preview, setPreview] = useState<Preview | null>(null)
  const views = useRef<HTMLDivElement>(null)
  const frame = useRef(0)
  const hideTimer = useRef(0)
  const tooltipId = useId()
  const resource = useResource<MuscleMapData>(
    asOf ? `/analytics/muscle-map?as_of=${encodeURIComponent(asOf)}&period=${period}` : null,
  )
  const data = resource.data
  const row = (region: BodyRegion | null) => data?.regions.find((item) => item.region === region) ?? null
  const previewed = preview && row(preview.region)

  // The tooltip sits just below the region, or above it near the bottom of the window. It is measured in
  // the next frame, because keyboard focus can still scroll the region into view.
  const keepPreview = () => window.clearTimeout(hideTimer.current)
  const showPreview = (region: BodyRegion | null, element?: Element) => {
    keepPreview()
    cancelAnimationFrame(frame.current)
    if (!region || !element) return setPreview(null)
    frame.current = requestAnimationFrame(() => {
      const area = views.current?.getBoundingClientRect()
      if (!area) return
      const box = element.getBoundingClientRect()
      const below = window.innerHeight - box.bottom
      const above = below < tooltipSpace && box.top > below
      setPreview({
        region, above, left: box.left + box.width / 2 - area.left, top: (above ? box.top - 8 : box.bottom + 8) - area.top,
      })
    })
  }
  // The pointer left a region or the tooltip. The tooltip stays a moment, so the pointer can move onto it
  // and read it there (WCAG 1.4.13). Escape and moving the focus away hide it at once.
  const leavePreview = () => {
    keepPreview()
    hideTimer.current = window.setTimeout(() => showPreview(null), tooltipGrace)
  }
  // On the way to an open tooltip the pointer can cross another region, so that region's tooltip waits
  // the same moment and is dropped if the pointer reaches the open one first.
  const enterPreview = (region: BodyRegion, element: Element) => {
    if (!preview || preview.region === region) return showPreview(region, element)
    keepPreview()
    hideTimer.current = window.setTimeout(() => showPreview(region, element), tooltipGrace)
  }
  useEffect(() => () => {
    cancelAnimationFrame(frame.current)
    window.clearTimeout(hideTimer.current)
  }, [])

  return (
    <>
      <PageHeader title={copy.title} />
      <AnalyticsTabs current={links.analyticsMap} />
      <div className="panel history-controls">
        <label>{copy.period}
          <select value={period} onChange={(event) => setPeriod(event.currentTarget.value as MapPeriodKind)}>
            <Options labels={copy.periods} />
          </select>
        </label>
        <label>{messages.analytics.asOf}
          <input type="date" required value={asOf} onChange={(event) => setAsOf(event.currentTarget.value)} />
        </label>
      </div>
      {!asOf && <p className="muted">{messages.analytics.dateRequired}</p>}
      <ResourceFeedback {...resource} />
      {data && (
        <>
          <div className="map-layout">
            <section className="panel editor-section map-panel" aria-label={copy.figureTitle}>
              <h2>{copy.figureTitle}</h2>
              <p className="muted">
                {mapPeriodText(data.period)}
                {!data.period.complete && <span className="week-open">{copy.inProgress}</span>}
              </p>
              <div className="body-views" ref={views}>
                {bodyViews.map((view) => (
                  <figure key={view}>
                    <figcaption>{copy.views[view]}</figcaption>
                    <BodyFigure
                      view={view} label={copy.figureLabel(copy.views[view])} regions={regionStates(data.regions)}
                      selected={selected} previewed={preview?.region ?? null} tooltipId={tooltipId}
                      onSelect={setSelected} onPreview={showPreview} onEnter={enterPreview} onLeave={leavePreview}
                    />
                  </figure>
                ))}
                {preview && previewed && (
                  <div
                    className="chart-tooltip map-tooltip" role="tooltip" id={tooltipId} data-above={preview.above || undefined}
                    style={{ left: `clamp(8.5rem, ${preview.left}px, calc(100% - 8.5rem))`, top: preview.top }}
                    onPointerEnter={keepPreview} onPointerLeave={leavePreview}
                  >
                    <strong>{labels.bodyRegion[previewed.region]}</strong>
                    <RegionNumbers row={previewed} data={data} />
                    {previewed.exercises.length > 0 && (
                      <p className="tooltip-heading" id={`${tooltipId}-exercises`}>
                        {copy.byExercise(periodTotal(copy.columns.weighted, data.period))}
                      </p>
                    )}
                    {previewed.exercises.length > 0 && (
                      <ul aria-labelledby={`${tooltipId}-exercises`}>
                        {previewed.exercises.slice(0, tooltipExercises).map((item) => (
                          <li key={item.exercise_id}>{copy.exerciseValue(item.exercise_name, formatNumber(item.weighted_sets))}</li>
                        ))}
                        {previewed.exercises.length > tooltipExercises && (
                          <li className="muted">{copy.moreExercises(previewed.exercises.length - tooltipExercises)}</li>
                        )}
                      </ul>
                    )}
                  </div>
                )}
              </div>
              <Legend rules={data.map_rules} />
            </section>
            <RegionDetail row={row(selected)} data={data} />
          </div>
          <RegionTable data={data} selected={selected} onSelect={setSelected} />
          <p className="muted page-intro">
            {copy.explanation} {messages.analytics.countedSets} {copy.rules(data.map_rules.version, data.model.version)}
            {' '}<a className="text-link" href={links.settings}>{copy.changeLimits}</a>
          </p>
        </>
      )}
    </>
  )
}
