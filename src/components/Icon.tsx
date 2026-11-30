const PATHS: Record<string, string> = {
  learn: "M2 5.5C4 4.5 7 4.5 12 7c5-2.5 8-2.5 10-1.5V19c-2-1-5-1-10 1.5C7 18 4 18 2 19V5.5z M12 7v13",
  stories: "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3V4z M8 8h7 M8 12h7",
  videos: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M10 8.5l6 3.5-6 3.5v-7z",
  games:
    "M6 8h12a4 4 0 0 1 4 4v2a3 3 0 0 1-5.2 2L15 14H9l-1.8 2A3 3 0 0 1 2 14v-2a4 4 0 0 1 4-4z M8 10.5v3 M6.5 12h3 M16 11.5h.01 M18 13h.01",
  profile: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M4 21a8 8 0 0 1 16 0",
  settings: "M4 7h10 M18 7h2 M4 17h2 M10 17h10 M16 5v4 M8 15v4",
  flame: "M12 3c1 3 4 5 4 9a4 4 0 0 1-8 0c0-1.5.6-2.6 1.5-3.6.3 1.2 1 1.8 1.7 1.8C11 8.6 10.6 5.6 12 3z",
  coin: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 7v10 M9.5 9.5h4a1.5 1.5 0 0 1 0 3h-3a1.5 1.5 0 0 0 0 3h4",
  bait: "M2 12c3-4 7-5 11-3l5-3v12l-5-3c-4 2-8 1-11-3z M7.5 11h.01",
  lock: "M6 11V8a6 6 0 0 1 12 0v3 M5 11h14v10H5z",
  check: "M5 12.5l4.5 4.5L19 7",
  right: "M5 12h14 M13 6l6 6-6 6",
  left: "M19 12H5 M11 6l-6 6 6 6",
  sound: "M4 9v6h4l5 4V5L8 9H4z M16.5 8.5a5 5 0 0 1 0 7 M19 6a8.5 8.5 0 0 1 0 12",
  info: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 11v5 M12 8h.01",
  bell: "M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15L6 16z M10 21h4",
  logout: "M9 4H5v16h4 M16 8l4 4-4 4 M20 12H9",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z M20 20l-4-4",
  plus: "M12 5v14 M5 12h14",
  mail: "M3 6h18v12H3z M3 7l9 7 9-7",
  sms: "M4 5h16v11H9l-5 4V5z",
  chat: "M12 21a9 9 0 1 0-8-5l-1 5 5-1a9 9 0 0 0 4 1z M9 9c0 3 3 6 6 6l1.5-1.5-2-1-1 .8c-1-.4-2-1.4-2.4-2.4l.8-1-1-2L9 9z",
  edit: "M4 20h4L19 9l-4-4L4 16v4z M13 7l4 4",
  camera: "M4 8h3l2-3h6l2 3h3v11H4V8z M12 16a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  eyeoff: "M3 3l18 18 M10.6 6.2A9.6 9.6 0 0 1 12 6c6 0 10 6 10 6a17 17 0 0 1-3.2 3.7 M6.5 7.3A17 17 0 0 0 2 12s4 7 10 7c1.5 0 2.9-.4 4.1-1 M9.9 9.9a3 3 0 0 0 4.2 4.2",
  close: "M6 6l12 12 M18 6L6 18",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 7v5l3 2",
  trophy: "M8 4h8v5a4 4 0 0 1-8 0V4z M8 6H4v2a3 3 0 0 0 4 3 M16 6h4v2a3 3 0 0 1-4 3 M12 13v4 M8 20h8",
  cards: "M4 6h10v14H4z M10 4h10v14",
  target: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M12 12h.01",
};

export type IconName = keyof typeof PATHS;

export default function Icon({ name, size = 22 }: { name: IconName; size?: number }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
