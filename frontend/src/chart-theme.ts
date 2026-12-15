/**
 * Chart colors for the dark panel surface #181d19. The series are the first three dark-mode slots
 * of the dataviz reference palette, in fixed order. `validate_palette.js --mode dark --surface
 * #181d19 --pairs all` passed on 2026-12-15: worst CVD ΔE 12.8, worst normal-vision ΔE 19.4, all
 * at least 3:1 against the surface. Text uses the page's text colors, never a series color.
 */
export const chartTheme = {
  surface: '#181d19',
  grid: '#303b33',
  axis: '#5b6b5e',
  tick: '#a7b3a9',
  series: ['#338ced', '#e76624', '#00a888'],
  fontSize: 13,
} as const
