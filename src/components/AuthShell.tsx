import { ReactNode } from "react";
import BackgroundSlideshow from "./BackgroundSlideshow";
import BrandFooter from "./BrandFooter";
import Logo from "./Logo";
import regattaPhoto from "../assets/backgrounds/canoe-race.jpg";

/** Shared responsive shell for sign-in, signup and account setup screens. */
export default function AuthShell({ children, compact = false }: { children: ReactNode; compact?: boolean }) {
  return (
    <div className="auth-shell">
      <BackgroundSlideshow />
      <div className={"auth-layout" + (compact ? " auth-compact" : "")}>
        <main className="auth-card glass pop-in">{children}</main>
        <aside className="auth-visual">
          <img src={regattaPhoto} alt="" />
          <div className="auth-visual-copy">
            <Logo size={48} tone="onDark" link={false} />
            <span className="label">Learn · Speak · Belong</span>
            <h2>Discover the stories, language and traditions of Bonny.</h2>
            <p>Explore the history and learn Ibani one step at a time.</p>
          </div>
        </aside>
      </div>
      <BrandFooter />
    </div>
  );
}
