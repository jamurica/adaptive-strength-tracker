/**
 * Original AST drawing of a simple figure, front and back (SOURCES.md). Each path is the half to the
 * right of the midline x = 0; `body-figure.tsx` mirrors it. The region IDs are those of the API.
 */
export const bodyViews = ['front', 'back'] as const
export type BodyView = (typeof bodyViews)[number]

export const bodyRegions = [
  'chest', 'shoulders', 'biceps', 'triceps', 'forearms', 'abdominals', 'obliques', 'lats',
  'upper_back', 'traps_neck', 'lower_back', 'glutes', 'quadriceps', 'hamstrings', 'adductors', 'calves',
] as const
export type BodyRegion = (typeof bodyRegions)[number]

export interface RegionShape {
  region: BodyRegion
  path: string
}

/** Neutral outline under the regions: trunk, arm, hand, leg and foot. The head is drawn separately. */
export const silhouette =
  'M0 46 L11 46 C11 57 14 61 24 65 C33 69 42 69 50 71 C61 74 67 84 67 99 C68 108 71 118 72 130 '
  + 'C73 137 75 143 77 150 C82 164 84 184 85 203 C88 210 91 219 89 229 C88 237 82 242 78 239 '
  + 'C73 235 72 220 74 207 C69 191 60 172 57 153 C53 141 50 130 49 117 C49 134 44 149 41 164 '
  + 'C40 176 43 188 47 200 C53 219 53 246 48 272 C45 288 42 298 41 309 C45 324 44 344 38 364 '
  + 'C35 376 32 386 31 397 C32 405 38 411 38 417 C37 422 20 422 16 418 C13 412 15 404 16 396 '
  + 'C15 384 12 370 12 354 C11 338 14 322 14 308 C12 290 7 262 3 226 L0 222 Z'

const shoulders = 'M42 73 C56 71 66 82 66 103 C62 108 55 107 49 110 C49 97 47 84 42 73 Z'
const upperArm = 'M50 113 C56 109 63 109 67 107 C70 119 72 131 72 143 C68 150 61 150 57 146 C53 136 50 124 50 113 Z'
const forearm = 'M58 151 C63 154 70 153 74 148 C80 163 83 183 83 202 L75 205 C71 190 61 171 58 151 Z'

export const regionShapes: Record<BodyView, readonly RegionShape[]> = {
  front: [
    { region: 'traps_neck', path: 'M1.25 52 L9.5 50 C10 60 14 64 24 67.5 C30 69.5 35 70.5 39 72 C27 73 12 75 1.25 78 Z' },
    { region: 'shoulders', path: shoulders },
    { region: 'chest', path: 'M1.25 81 C13 77 28 74.5 39.5 75 C44 84 47 97 46.5 109 C38 121 16 123 1.25 115 Z' },
    { region: 'biceps', path: upperArm },
    { region: 'forearms', path: forearm },
    { region: 'abdominals', path: 'M1.25 119 C10 123 19 123.5 27 121 C29 139 28 160 26 179 C22 194 11 208 1.25 214 Z' },
    { region: 'obliques', path: 'M30 121.5 C36 120 42.5 117 46.8 112.5 C47.3 132 42.5 148 38.6 163.5 C37.4 175 39.5 186 43 195.5 C36 194.5 29 197.5 23.5 202 C26 195 28 186.5 28.8 179.5 C31 161 32 140 30 121.5 Z' },
    { region: 'quadriceps', path: 'M16 215 C23 203 33 196 44 199 C50 219 50 246 45 271 C43 282 40 291 37 298 C31 303 23 302 18 297 C20 270 19 240 16 215 Z' },
    { region: 'adductors', path: 'M3.5 219 C7 218 10.5 216 13.5 213 C17 238 18 262 16.5 285 C11 268 6 244 3.5 219 Z' },
  ],
  back: [
    { region: 'traps_neck', path: 'M1.25 49 L9.5 49 C10 60 14 64 24 67.5 C30 69.5 35 70.5 39 72 C26 77 14 88 10 104 C8 113 5 122 1.25 129 Z' },
    { region: 'shoulders', path: shoulders },
    { region: 'upper_back', path: 'M40.5 74.5 C45 85 47 97 46.5 107 C36 111 23 112 11 112 C14 93 25 80 40.5 74.5 Z' },
    { region: 'triceps', path: upperArm },
    { region: 'forearms', path: forearm },
    { region: 'lats', path: 'M10 115 C23 115 36 114 46.5 110 C47 131 42 148 38.5 163 C26 158 14 141 8.5 121 Z' },
    { region: 'lower_back', path: 'M1.25 134 C4 131 6 127 7.5 124 C13 143 25 160 38 166 C37.5 174 38.5 181 40 187 C27 187 11 191 1.25 199 Z' },
    { region: 'glutes', path: 'M1.25 203 C11 194 27 190 41 190 C48 204 50 219 49 233 C37 243 14 243 3.5 232 C2 225 1.25 214 1.25 203 Z' },
    { region: 'hamstrings', path: 'M5 237 C17 246 36 246 49 237 C49 260 44 281 38 299 C31 304 22 304 17 299 C14 280 8 259 5 237 Z' },
    { region: 'calves', path: 'M16 313 C23 308 33 308 39.5 313 C43 329 41 347 35 364 C30 372 22 373 18 367 C13 350 13 330 16 313 Z' },
  ],
}

/** Thin lines inside a region that only suggest its form. */
export const detailLines: Record<BodyView, string> = {
  front: 'M1.25 140 L27 138 M1.25 160 L27 158 M1.25 180 L25 177',
  back: '',
}
