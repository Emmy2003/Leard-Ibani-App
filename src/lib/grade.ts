/*
  Checking typed answers.
  correct  exact match
  almost   same letters but different accents or capitals (counts as right, shows the correct spelling)
  close    one letter off (counts as wrong, but the learner is told they are close)
  wrong    anything else
*/
export type Grade = "correct" | "almost" | "close" | "wrong";

const strip = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "");
const clean = (s: string) =>
  s
    .trim()
    .replace(/[.,!?;:"“”]/g, "")
    .replace(/\s+/g, " ");

function distance(a: string, b: string): number {
  const m = a.length,
    n = b.length;
  const d: number[][] = Array.from({ length: m + 1 }, (_, i) => [i, ...Array(n).fill(0)]);
  for (let j = 0; j <= n; j++) d[0][j] = j;
  for (let i = 1; i <= m; i++)
    for (let j = 1; j <= n; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[m][n];
}

/** `answers` can hold several accepted answers, written as "thank you / thanks" in content.json. */
export function gradeAnswer(input: string, accepted: string): Grade {
  const typed = clean(input);
  if (!typed) return "wrong";
  const answers = accepted.split("/").map(clean).filter(Boolean);
  if (answers.some((a) => a.toLowerCase() === typed.toLowerCase() && a === typed)) return "correct";
  if (answers.some((a) => a.toLowerCase() === typed.toLowerCase())) return "almost";
  if (answers.some((a) => strip(a).toLowerCase() === strip(typed).toLowerCase())) return "almost";
  if (answers.some((a) => a.length > 4 && distance(strip(a).toLowerCase(), strip(typed).toLowerCase()) <= 1)) return "close";
  return "wrong";
}

export const isRight = (g: Grade) => g === "correct" || g === "almost";

/** First meaning when several are accepted. */
export const firstAnswer = (accepted: string) => accepted.split("/")[0].trim();
