import { Component, ReactNode } from "react";

/** If a screen crashes, show a friendly message instead of a blank page. */
export default class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: unknown) {
    console.error("Screen crashed:", error);
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="ob"><div className="ob-inner" style={{ alignItems: "center", textAlign: "center", justifyContent: "center", gap: 16 }}>
        <h1 className="display">Something went wrong</h1>
        <p className="muted">Your progress is safe. Please reload the page.</p>
        <button className="btn btn-primary" onClick={() => (window.location.href = "/")}>Reload</button>
      </div></div>
    );
  }
}
