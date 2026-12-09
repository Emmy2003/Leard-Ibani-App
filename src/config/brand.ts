/*
  BRAND DETAILS. Change them here and every screen updates.
  The social links below are PLACEHOLDERS (they open each site's home page).
  Replace them with Apex's real pages, for example https://www.instagram.com/yourhandle
*/
export const BRAND = {
  app: "Learn Ibani",
  company: "Apex",
  year: new Date().getFullYear(),
  social: [
    { id: "facebook", label: "Facebook", url: "https://www.facebook.com/" },
    { id: "x", label: "X", url: "https://x.com/" },
    { id: "instagram", label: "Instagram", url: "https://www.instagram.com/" },
    { id: "youtube", label: "YouTube", url: "https://youtu.be/--1kgiJkNNc" },
  ],
} as const;
