import Icon from "./Icon";
import { activeToday, addDays, currentStreak, dayKey, useAppState } from "../api";

/*
  STREAK
  A day counts when you finish at least one lesson or game round.
  Do it every day and the number goes up. Miss a whole day and it starts again.
*/
export default function StreakCard() {
  const s = useAppState();
  const streak = currentStreak(s);
  const today = activeToday(s);
  const now = new Date();
  const monday = addDays(now, -((now.getDay() + 6) % 7));
  const week = Array.from({ length: 7 }, (_, i) => {
    const d = addDays(monday, i);
    const key = dayKey(d);
    return { key, label: "MTWTFSS"[i], active: s.activeDays.includes(key), today: key === dayKey() };
  });

  return (
    <div className="card stack" style={{ gap: 12 }}>
      <div className="row">
        <span className="option-icon">
          <Icon name="flame" size={26} />
        </span>
        <div className="grow">
          <span className="label">Day streak</span>
          <p className="h3">
            {streak} {streak === 1 ? "day" : "days"}
          </p>
        </div>
        <div style={{ textAlign: "right" }}>
          <span className="label">Best</span>
          <p style={{ fontWeight: 700 }}>{s.longestStreak}</p>
        </div>
      </div>

      <div className="week" role="img" aria-label="This week">
        {week.map((d) => (
          <span key={d.key} className={"day" + (d.active ? " on" : "") + (d.today ? " today" : "")}>
            <i>{d.active && <Icon name="check" size={14} />}</i>
            {d.label}
          </span>
        ))}
      </div>

      <p style={{ fontWeight: 600 }}>
        {today
          ? "You have practised today. Your streak is safe."
          : streak > 0
          ? `Finish a lesson today to keep your ${streak} day streak.`
          : "Finish a lesson today to start your streak."}
      </p>

      <details className="how">
        <summary>How streaks work</summary>
        <ul>
          <li>A day counts when you finish at least one lesson or one game round.</li>
          <li>Do that every day and your streak goes up by one each day.</li>
          <li>If you miss a whole day, the streak goes back to 0 and you start again.</li>
        </ul>
      </details>
    </div>
  );
}
