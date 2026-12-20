import type { KeyboardEvent } from 'react'
import { detailLines, regionShapes, silhouette } from './body-shapes'
import type { BodyRegion, BodyView } from './body-shapes'

export type VolumeLevel = 'none' | 'low' | 'moderate' | 'high'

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
  onSelect: (region: BodyRegion) => void
  /** The region under the pointer or with keyboard focus, or null when it is left. */
  onPreview: (region: BodyRegion | null) => void
}

const mirror = 'scale(-1 1)'

function Halves({ path }: { path: string }) {
  return <><path d={path} /><path d={path} transform={mirror} /></>
}

/** One view of the figure. Each region is a button; both body halves belong to it. */
export function BodyFigure({ view, label, regions, selected, onSelect, onPreview }: BodyFigureProps) {
  const activate = (event: KeyboardEvent, region: BodyRegion) => {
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
          onClick={() => onSelect(region)} onKeyDown={(event) => activate(event, region)}
          onFocus={() => onPreview(region)} onBlur={() => onPreview(null)}
          onPointerEnter={() => onPreview(region)} onPointerLeave={() => onPreview(null)}
        >
          <Halves path={path} />
        </g>
      ))}
      <g className="body-detail" aria-hidden="true"><Halves path={detailLines[view]} /></g>
    </svg>
  )
}
