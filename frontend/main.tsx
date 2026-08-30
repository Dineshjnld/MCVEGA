import { Component, useEffect, useState, type ErrorInfo, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import MCVEGAApp from "./components/MCVEGAApp";
import "./app/globals.css";

type RootBoundaryState = { error: Error | null };

/** Keep a client-side module/runtime exception from presenting as a white page. */
class RootBoundary extends Component<{ children: ReactNode }, RootBoundaryState> {
  state: RootBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): RootBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("[MCVEGA] application render failed", error, info.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main className="fatal-error" role="alert">
        <div className="fatal-error-mark">MC</div>
        <p className="eyebrow">MCVEGA / OPERATIONS</p>
        <h1>The application needs a reload</h1>
        <p>
          A client-side module failed before the interface could render. Reload
          this session to recover. Backend services are unaffected.
        </p>
        <details>
          <summary>Technical details</summary>
          <code>{this.state.error.message || "Unknown client error"}</code>
        </details>
        <button className="button button-primary" onClick={() => window.location.reload()}>
          Reload application
        </button>
      </main>
    );
  }
}

function routeSection() {
  const segment = window.location.pathname.split("/").filter(Boolean)[0];
  return segment || "dashboard";
}

function AppRouter() {
  const [section, setSection] = useState(routeSection);

  useEffect(() => {
    const onPopState = () => setSection(routeSection());
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  return <MCVEGAApp section={section} onSectionChange={setSection} />;
}

createRoot(document.getElementById("root")!).render(
  <RootBoundary>
    <AppRouter />
  </RootBoundary>,
);
