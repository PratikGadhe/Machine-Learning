import { Component } from 'react'

/** Keep the menu usable if a page fails to draw. */
export default class ErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
        <p>This page could not be shown.</p>
        <button type="button" className="button-secondary mt-2" onClick={() => location.reload()}>
          Reload
        </button>
      </div>
    )
  }
}
