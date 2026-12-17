import { Component, type ReactNode } from 'react'
export default class ErrorBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? (
      <div role="alert" className="panel">
        <h2>نمایش صفحه ممکن نشد.</h2>
        <a href="/">بازگشت به خانه</a>
      </div>
    ) : (
      this.props.children
    )
  }
}
