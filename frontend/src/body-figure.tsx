import type { KeyboardEvent } from 'react'
import { detailLines, regionShapes, silhouette } from './body-shapes'
import type { BodyRegion, BodyView } from './body-shapes'
import type { VolumeLevel } from './types'

export interface RegionState {
  level: VolumeLevel
  /** Full accessible name: the region, its value and its level in words. */
  label: string
}

interface BodyFigureProps {
  view: BodyView
  label: string
  regions: Record<BodyRegion, RegionState>
  selected: BodyRegion | null
  previewed: BodyRegion | null
  /** ID of the tooltip that describes the previewed region. */
  tooltipId: string
  onSelect: (region: BodyRegion) => void
  /** The region under the pointer or with keyboard focus and its element, or null to hide it at once. */
  onPreview: (region: BodyRegion | null, element?: Element) => void
  /** The pointer entered a region. The page may wait a moment before it replaces an open tooltip. */
  onEnter: (region: BodyRegion, element: Element) => void
  /** The pointer left a region. The page may keep the tooltip a moment, so the pointer can reach it. */
  onLeave: () => void
}

const mirror = 'scale(-1 1)'

function Halves({ path }: { path: string }) {
  return <><path d={path} /><path d={path} transform={mirror} /></>
}

/** One view of the figure. Each region is a button; both body halves belong to it. */
export function BodyFigure({
  view, label, regions, selected, previewed, tooltipId, onSelect, onPreview, onEnter, onLeave,
}: BodyFigureProps) {
  const handleKey = (event: KeyboardEvent, region: BodyRegion) => {
    if (event.key === 'Escape') onPreview(null)
    if (event.key !== 'Enter' && event.key !== ' ') return
    event.preventDefault()
    onSelect(region)
  }
  return (
    <svg className="body-figure" viewBox="-96 0 192 428" role="group" aria-label={label}>
      <g className="body-base" aria-hidden="true">
        <ellipse cx="0" cy="28" rx="16.5" ry="22" />
        <Halves path={silhouette} />
      </g>
      {regionShapes[view].map(({ region, path }) => (
        <g
          key={region} className="body-region" data-region={region} data-level={regions[region].level}
          role="button" tabIndex={0} aria-label={regions[region].label} aria-pressed={selected === region}
          aria-describedby={previewed === region ? tooltipId : undefined}
          onClick={() => onSelect(region)} onKeyDown={(event) => handleKey(event, region)}
          onFocus={(event) => onPreview(region, event.currentTarget)} onBlur={() => onPreview(null)}
          onPointerEnter={(event) => onEnter(region, event.currentTarget)} onPointerLeave={onLeave}
        >
          <Halves path={path} />
        </g>
      ))}
      <g className="body-detail" aria-hidden="true"><Halves path={detailLines[view]} /></g>
    </svg>
  )
}
