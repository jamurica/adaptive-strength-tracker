import type { ReactNode } from 'react'
import { chartTheme } from './chart-theme'
import { messages } from './messages'

export type MarkerShape = 'circle' | 'diamond'

/** A marker style: measured values are filled, estimated values hollow; shape tells the series apart. */
export interface MarkerStyle {
  color: string
  shape: MarkerShape
  filled: boolean
}

/**
 * One data marker with a 2 px surface ring, so it stays legible where lines cross. Hollow markers
 * are filled with the surface. Recharts also calls this for missing values, which draw nothing.
 */
export function Marker({
  cx, cy, style, radius = 4.5,
}: { cx?: number | null; cy?: number | null; style: MarkerStyle; radius?: number }) {
  if (cx == null || cy == null) return <g />
  const fill = style.filled ? style.color : chartTheme.surface
  if (style.shape === 'diamond') {
    const r = radius * 1.3
    const points = `${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`
    return (
      <g>
        <polygon points={points} fill={chartTheme.surface} stroke={chartTheme.surface} strokeWidth={6} strokeLinejoin="round" />
        <polygon points={points} fill={fill} stroke={style.color} strokeWidth={2} strokeLinejoin="round" />
      </g>
    )
  }
  return (
    <g>
      <circle cx={cx} cy={cy} r={radius + 2} fill={chartTheme.surface} />
      <circle cx={cx} cy={cy} r={radius} fill={fill} stroke={style.color} strokeWidth={2} />
    </g>
  )
}

/** A legend key: a short line in the series' style with its marker. */
export function LegendKey({ style, dashed }: { style: MarkerStyle; dashed: boolean }) {
  return (
    <svg className="legend-key" width="36" height="16" viewBox="0 0 36 16" aria-hidden="true">
      <line x1="2" y1="8" x2="34" y2="8" stroke={style.color} strokeWidth={2} strokeDasharray={dashed ? '6 4' : undefined} />
      <Marker cx={18} cy={8} style={style} radius={4} />
    </svg>
  )
}

/**
 * A chart with its text alternative. The caption summarizes the data in words, and the data table
 * repeats every plotted value, so nothing depends on seeing the chart or on color.
 */
export function ChartFigure({
  label, summary, legend, table, children,
}: {
  label: string
  summary: string
  legend?: ReactNode
  table: ReactNode
  children: ReactNode
}) {
  return (
    <figure className="chart-figure" aria-label={label}>
      <figcaption className="muted">{summary}</figcaption>
      {legend}
      <div className="chart-canvas">{children}</div>
      <details className="editor-details">
        <summary>{messages.charts.dataTable}</summary>
        {table}
      </details>
    </figure>
  )
}
