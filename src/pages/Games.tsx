import { Link } from "react-router-dom";
import Icon, { IconName } from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { hasSampleWords, useAppState } from "../api";

const GAMES: { id: string; to: string; title: string; text: string; icon: IconName; bait?: boolean }[] = [
  { id: "fishing", to: "/games/fishing", title: "Fishing Boat Adventure", text: "Tap the fish with the right Ibani word before time runs out. Costs 1 bait.", icon: "bait", bait: true },
  { id: "match", to: "/games/match", title: "Word Match", text: "Pair each Ibani word with its meaning. Free to play.", icon: "cards" },
  { id: "listen", to: "/games/listen", title: "Listen & Pick", text: "Hear a word and choose what it means. Free to play.", icon: "sound" },
];

export default function Games() {
  const { bait, gameBest, user } = useAppState();
  return (
    <>
      <div className="row"><h1 className="display grow">Games</h1><SampleTag sample={hasSampleWords()} /></div>
      <p className="muted">Practise your words by playing. You have <b>{bait}</b> bait. Finish a lesson to earn more.</p>
      <div className="games-grid">
        {GAMES.map((g) => (
          <Link key={g.id} to={user?.guest && g.bait ? "/signup" : g.to} className="card game-card">
            <span className="option-icon"><Icon name={g.icon} size={26} /></span>
            <b className="h3">{g.title}</b>
            <span className="muted">{g.text}</span>
            {user?.guest && g.bait ? <span className="pill">Free account</span> : <span className="pill">Best: {gameBest[g.id] || 0}</span>}
          </Link>
        ))}
      </div>
    </>
  );
}
