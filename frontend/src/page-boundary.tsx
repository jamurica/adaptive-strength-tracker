import { Component } from 'react'
import type { ReactNode } from 'react'
import { messages } from './messages'
import { PageHeader } from './ui'

/**
 * Some pages load on demand. Without a connection that fails, and without this the whole application
 * would disappear, also during a workout. The key of the route brings the other pages back.
 */
export class PageBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <>
        <PageHeader title={messages.train.pageFailed}>
          <button type="button" className="button secondary" onClick={() => window.location.reload()}>{messages.train.reload}</button>
        </PageHeader>
        <p role="alert">{messages.train.pageFailedHint}</p>
      </>
    )
  }
}
