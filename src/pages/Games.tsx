import { Link } from "react-router-dom";
import Icon, { IconName } from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { getReviewCount, hasSampleWords, useAppState } from "../api";

const GAMES: { id: string; to: string; title: string; text: string; icon: IconName; bait?: boolean }[] = [
  { id: "fishing", to: "/games/fishing", title: "Fishing Boat Adventure", text: "Type what the glowing fish's Ibani word means to reel it in. Costs 1 bait.", icon: "bait", bait: true },
  { id: "match", to: "/games/match", title: "Word Match", text: "Pair each Ibani word with its meaning. Free to play.", icon: "cards" },
  { id: "listen", to: "/games/listen", title: "Listen & Pick", text: "Hear a word and choose what it means. Free to play.", icon: "sound" },
  { id: "history", to: "/games/history", title: "Bonny History Quiz", text: "3 lives, a clock and a streak. Questions come from the stories you read. Free to play.", icon: "trophy" },
  { id: "spell", to: "/games/spell", title: "Spell It", text: "Hear a word and write it in Ibani, tone marks and all. Free to play.", icon: "edit" },
];

export default function Games() {
  const { gameBest, user } = useAppState();
  const review = getReviewCount();
  return (
    <>
      <div className="row">
        <Link to="/home" className="btn btn-ghost btn-sm">Back</Link>
        <h1 className="display grow">Games</h1>
        <SampleTag sample={hasSampleWords()} />
      </div>
      <p className="muted">Practise your words by playing. Finish a lesson to earn more bait for the fishing game.</p>
      {review > 0 && (
        <div className="card" role="status">
          <b>{review} {review === 1 ? "word needs" : "words need"} practice.</b>{" "}
          <span className="muted">Every game now brings these back first, until you get them right.</span>
        </div>
      )}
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
