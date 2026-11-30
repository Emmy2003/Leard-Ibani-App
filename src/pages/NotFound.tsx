import { Link } from "react-router-dom";
import { LogoMark } from "../components/Logo";

export default function NotFound() {
  return (
    <div className="ob"><div className="ob-inner" style={{ alignItems: "center", textAlign: "center", justifyContent: "center", gap: 16 }}>
      <LogoMark size={72} />
      <h1 className="display">Page not found</h1>
      <p className="muted">That page does not exist or has moved.</p>
      <Link to="/" className="btn btn-primary">Go to the start</Link>
    </div></div>
  );
}
