import { ReactNode } from "react";
import BackgroundSlideshow from "./BackgroundSlideshow";
import BrandFooter from "./BrandFooter";

/** Rotating picture behind a centred card. */
export default function AuthShell({ children }: { children: ReactNode }) {
  return (
    <div className="auth-shell">
      <BackgroundSlideshow />
      <div className="auth-card glass pop-in">{children}</div>
      <BrandFooter />
    </div>
  );
}
