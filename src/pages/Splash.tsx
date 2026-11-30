import { Link, Navigate } from "react-router-dom";
import BackgroundSlideshow from "../components/BackgroundSlideshow";
import { LogoMark } from "../components/Logo";
import BrandFooter from "../components/BrandFooter";
import { routeFor, useAppState } from "../api";

export default function Splash() {
  const { user } = useAppState();
  if (user) return <Navigate to={routeFor(user)} replace />;
  return (
    <div className="splash">
      <BackgroundSlideshow />
      <div className="splash-in">
        <div />
        <div className="splash-mid">
          <span className="float-logo"><LogoMark size={110} tone="onDark" /></span>
          <h1 className="display rise" style={{ ["--d" as any]: "120ms" }}>Learn Ibani</h1>
          <p style={{ opacity: 0.9, fontSize: 18 }}>Learn. Speak. Belong.</p>
          <p style={{ opacity: 0.8, maxWidth: 360 }}>
          Welcome to Learn Ibani, A platform that teaches you the the history, culture and Language of the Bonny People.
          </p>
        </div>
        <div className="splash-actions">
          <Link to="/story" className="btn btn-primary btn-block">Get started</Link>
          <Link to="/login" className="btn btn-ghost btn-block">I already have an account</Link>
          <BrandFooter />
        </div>
      </div>
    </div>
  );
}
