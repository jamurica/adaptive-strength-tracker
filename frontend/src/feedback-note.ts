import { createContext } from 'react'
import type { ReactNode } from 'react'

/** Lets a build of AST show some texts in its own way, such as with a link. By default every text is shown as it is. */
export const FeedbackNote = createContext<(text: string) => ReactNode>(() => null)
