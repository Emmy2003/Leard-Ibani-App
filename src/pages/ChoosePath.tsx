import { useNavigate } from "react-router-dom";
import Icon, { IconName } from "../components/Icon";
import Logo from "../components/Logo";
import { PathChoice, routeFor, updateUser, getState } from "../api";

const PATHS: { id: PathChoice; title: string; text: string; icon: IconName }[] = [
  { id: "history", title: "Read the history", text: "Illustrated stories about Bonny.", icon: "stories" },
  { id: "language", title: "Learn the language", text: "Short lessons, games and badges.", icon: "learn" },
  { id: "video", title: "Watch the history video", text: "Short videos with a quick quiz after each.", icon: "videos" },
];

export default function ChoosePath() {
  const nav = useNavigate();

  function choose(path: PathChoice) {
    updateUser({ path });
    const user = getState().user;
    nav(user ? routeFor(user) : "/", { replace: true });
  }

  return (
    <div className="ob">
      <div className="ob-inner">
        <div className="ob-top">
          <Logo size={34} />
        </div>
        <div className="stack" style={{ gap: 6 }}>
          <h1 className="display">What would you like to do first?</h1>
          <p className="muted">You can switch any time from the menu.</p>
        </div>
        <div className="stack ob-path-options">
          {PATHS.map((p) => (
            <button key={p.id} className="option" onClick={() => choose(p.id)}>
              <span className="option-icon">
                <Icon name={p.icon} size={26} />
              </span>
              <span className="grow">
                <b>{p.title}</b>
                <span className="muted">{p.text}</span>
              </span>
              <Icon name="right" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
