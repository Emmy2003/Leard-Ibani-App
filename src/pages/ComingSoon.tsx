import { Link } from "react-router-dom";
import SampleTag from "../components/SampleTag";

/*
  Temporary screen for sections that are built in the next stages.
  Each one is replaced by its real screen as the checklist is ticked off.
*/
export default function ComingSoon({ title, text }: { title: string; text: string }) {
  return (
    <>
      <h1 className="display">{title}</h1>
      <div className="card coming">
        <span className="pill">Next build stage</span>
        <p>{text}</p>
        <SampleTag />
        <Link to="/home" className="btn btn-secondary btn-sm">
          Back to Learn
        </Link>
      </div>
    </>
  );
}
