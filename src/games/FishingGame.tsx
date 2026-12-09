import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Word, finishGame, getUnlockedWords, spendBait, useAppState } from "../api";
import { firstAnswer, uniqueByMeaning } from "../lib/grade";

/*
  FISHING BOAT ADVENTURE
  The English meaning shows at the top. Tap the fish carrying the matching Ibani word.
  60 seconds a round. Costs 1 bait. Right tap +10 (combo multiplier), wrong tap breaks the combo.
*/
const ROUND = 60;
const WORD_TIME = 9;
const COLORS = ["#f4a259", "#8fd694", "#7cc6e8", "#f2d36b", "#e58f8f", "#b9a3e3"];
type Fish = { w: Word; len: number; h: number; dir: number; x: number; y: number; vx: number; wob: number; color: string; state: "swim" | "caught" | "flee"; t: number; x0: number; y0: number; alpha: number };
type Floater = { x: number; y: number; text: string; color: string; life: number };

function FishingInner() {
  const app = useAppState();
  const cv = useRef<HTMLCanvasElement>(null);
  const g = useRef({
    words: [] as Word[], fishes: [] as Fish[], floaters: [] as Floater[], W: 0, H: 0, waterTop: 0, trees: [] as { x: number; r: number; roots: number }[],
    mode: "idle" as "idle" | "play" | "over", timeLeft: ROUND, targetLeft: WORD_TIME, score: 0, combo: 0, caught: 0, tries: 0,
    target: null as Word | null, lastId: "", missed: {} as Record<string, string>, clock: 0, flash: 0, flashColor: "",
  });
  const [phase, setPhase] = useState<"start" | "play" | "over">("start");
  const [hud, setHud] = useState({ score: 0, combo: 0, target: "", time: 1, word: 0 });
  const [summary, setSummary] = useState({ score: 0, coins: 0, acc: 0, best: false, missed: [] as [string, string][] });

  // The game loop runs 60 times a second, but the screen only needs to change when a number the player can see changes.
  const shown = useRef("");
  const sync = useCallback(() => {
    const s = g.current;
    const next = {
      score: s.score,
      combo: s.combo,
      target: s.target ? firstAnswer(s.target.english) : "",
      time: Math.round(Math.max(0, s.timeLeft / ROUND) * 200) / 200,
      word: Math.round(Math.max(0, s.targetLeft / WORD_TIME) * 100) / 100,
    };
    const key = JSON.stringify(next);
    if (key === shown.current) return;
    shown.current = key;
    setHud(next);
  }, []);

  useEffect(() => {
    const canvas = cv.current!;
    const ctx = canvas.getContext("2d")!;
    const s = g.current;
    s.words = uniqueByMeaning(getUnlockedWords()); // two fish must never both be "the right one"
    const FONT = '700 14px Inter, system-ui, sans-serif';
    const rnd = (n: number) => { const x = Math.sin(n * 9301 + 49297) * 233280; return x - Math.floor(x); };

    function resize() {
      const r = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      s.W = r.width; s.H = r.height; s.waterTop = s.H * 0.3;
      canvas.width = Math.round(s.W * dpr); canvas.height = Math.round(s.H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      s.trees = [];
      for (let x = -20, i = 0; x < s.W + 40; x += 38 + rnd(i) * 22, i++) s.trees.push({ x, r: 20 + rnd(i + 7) * 22, roots: 3 + Math.floor(rnd(i + 3) * 3) });
    }
    resize();
    const ro = new ResizeObserver(resize); ro.observe(canvas);

    const spawn = (w: Word) => {
      ctx.font = FONT;
      const len = Math.max(96, ctx.measureText(w.ibani).width + 56);
      const dir = Math.random() < 0.5 ? 1 : -1;
      const lo = s.waterTop + 70, hi = s.H - 40;
      const boost = s.mode === "play" ? (1 - s.timeLeft / ROUND) * 30 : 0;
      s.fishes.push({ w, len, h: len * 0.4, dir, x: dir > 0 ? -len : s.W + len, y: lo + Math.random() * Math.max(10, hi - lo),
        vx: dir * (38 + Math.random() * 42 + boost), wob: Math.random() * 6, color: COLORS[Math.floor(Math.random() * COLORS.length)], state: "swim", t: 0, x0: 0, y0: 0, alpha: 1 });
    };
    const pickOff = () => {
      const on = new Set(s.fishes.filter((f) => f.state === "swim").map((f) => f.w.id));
      const pool = s.words.filter((w) => !on.has(w.id));
      const list = pool.length ? pool : s.words;
      return list[Math.floor(Math.random() * list.length)];
    };
    const topUp = () => {
      let n = s.fishes.filter((f) => f.state === "swim").length;
      const want = s.W < 520 ? 5 : 7;
      while (n < want && s.words.length) { spawn(pickOff()); n++; }
    };
    const nextTarget = () => {
      const others = s.words.filter((w) => w.id !== s.lastId);
      const pool = others.length ? others : s.words;
      s.target = pool[Math.floor(Math.random() * pool.length)];
      s.lastId = s.target.id; s.targetLeft = WORD_TIME;
      if (!s.fishes.some((f) => f.state === "swim" && f.w.id === s.target!.id)) spawn(s.target);
    };
    const miss = (w: Word) => { s.missed[w.ibani] = firstAnswer(w.english); };
    const floater = (x: number, y: number, text: string, color: string) => s.floaters.push({ x, y, text, color, life: 1 });

    function endRound() {
      s.mode = "over";
      const r = finishGame("fishing", s.score);
      setSummary({ score: s.score, coins: r.coins, acc: s.tries ? Math.round((s.caught / s.tries) * 100) : 0, best: r.newBest && s.score > 0, missed: Object.entries(s.missed) });
      setPhase("over");
    }

    function onTap(px: number, py: number) {
      if (s.mode !== "play" || !s.target) return;
      for (let i = s.fishes.length - 1; i >= 0; i--) {
        const f = s.fishes[i];
        if (f.state !== "swim") continue;
        const dx = (px - f.x) / (f.len / 2 + 8), dy = (py - f.y) / (f.h / 2 + 12);
        if (dx * dx + dy * dy > 1) continue;
        s.tries++;
        if (f.w.id === s.target.id) {
          s.combo++; s.caught++;
          const pts = 10 * (1 + Math.min(4, Math.floor((s.combo - 1) / 3)));
          s.score += pts; f.state = "caught"; f.t = 0; f.x0 = f.x; f.y0 = f.y;
          floater(f.x, f.y - 10, "+" + pts, "#5fd38d"); s.flash = 0.25; s.flashColor = "rgba(95,211,141,.18)";
          nextTarget();
        } else {
          s.combo = 0; miss(s.target); f.state = "flee"; f.vx = f.dir * 260;
          floater(f.x, f.y - 10, "Not that one", "#ff6b5e"); s.flash = 0.25; s.flashColor = "rgba(255,107,94,.18)";
        }
        sync();
        return;
      }
    }
    const down = (e: PointerEvent) => { const r = canvas.getBoundingClientRect(); onTap(e.clientX - r.left, e.clientY - r.top); };
    canvas.addEventListener("pointerdown", down);

    (canvas as any).__start = () => {
      Object.assign(s, { score: 0, combo: 0, caught: 0, tries: 0, missed: {}, timeLeft: ROUND, floaters: [], fishes: [], lastId: "", mode: "play" });
      topUp(); nextTarget(); sync(); setPhase("play");
    };

    function update(dt: number) {
      s.clock += dt;
      for (let i = s.fishes.length - 1; i >= 0; i--) {
        const f = s.fishes[i];
        f.wob += dt * 3;
        if (f.state === "swim") {
          f.x += f.vx * dt; f.y += Math.sin(f.wob) * 9 * dt;
          if (f.dir > 0 ? f.x > s.W + f.len : f.x < -f.len) {
            s.fishes.splice(i, 1);
            if (s.mode === "play" && s.target && f.w.id === s.target.id && !s.fishes.some((o) => o.state === "swim" && o.w.id === s.target!.id)) spawn(s.target);
          }
        } else if (f.state === "flee") { f.x += f.vx * dt; f.alpha -= dt * 1.4; if (f.alpha <= 0) s.fishes.splice(i, 1); }
        else { f.t += dt / 0.55; if (f.t >= 1) s.fishes.splice(i, 1); }
      }
      for (let j = s.floaters.length - 1; j >= 0; j--) { s.floaters[j].life -= dt * 0.9; s.floaters[j].y -= 34 * dt; if (s.floaters[j].life <= 0) s.floaters.splice(j, 1); }
      if (s.flash > 0) s.flash -= dt;
      if (s.mode === "play" && s.target) {
        s.timeLeft -= dt; s.targetLeft -= dt;
        if (s.targetLeft <= 0) { s.combo = 0; miss(s.target); floater(s.W / 2, s.waterTop + 60, "Too slow", "#ff6b5e"); nextTarget(); }
        if (s.timeLeft <= 0) { s.timeLeft = 0; endRound(); }
        sync();
      }
      topUp();
    }

    function drawScene() {
      const { W, H, waterTop: wt } = s;
      let gr = ctx.createLinearGradient(0, 0, 0, wt);
      gr.addColorStop(0, "#10303b"); gr.addColorStop(0.6, "#7a4b4a"); gr.addColorStop(1, "#f4a259");
      ctx.fillStyle = gr; ctx.fillRect(0, 0, W, wt);
      ctx.fillStyle = "rgba(255,226,170,.92)"; ctx.beginPath(); ctx.arc(W * 0.76, wt - 16, 32, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#0a2a2f"; ctx.strokeStyle = "#0a2a2f"; ctx.lineWidth = 2;
      s.trees.forEach((t) => {
        ctx.beginPath(); ctx.ellipse(t.x, wt - t.r * 0.7, t.r * 1.1, t.r * 0.8, 0, 0, Math.PI * 2); ctx.fill();
        for (let k = 0; k < t.roots; k++) { const rx = t.x + (k - (t.roots - 1) / 2) * 9; ctx.beginPath(); ctx.moveTo(t.x, wt - t.r * 0.5); ctx.quadraticCurveTo(rx, wt - t.r * 0.2, rx + (k - 1) * 3, wt + 2); ctx.stroke(); }
      });
      gr = ctx.createLinearGradient(0, wt, 0, H); gr.addColorStop(0, "#1d6f78"); gr.addColorStop(1, "#07262c");
      ctx.fillStyle = gr; ctx.fillRect(0, wt, W, H - wt);
      ctx.strokeStyle = "rgba(233,241,236,.12)"; ctx.lineWidth = 1.5;
      for (let i = 0; i < 6; i++) {
        const y = wt + 18 + i * ((H - wt - 30) / 6); ctx.beginPath();
        for (let x = 0; x <= W; x += 12) { const yy = y + Math.sin(x / 38 + s.clock * (0.8 + i * 0.1) + i) * 3; x === 0 ? ctx.moveTo(x, yy) : ctx.lineTo(x, yy); }
        ctx.stroke();
      }
      ctx.strokeStyle = "rgba(244,162,89,.55)"; ctx.lineWidth = 2; ctx.beginPath();
      for (let x = 0; x <= W; x += 10) { const y = wt + Math.sin(x / 30 + s.clock * 1.4) * 2; x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); }
      ctx.stroke();
    }
    function drawFish(f: Fish) {
      let x = f.x, y = f.y, sc = 1;
      if (f.state === "caught") {
        const p = Math.min(1, f.t), bx = s.W / 2, by = s.waterTop + Math.sin(s.clock * 1.6) * 3;
        x = f.x0 + (bx - f.x0) * p; y = f.y0 + (by - 12 - f.y0) * p - Math.sin(p * Math.PI) * 70; sc = 1 - 0.55 * p;
      }
      ctx.save(); ctx.globalAlpha = Math.max(0, f.alpha); ctx.translate(x, y); ctx.scale(sc, sc);
      ctx.save(); ctx.scale(f.dir, 1);
      const rx = f.len * 0.4, ry = f.h / 2, sway = Math.sin(f.wob * 2) * 4;
      ctx.fillStyle = f.color; ctx.beginPath(); ctx.moveTo(-rx + 4, 0); ctx.lineTo(-rx - f.len * 0.18, -ry * 0.8 + sway); ctx.lineTo(-rx - f.len * 0.18, ry * 0.8 + sway); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "rgba(6,25,29,.18)"; ctx.beginPath(); ctx.ellipse(0, ry * 0.35, rx * 0.9, ry * 0.5, 0, 0, Math.PI); ctx.fill();
      ctx.fillStyle = "#06191d"; ctx.beginPath(); ctx.arc(rx * 0.72, -ry * 0.2, 2.6, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      ctx.font = FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillStyle = "#06191d"; ctx.fillText(f.w.ibani, -f.dir * 4, 1);
      ctx.restore();
    }
    function drawBoat() {
      const bx = s.W / 2, by = s.waterTop + Math.sin(s.clock * 1.6) * 3;
      ctx.save(); ctx.translate(bx, by); ctx.rotate(Math.sin(s.clock * 1.2) * 0.02);
      ctx.fillStyle = "#0a2a2f"; ctx.beginPath(); ctx.arc(-6, -40, 9, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.moveTo(-18, -4); ctx.quadraticCurveTo(-6, -36, 8, -4); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.ellipse(-6, -47, 14, 4, 0, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#0a2a2f"; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(2, -18); ctx.lineTo(58, -52); ctx.stroke();
      ctx.strokeStyle = "rgba(233,241,236,.7)"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(58, -52); ctx.lineTo(66, 34); ctx.stroke();
      ctx.fillStyle = "#ff6b5e"; ctx.beginPath(); ctx.arc(66, 34, 4, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#8a5a36"; ctx.beginPath(); ctx.moveTo(-86, -6); ctx.quadraticCurveTo(-62, 26, 0, 26); ctx.quadraticCurveTo(62, 26, 86, -6); ctx.quadraticCurveTo(0, 4, -86, -6); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = "#5a3a22"; ctx.lineWidth = 2; ctx.stroke(); ctx.restore();
    }
    function draw() {
      drawScene(); s.fishes.forEach(drawFish); drawBoat();
      ctx.font = FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      s.floaters.forEach((fl) => { ctx.globalAlpha = Math.max(0, fl.life); ctx.fillStyle = fl.color; ctx.fillText(fl.text, fl.x, fl.y); });
      ctx.globalAlpha = 1;
      if (s.flash > 0) { ctx.fillStyle = s.flashColor; ctx.fillRect(0, 0, s.W, s.H); }
    }

    let last = performance.now(), raf = 0;
    const frame = (now: number) => { const dt = Math.min(0.05, (now - last) / 1000); last = now; update(dt); draw(); raf = requestAnimationFrame(frame); };
    raf = requestAnimationFrame(frame);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); canvas.removeEventListener("pointerdown", down); s.mode = "idle"; };
  }, [sync]);

  function play() {
    if (!spendBait(1)) return;
    (cv.current as any).__start();
  }
  const mult = 1 + Math.min(4, Math.floor(Math.max(0, hud.combo - 1) / 3));

  return (
    <div className="stack">
      <div className="row" style={{ flexWrap: "wrap" }}>
        <Link to="/games" className="btn btn-ghost btn-sm">Back to games</Link>
        <span className="pill grow" style={{ textAlign: "center" }}>Bait: {app.bait}</span>
        <span className="pill">Best: {app.gameBest.fishing || 0}</span>
      </div>
      <div className="fish-stage">
        <div className="fish-hud">
          <div><span className="label">Catch the fish that means</span><b className="fish-word">{phase === "play" ? hud.target : "…"}</b></div>
          <div style={{ textAlign: "right" }}><b className="fish-word">{hud.score}</b><span className="label">{hud.combo >= 2 ? `Streak ${hud.combo} · x${mult}` : "Score"}</span></div>
        </div>
        <div className="bar" aria-hidden="true"><i style={{ transform: `scaleX(${phase === "play" ? hud.time : 0})` }} /></div>
        <div className="bar word" aria-hidden="true"><i style={{ transform: `scaleX(${phase === "play" ? hud.word : 0})` }} /></div>
        <canvas ref={cv} className="fish-canvas" aria-label="Fishing game. Tap the fish with the matching Ibani word." />
        {phase !== "play" && (
          <div className="fish-overlay">
            <div className="card stack" style={{ maxWidth: 420, width: "100%" }}>
              {phase === "start" ? (
                <>
                  <h2 className="h2">Ready to fish?</h2>
                  <p className="muted">Tap the fish whose Ibani word matches the English meaning at the top. Wrong taps break your streak.</p>
                </>
              ) : (
                <>
                  <h2 className="h2">Round over</h2>
                  <div className="result"><div><b>{summary.score}</b><span>Points</span></div><div><b>+{summary.coins}</b><span>Coins</span></div><div><b>{summary.acc}%</b><span>Accuracy</span></div></div>
                  {summary.best && <p className="ok-text">New best score!</p>}
                  {summary.missed.length > 0 && (
                    <>
                      <p className="label">Words to review</p>
                      <ul className="review">{summary.missed.map(([a, b]) => <li key={a}><strong>{a}</strong><span>{b}</span></li>)}</ul>
                    </>
                  )}
                </>
              )}
              <button className="btn btn-primary btn-block" onClick={play} disabled={app.bait < 1}>{phase === "start" ? "Play (1 bait)" : "Play again (1 bait)"}</button>
              {app.bait < 1 && <p className="muted">You are out of bait. <Link to="/home" className="link">Finish a lesson</Link> to earn more.</p>}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function FishingGame() {
  const { user } = useAppState();
  if (user?.guest)
    return (
      <div className="card stack" style={{ maxWidth: 520 }}>
        <h1 className="h2">Fishing Boat Adventure needs a free account</h1>
        <p className="muted">Guests can play Word Match and Listen &amp; Pick. Create a free account to unlock the fishing game.</p>
        <div className="row"><Link to="/signup" className="btn btn-primary">Create free account</Link><Link to="/games" className="btn btn-secondary">Back to games</Link></div>
      </div>
    );
  return <FishingInner />;
}
