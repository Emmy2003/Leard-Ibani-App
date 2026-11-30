import { useTheme } from "../theme/ThemeProvider";

/*
  LOGO
  Two files in /public: logo-white.png (for dark backgrounds) and
  logo-navy.png (for light backgrounds). The right one is chosen from the
  current theme. Use tone="onDark" when the logo sits on a photo or navy panel.
*/
type Tone = "auto" | "onDark";

export function LogoMark({ size = 64, tone = "auto" }: { size?: number; tone?: Tone }) {
  const { effective } = useTheme();
  const white = tone === "onDark" || effective === "dark";
  return (
    <img
      src={white ? "/logo-white.png" : "/logo-navy.png"}
      alt=""
      width={size}
      height={size}
      style={{ objectFit: "contain", display: "block" }}
    />
  );
}

type Props = { size?: number; wordmark?: boolean; tagline?: boolean; stacked?: boolean; tone?: Tone };

export default function Logo({ size = 44, wordmark = true, tagline = false, stacked = false, tone = "auto" }: Props) {
  return (
    <div className="logo" style={stacked ? { flexDirection: "column", textAlign: "center" } : undefined} aria-label="Learn Ibani" role="img">
      <span className="logo-mark" style={{ width: size, height: size }}>
        <LogoMark size={size} tone={tone} />
      </span>
      {wordmark && (
        <span style={tone === "onDark" ? { color: "#fff" } : undefined}>
          <span className="logo-word" style={{ fontSize: Math.max(18, size * 0.42), display: "block" }}>
            Learn Ibani
          </span>
          {tagline && <span style={{ fontSize: 13, opacity: 0.8 }}>Learn. Speak. Belong.</span>}
        </span>
      )}
    </div>
  );
}
