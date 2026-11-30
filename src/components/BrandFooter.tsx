import { BRAND } from "../config/brand";

const PATHS: Record<string, string> = {
  facebook: "M13.5 21v-8h2.7l.4-3.2h-3.1V7.8c0-.9.3-1.5 1.6-1.5h1.7V3.4c-.3 0-1.3-.1-2.4-.1-2.4 0-4 1.5-4 4.1v2.4H7.7V13h2.7v8h3.1z",
  x: "M17.8 3h3l-6.6 7.5L22 21h-6.1l-4.8-6.2L5.6 21h-3l7-8L2 3h6.2l4.3 5.7L17.8 3zm-1 16.2h1.7L7.3 4.7H5.5l11.3 14.5z",
  instagram: "M7.5 3h9A4.5 4.5 0 0 1 21 7.5v9a4.5 4.5 0 0 1-4.5 4.5h-9A4.5 4.5 0 0 1 3 16.5v-9A4.5 4.5 0 0 1 7.5 3zm0 1.8A2.7 2.7 0 0 0 4.8 7.5v9a2.7 2.7 0 0 0 2.7 2.7h9a2.7 2.7 0 0 0 2.7-2.7v-9a2.7 2.7 0 0 0-2.7-2.7h-9zM12 7.6a4.4 4.4 0 1 1 0 8.8 4.4 4.4 0 0 1 0-8.8zm0 1.8a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 0 0 0-5.2zm4.7-3.1a1 1 0 1 1 0 2 1 1 0 0 1 0-2z",
  youtube: "M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2C2 8.8 2 12 2 12s0 3.2.4 4.8a2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8c.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3L10 15z",
};

/** "Powered by Apex", copyright and social links. Used on the welcome screen, sign in and settings. */
export default function BrandFooter({ tone = "onDark" }: { tone?: "onDark" | "normal" }) {
  return (
    <footer className={"brand-foot " + tone}>
      <div className="socials" aria-label="Follow us">
        {BRAND.social.map((s) => (
          <a key={s.id} href={s.url} target="_blank" rel="noopener noreferrer" aria-label={`${BRAND.app} on ${s.label}`} className="social-link">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d={PATHS[s.id]} /></svg>
          </a>
        ))}
      </div>
      <p className="powered">{BRAND.app} <span>Powered by</span> <b>{BRAND.company}</b></p>
      <p className="copy">© {BRAND.year} {BRAND.company}. All rights reserved.</p>
    </footer>
  );
}
