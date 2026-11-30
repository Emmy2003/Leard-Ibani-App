import { ChangeEvent, FormEvent, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Avatar, { AVATAR_COLORS } from "../components/Avatar";
import TextField from "../components/TextField";
import Icon from "../components/Icon";
import {
  GUEST_EXCLUDES, GUEST_INCLUDES, computeProgress, currentStreak, getGoals, getLevelChoices, getTimeOptions, updateUser, useAppState,
  validateName, validatePhone, validatePreferredName,
} from "../api";

/* PROFILE: everything except the verified email can be edited. */
function resizeToDataUrl(file: File, size = 256): Promise<string> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = c.height = size;
      const ctx = c.getContext("2d")!;
      const m = Math.min(img.width, img.height);
      ctx.drawImage(img, (img.width - m) / 2, (img.height - m) / 2, m, m, 0, 0, size, size);
      URL.revokeObjectURL(url);
      resolve(c.toDataURL("image/jpeg", 0.85));
    };
    img.onerror = () => reject(new Error("That file is not a picture."));
    img.src = url;
  });
}

export default function Profile() {
  const s = useAppState();
  const u = s.user!;
  const fileRef = useRef<HTMLInputElement>(null);
  const [name, setName] = useState(u.name);
  const [pname, setPname] = useState(u.preferredName || "");
  const [phone, setPhone] = useState(u.phone || "");
  const [country, setCountry] = useState(u.country || "");
  const [bio, setBio] = useState(u.bio || "");
  const [goal, setGoal] = useState(u.goal || "");
  const [level, setLevel] = useState(u.level || "");
  const [minutes, setMinutes] = useState<number | null>(u.dailyMinutes ?? null);
  const prog = computeProgress(s);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState(false);
  const [picError, setPicError] = useState("");

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    setPicError("");
    if (!f.type.startsWith("image/")) return setPicError("Choose a picture file.");
    try { updateUser({ avatar: await resizeToDataUrl(f) }); } catch (er) { setPicError((er as Error).message); }
  }

  function save(e: FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    const a = validateName(name); if (a) errs.name = a;
    const b = validatePreferredName(pname); if (b) errs.pname = b;
    if (country.trim() && !/^[\p{L}\s'.,-]{2,60}$/u.test(country.trim())) errs.country = "Use letters only.";
    if (phone.trim()) { const p = validatePhone(phone); if (p) errs.phone = p; }
    setErrors(errs);
    if (Object.keys(errs).length) return setSaved(false);
    updateUser({ name: name.trim(), preferredName: pname.trim(), phone: phone.trim() || undefined, country: country.trim(), bio: bio.trim().slice(0, 160), goal, level, dailyMinutes: minutes ?? u.dailyMinutes });
    setSaved(true);
    window.setTimeout(() => setSaved(false), 2500);
  }

  const stats = [
    { label: "Day streak", value: currentStreak(s) },
    { label: "Best streak", value: s.longestStreak },
    { label: "Words learned", value: s.wordsLearned.length },
    { label: "Lessons done", value: s.completedLessons.length },
  ];

  if (u.guest)
    return (
      <>
        <h1 className="display">Profile</h1>
        <div className="card stack">
          <div className="profile-head"><Avatar user={u} size={72} /><div className="grow"><b className="h3">Guest</b><br /><span className="muted">Not signed in</span></div></div>
          <h2 className="h3">Create a free account to unlock everything</h2>
          <div className="guest-cols">
            <div><span className="label">Guests can use</span><ul className="ticks">{GUEST_INCLUDES.map((x) => <li key={x}><Icon name="check" size={16} />{x}</li>)}</ul></div>
            <div><span className="label">Free account adds</span><ul className="ticks lock">{GUEST_EXCLUDES.map((x) => <li key={x}><Icon name="lock" size={16} />{x}</li>)}</ul></div>
          </div>
          <p className="muted">Your streak and coins so far are kept when you sign up on this device.</p>
          <div className="row" style={{ flexWrap: "wrap" }}><Link to="/signup" className="btn btn-primary">Create free account</Link><Link to="/login" className="btn btn-secondary">Log in</Link></div>
        </div>
        <div className="stats">
          {stats.map((x) => (<div key={x.label} className="card stat"><b className="h2">{x.value}</b><span className="muted">{x.label}</span></div>))}
        </div>
      </>
    );

  return (
    <>
      <h1 className="display">Profile</h1>
      <div className="card profile-head">
        <Avatar user={u} size={88} />
        <div className="grow stack" style={{ gap: 6 }}>
          <b className="h3">{u.preferredName || u.name}</b>
          <span className="muted">{u.guest ? "Guest account" : u.email}</span>
          <div className="row" style={{ flexWrap: "wrap" }}>
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={onFile} />
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => fileRef.current?.click()}><Icon name="camera" size={18} /> Upload photo</button>
            {u.avatar && <button type="button" className="btn btn-ghost btn-sm" onClick={() => updateUser({ avatar: undefined })}>Remove photo</button>}
          </div>
          {picError && <p className="error" role="alert">{picError}</p>}
        </div>
      </div>

      {!u.avatar && (
        <div className="card stack" style={{ gap: 10 }}>
          <span className="label">Avatar colour</span>
          <div className="row" style={{ flexWrap: "wrap" }} role="group" aria-label="Avatar colour">
            {AVATAR_COLORS.map((c) => (
              <button key={c} type="button" className="swatch" aria-label={`Colour ${c}`} aria-pressed={(u.avatarColor || AVATAR_COLORS[0]) === c} style={{ background: c }} onClick={() => updateUser({ avatarColor: c })} />
            ))}
          </div>
        </div>
      )}

      <div className="card stack" style={{ gap: 10 }}>
        <div className="row">
          <span className="option-icon"><Icon name="trophy" size={24} /></span>
          <div className="grow"><span className="label">Level</span><p className="h3">Level {prog.level}</p></div>
          <span className="muted">{prog.xp} XP</span>
        </div>
        <div className="progress" role="progressbar" aria-valuenow={Math.round(prog.pct * 100)} aria-valuemin={0} aria-valuemax={100} aria-label="Progress to next level"><i style={{ width: `${prog.pct * 100}%` }} /></div>
        <span className="muted">{prog.next - prog.xp} XP to level {prog.level + 1}. Lessons give 20 XP, stories 15, each new word 5 and each streak day 10.</span>
      </div>

      <div className="card stack" style={{ gap: 12 }}>
        <h2 className="h3">Badges ({prog.badges.filter((b) => b.earned).length} of {prog.badges.length})</h2>
        <div className="badges">
          {prog.badges.map((b) => (
            <div key={b.id} className={"badge-card" + (b.earned ? " earned" : "")} aria-label={`${b.title}: ${b.earned ? "earned" : "locked"}`}>
              <span className="option-icon"><Icon name={b.earned ? b.icon : "lock"} size={22} /></span>
              <b>{b.title}</b>
              <span className="muted">{b.text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="stats">
        {stats.map((x) => (<div key={x.label} className="card stat"><b className="h2">{x.value}</b><span className="muted">{x.label}</span></div>))}
      </div>

      <form className="card stack" onSubmit={save} noValidate>
        <h2 className="h3">Edit your details</h2>
        <TextField id="p-name" label="Full name" value={name} onChange={(e) => setName(e.target.value)} error={errors.name} />
        <TextField id="p-pname" label="What should we call you?" value={pname} onChange={(e) => setPname(e.target.value)} error={errors.pname} hint="Used in your greetings." />
        {!u.guest && <TextField id="p-email" label="Email" value={u.email} readOnly hint="Your verified email cannot be changed here." />}
        <TextField id="p-phone" label="Phone number (optional)" type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} error={errors.phone} />
        <TextField id="p-country" label="Country (optional)" value={country} onChange={(e) => setCountry(e.target.value)} error={errors.country} />
        <div className="field">
          <label htmlFor="p-bio">About you (optional)</label>
          <textarea id="p-bio" rows={3} maxLength={160} value={bio} onChange={(e) => setBio(e.target.value)} />
          <p className="hint">{bio.length}/160</p>
        </div>
        <div className="field">
          <label htmlFor="p-goal">Why I am learning</label>
          <select id="p-goal" value={goal} onChange={(e) => setGoal(e.target.value)}>
            <option value="">Not set</option>
            {getGoals().map((g) => <option key={g.id} value={g.id}>{g.label}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="p-level">My Ibani level</label>
          <select id="p-level" value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="">Not set</option>
            {getLevelChoices().map((g) => <option key={g.id} value={g.id}>{g.label}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="p-time">Daily time</label>
          <select id="p-time" value={minutes ?? ""} onChange={(e) => setMinutes(e.target.value ? Number(e.target.value) : null)}>
            <option value="">Not set</option>
            {getTimeOptions().map((t) => <option key={t.minutes} value={t.minutes}>{t.label}</option>)}
          </select>
        </div>
        <div className="row">
          <button className="btn btn-primary">Save changes</button>
          {saved && <span role="status" className="ok-text">Saved</span>}
        </div>
      </form>
    </>
  );
}
