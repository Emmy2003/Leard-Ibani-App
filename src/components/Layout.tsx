import { useEffect } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import Icon, { IconName } from "./Icon";
import Logo from "./Logo";
import Avatar from "./Avatar";
import GuestBanner from "./GuestBanner";
import Tour from "./Tour";
import WelcomeToast from "./WelcomeToast";
import NotificationBell from "./NotificationBell";
import IbaniKeypad from "./IbaniKeypad";
import { checkBadges, currentStreak, displayName, logOut, refreshReminders, useAppState } from "../api";

/*
  APP SHELL
  Phones and tablets: top bar (bell, settings, log out) and a bottom tab bar.
  1024px and wider: left sidebar with Log out always visible, centred content.
*/
const TABS: { to: string; label: string; icon: IconName }[] = [
  { to: "/home", label: "Learn", icon: "learn" },
  { to: "/stories", label: "Stories", icon: "stories" },
  { to: "/library", label: "Library", icon: "search" },
  { to: "/videos", label: "Videos", icon: "videos" },
  { to: "/games", label: "Games", icon: "games" },
  { to: "/profile", label: "Profile", icon: "profile" },
];

export default function Layout() {
  const state = useAppState();
  const nav = useNavigate();
  const { pathname } = useLocation();
  const streak = currentStreak(state);

  useEffect(() => {
    refreshReminders();
  }, []);

  useEffect(() => {
    checkBadges();
  }, [state.wordsLearned.length, state.completedLessons.length, state.storiesDone.length, state.longestStreak, state.gameBest]);

  function out() {
    logOut();
    nav("/login", { replace: true });
  }

  return (
    <div className="shell">
      <aside className="sidebar" aria-label="Main">
        <Logo size={40} to="/home" />
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} data-tour={"nav-" + t.to.slice(1).replace("home", "learn")} className={({ isActive }) => "side-link" + (isActive ? " active" : "")}>
            <Icon name={t.icon} />
            {t.label}
          </NavLink>
        ))}
        <div style={{ flex: 1 }} />
        <Link to="/profile" className="side-user">
          <Avatar user={state.user} size={40} />
          <span className="grow">
            <b>{displayName(state.user)}</b>
            <span className="muted">{state.user?.guest ? "Guest" : "View profile"}</span>
          </span>
        </Link>
        <NavLink to="/settings" className={({ isActive }) => "side-link" + (isActive ? " active" : "")}>
          <Icon name="settings" />
          Settings
        </NavLink>
        <button className="side-link side-logout" data-tour="logout" onClick={out}>
          <Icon name="logout" />
          Log out
        </button>
      </aside>

      <main className="main">
        <div className="page">
          <div className="topbar">
            <div className="only-mobile">
              <Logo size={38} wordmark={false} to="/home" />
            </div>
            <div className="topbar-actions">
              <span data-tour="bell" style={{ display: "inline-flex" }}><NotificationBell /></span>
              <Link to="/settings" className="icon-btn only-mobile" aria-label="Settings">
                <Icon name="settings" size={20} />
              </Link>
              <button className="btn btn-secondary btn-sm only-mobile" data-tour="logout" onClick={out}>
                <Icon name="logout" size={18} /> Log out
              </button>
            </div>
          </div>
          <div className="chips" aria-label="Your progress" data-tour="chips">
            {/* The Home screen already has a full streak card, so the streak is not repeated there. */}
            {pathname !== "/home" && (
              <span className="chip" title="Day streak">
                <Icon name="flame" size={18} /> {streak}
                <small>streak</small>
              </span>
            )}
            <span className="chip" title="Coins">
              <Icon name="coin" size={18} /> {state.coins}
              <small>coins</small>
            </span>
            <span className="chip" title="Bait for the fishing game">
              <Icon name="bait" size={18} /> {state.bait}
              <small>bait</small>
            </span>
          </div>
          {state.user?.guest && <GuestBanner />}
          <div className="page-anim" key={pathname}>
            <Outlet />
          </div>
        </div>
      </main>

      <nav className="tabbar" aria-label="Main">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} data-tour={"nav-" + t.to.slice(1).replace("home", "learn")} className={({ isActive }) => "tab" + (isActive ? " active" : "")}>
            <Icon name={t.icon} />
            {t.label}
          </NavLink>
        ))}
      </nav>
      <WelcomeToast />
      <IbaniKeypad />
      {!state.toured && !!state.user?.preferredName && !!state.user?.dailyMinutes && pathname === "/home" && <Tour />}
    </div>
  );
}
