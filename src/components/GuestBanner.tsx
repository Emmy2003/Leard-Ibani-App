import { Link } from "react-router-dom";
import Icon from "./Icon";

/** Shown to guests on every app screen. */
export default function GuestBanner() {
  return (
    <div className="guest-banner" role="note">
      <Icon name="info" size={20} />
      <span className="grow"><b>Guest mode.</b> Some lessons, stories and games are locked, and progress stays on this device.</span>
      <Link to="/signup" className="btn btn-primary btn-sm">Create free account</Link>
    </div>
  );
}
