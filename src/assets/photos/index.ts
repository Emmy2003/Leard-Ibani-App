/* PICTURES: every photo is bundled here so it always ships with the app. Edit captions in this list. */
import p_king from "./king.jpg";
import p_king_30th from "./king-30th-anniversary.jpg";
import p_bonny_regatta_2025 from "./bonny-regatta-2025.jpg";
import p_amanyanabo_football_2026 from "./amanyanabo-football-2026.jpg";
import p_lga_chairman_2026 from "./lga-chairman-2026.jpg";
import p_bonny_consulate_2026 from "./bonny-consulate-2026.jpg";
import p_bonny_local_government_chairman from "./bonny-local-government-chairman.jpg";
import p_chairman_wilcox from "./chairman-wilcox.jpg";
import p_chairman_irimagha from "./chairman-irimagha.jpg";
import p_bonny_consulate from "./bonny-consulate.jpg";
import p_bonny_regatta from "./bonny-regatta.jpg";
import p_bonny_gig from "./bonny-gig.jpg";
import p_coast_aerial from "./coast-aerial.jpg";
import p_historic_canoes from "./historic-canoes.jpg";
import p_st_stephen from "./st-stephen.jpg";
import p_r from "./r.jpg";
import p_ra from "./ra.jpg";
import p_img_20261127_wa0024 from "./img-20261127-wa0024.jpg";
import p_img_20261127_wa0025 from "./img-20261127-wa0025.jpg";
import p_img_20261127_wa0027 from "./img-20261127-wa0027.jpg";
import p_img_20261127_wa0030 from "./img-20261127-wa0030.jpg";
import p_img_20261127_wa0033 from "./img-20261127-wa0033.jpg";
import p_img_20261127_wa0034 from "./img-20261127-wa0034.jpg";
import p_painted_masks from "../backgrounds/painted-masks.jpg";
import p_historic_group from "../backgrounds/historic-group.jpg";
import p_historic_gathering from "../backgrounds/historic-gathering.jpg";
import p_canoe_race from "../backgrounds/canoe-race.jpg";

export type Photo = { src: string; title: string; caption: string };
export const PHOTOS: Photo[] = [
  { src: p_king, title: 'The King of Bonny', caption: 'Royal portrait. Add the name, title and photo credit.' },
  { src: p_king_30th, title: 'His Majesty King Edward Asimini William Dappa Pepple III, Perekule XI', caption: '30 years on the throne of Grand Bonny Kingdom, 1996-2026.' },
  { src: p_bonny_regatta_2025, title: 'Bonny Kingdom Boat Regatta', caption: 'War canoe crew racing on the water, December 2025.' },
  { src: p_amanyanabo_football_2026, title: 'Amanyanabo Football Tournament', caption: 'Bonny Island, 2026.' },
  { src: p_lga_chairman_2026, title: 'Chairman, Bonny Local Government Area', caption: 'Name to be confirmed with the Learn Ibani team before this is shown with a name attached.' },
  { src: p_bonny_consulate_2026, title: 'Bonny Consulate', caption: 'The Bonny Consulate building, Grand Bonny Kingdom.' },
  { src: p_bonny_local_government_chairman, title: 'Amasenibo Hon. Abinye Blessing Pepple, DSSRS', caption: 'Chairman, Bonny Local Government Area (as captioned on the photo).' },
  { src: p_chairman_wilcox, title: 'Dame Hon. Anengi Barasua Claude Wilcox, DSSRS, JP', caption: 'Chairman, Caretaker Committee, Bonny LGA (as captioned on the photo).' },
  { src: p_chairman_irimagha, title: 'Hon. Engr. David Rogers Irimagha', caption: 'Executive Chairman, Bonny LGA (as captioned on the photo).' },
  { src: p_bonny_consulate, title: 'Bonny consulate', caption: 'Photo supplied by the Learn Ibani team.' },
  { src: p_bonny_regatta, title: 'Bonny regatta', caption: 'Boat regatta on the water.' },
  { src: p_bonny_gig, title: 'Bonny boat', caption: 'Photo supplied by the Learn Ibani team.' },
  { src: p_coast_aerial, title: 'Bonny coast from above', caption: '' },
  { src: p_historic_canoes, title: 'Historic canoes', caption: '' },
  { src: p_st_stephen, title: "St Stephen's Church, Bonny", caption: '' },
  { src: p_r, title: 'Bonny scene', caption: '' },
  { src: p_ra, title: 'Bonny scene', caption: '' },
  { src: p_img_20261127_wa0024, title: 'Bonny photo', caption: 'Add a caption and credit.' },
  { src: p_img_20261127_wa0025, title: 'Bonny photo', caption: 'Add a caption and credit.' },
  { src: p_img_20261127_wa0027, title: 'Bonny photo', caption: 'Add a caption and credit.' },
  { src: p_img_20261127_wa0030, title: 'Bonny photo', caption: 'Add a caption and credit.' },
  { src: p_img_20261127_wa0033, title: 'Bonny photo', caption: 'Add a caption and credit.' },
  { src: p_img_20261127_wa0034, title: 'Bonny photo', caption: 'Add a caption and credit.' },
];

export const STORY_PHOTOS: Record<string, Photo> = {
  coast: { src: p_coast_aerial, title: "Bonny coast", caption: "A view of Bonny's waterways and coastline." },
  canoes: { src: p_historic_canoes, title: "Historic canoes", caption: "Historic photograph from the Bonny collection." },
  church: { src: p_st_stephen, title: "St Stephen's Church, Bonny", caption: "St Stephen's Church in Bonny." },
  royal: { src: p_king, title: "The King of Bonny", caption: "Royal portrait from the Bonny collection." },
  anniversary: { src: p_king_30th, title: "His Majesty King Edward Asimini William Dappa Pepple III, Perekule XI", caption: "30 years on the throne of Grand Bonny Kingdom, 1996-2026." },
  regatta2025: { src: p_bonny_regatta_2025, title: "Bonny Kingdom Boat Regatta", caption: "War canoe crew racing on the water, December 2025." },
  football2026: { src: p_amanyanabo_football_2026, title: "Amanyanabo Football Tournament", caption: "Bonny Island, 2026." },
  founding: { src: p_coast_aerial, title: "Bonny coast", caption: "The waterways where Bonny's first settlers made their home." },
  symbol: { src: p_bonny_consulate_2026, title: "Bonny Consulate", caption: "The heron on Bonny's crest, seen here above the Consulate building." },
  slaveTrade: { src: p_historic_canoes, title: "Historic canoes", caption: "A reminder of the ships and canoes that once passed through Bonny's waters." },
};

export const STORY_SCENE_PHOTOS: Record<string, Photo> = {
  kingdom: STORY_PHOTOS.royal,
  drums: STORY_PHOTOS.anniversary,
  canoe: STORY_PHOTOS.regatta2025,
  river: STORY_PHOTOS.football2026,
  church: STORY_PHOTOS.church,
  founding: STORY_PHOTOS.founding,
  symbol: STORY_PHOTOS.symbol,
  slaveTrade: STORY_PHOTOS.slaveTrade,
  welcome: { src: p_bonny_regatta, title: "Bonny Kingdom Boat Regatta", caption: "A celebration of boats and Bonny culture." },
};

export const ONBOARDING_PHOTOS: Record<string, Photo> = {
  community: { src: p_historic_gathering, title: "Bonny community gathering", caption: "A historic gathering in the Bonny community." },
  regatta: { src: p_canoe_race, title: "Bonny Kingdom Boat Regatta", caption: "A decorated boat competition on the water." },
  royal: STORY_PHOTOS.royal,
  traditions: { src: p_painted_masks, title: "Bonny cultural artifacts", caption: "Painted cultural carvings from the Bonny collection." },
  learning: { src: p_historic_group, title: "Bonny community gathering", caption: "A historic photograph of people from the Bonny community." },
};
