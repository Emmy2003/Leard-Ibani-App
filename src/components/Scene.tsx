import { useId } from "react";

/*
  Placeholder illustrations drawn in SVG so no image files are needed.
  Replace by swapping <Scene/> for an <img> once real artwork is ready.
*/
type Props = { scene: string };

const SKY: Record<string, [string, string]> = {
  river: ["#0a2a5e", "#f29b3b"],
  canoe: ["#07224d", "#e2764a"],
  kingdom: ["#0b1f4b", "#f2b544"],
  drums: ["#10184a", "#d9633e"],
  welcome: ["#001b44", "#fa9802"],
};

export default function Scene({ scene }: Props) {
  const id = useId().replace(/:/g, "");
  const [top, bottom] = SKY[scene] || SKY.river;
  const showCanoe = scene === "canoe" || scene === "river" || scene === "welcome";
  const showEgret = scene === "welcome" || scene === "kingdom";
  const showStars = scene !== "kingdom";
  const sunX = scene === "canoe" ? 120 : scene === "drums" ? 300 : 230;
  return (
    <div className="scene" role="img" aria-label="Illustration">
      <svg viewBox="0 0 400 280" preserveAspectRatio="xMidYMid slice">
        <defs>
          <linearGradient id={`sky${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={top} />
            <stop offset="1" stopColor={bottom} />
          </linearGradient>
          <linearGradient id={`water${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#12507a" />
            <stop offset="1" stopColor="#031a33" />
          </linearGradient>
        </defs>
        <rect width="400" height="280" fill={`url(#sky${id})`} />
        {showStars &&
          [30, 90, 150, 210, 270, 340, 60, 320].map((x, i) => (
            <circle key={i} cx={x} cy={18 + ((i * 29) % 70)} r={i % 3 === 0 ? 1.6 : 1} fill="#fff" opacity="0.7" />
          ))}
        <circle cx={sunX} cy="150" r="46" fill="#ffe2aa" opacity="0.95" />
        <circle cx={sunX} cy="150" r="70" fill="#ffe2aa" opacity="0.15" />
        {/* mangrove line */}
        <g fill="#04142b">
          {[0, 46, 98, 150, 205, 262, 318, 368].map((x, i) => (
            <ellipse key={i} cx={x + 20} cy={150 - (i % 3) * 5} rx={30 + (i % 2) * 10} ry={20 + (i % 3) * 5} />
          ))}
          {scene === "kingdom" && (
            <g>
              <rect x="170" y="108" width="60" height="42" />
              <path d="M160 108l40-30 40 30z" />
              <rect x="196" y="126" width="10" height="24" fill="#f2b544" />
            </g>
          )}
        </g>
        <rect y="150" width="400" height="130" fill={`url(#water${id})`} />
        {[170, 190, 212, 236, 260].map((y, i) => (
          <path
            key={y}
            d={`M0 ${y} Q 50 ${y - 6} 100 ${y} T 200 ${y} T 300 ${y} T 400 ${y}`}
            fill="none"
            stroke="#ffe2aa"
            strokeOpacity={0.18 - i * 0.02}
            strokeWidth="2"
          />
        ))}
        <path d="M0 152 H400" stroke="#ffe2aa" strokeOpacity="0.6" strokeWidth="2" />
        {scene === "drums" && (
          <g>
            {[120, 170, 220].map((x, i) => (
              <g key={x}>
                <ellipse cx={x} cy={205 - i * 6} rx="26" ry="9" fill="#f2b544" />
                <path d={`M${x - 26} ${205 - i * 6} v38 a26 9 0 0 0 52 0 v-38`} fill="#8a4b22" />
              </g>
            ))}
          </g>
        )}
        {showCanoe && (
          <g>
            <path d="M120 188 q80 34 170 0 q-18 30 -85 32 q-62 -2 -85 -32z" fill="#06142b" />
            <path d="M120 188 H290" stroke="#fa9802" strokeWidth="3" />
            <path d="M205 188 V150" stroke="#06142b" strokeWidth="3" />
            <circle cx="205" cy="144" r="6" fill="#06142b" />
          </g>
        )}
        {showEgret && (
          <g transform="translate(40 96) scale(0.9)" fill="#fff">
            <path d="M10 38c0-8 9-12 19-10 5 1 9 4 11 6l9 2c-4 5-10 8-18 9-10 2-21 0-21-7z" />
            <path d="M40 31c7-6-2-11 2-17 2-3 6-3 7-1" fill="none" stroke="#fff" strokeWidth="3.6" strokeLinecap="round" />
            <circle cx="50" cy="12" r="3.2" />
            <path d="M52 11l10 2.4-10 2.4z" fill="#fa9802" />
            <path d="M30 46l-1 13" stroke="#fa9802" strokeWidth="2.6" strokeLinecap="round" />
          </g>
        )}
      </svg>
    </div>
  );
}
