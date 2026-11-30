import { useEffect, useRef, useState } from "react";
import Icon from "./Icon";
import { clearNotices, markAllNoticesRead, markNoticeRead, useAppState } from "../api";
import { timeAgo } from "../lib/time";

/** Bell with an unread count and a panel of notifications. */
export default function NotificationBell() {
  const { notices } = useAppState();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const unread = notices.filter((n) => !n.read).length;

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="notif" ref={ref}>
      <button
        className="icon-btn"
        aria-label={`Notifications, ${unread} unread`}
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        <Icon name="bell" size={20} />
        {unread > 0 && <span className="badge">{unread > 9 ? "9+" : unread}</span>}
      </button>

      {open && (
        <div className="notif-panel" role="dialog" aria-label="Notifications">
          <div className="notif-head">
            <h2 className="h3 grow">Notifications</h2>
            <button className="link-btn" onClick={markAllNoticesRead} disabled={unread === 0}>
              Mark all read
            </button>
            <button className="link-btn" onClick={clearNotices} disabled={notices.length === 0}>
              Clear
            </button>
          </div>
          {notices.length === 0 ? (
            <p className="muted" style={{ padding: 16 }}>
              You are all caught up.
            </p>
          ) : (
            <ul className="notif-list">
              {notices.map((n) => (
                <li key={n.id}>
                  <button className={"notif-item" + (n.read ? "" : " unread")} onClick={() => markNoticeRead(n.id)}>
                    <span className="notif-dot" aria-hidden="true" />
                    <span className="grow">
                      <b>{n.title}</b>
                      <span className="muted">{n.body}</span>
                      <span className="notif-time">{timeAgo(n.at)}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
