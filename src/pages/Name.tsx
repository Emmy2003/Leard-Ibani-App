import { FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import TextField from "../components/TextField";
import { routeFor, setState as setAppState, updateUser, useAppState, validatePreferredName } from "../api";

/** Ask what the learner likes to be called. Used in "Welcome, Name" and "Good morning, Name". */
export default function Name() {
  const nav = useNavigate();
  const { user } = useAppState();
  const [value, setValue] = useState(user?.preferredName || "");
  const [error, setError] = useState("");
  const [age, setAge] = useState(false);
  const needAge = !!user && !user.guest && !user.ageConfirmed; // for example people who joined with Google, Facebook or LinkedIn
  if (!user) return <Navigate to="/" replace />;

  function submit(e: FormEvent) {
    e.preventDefault();
    const err = validatePreferredName(value);
    if (err) return setError(err);
    if (needAge && !age) return setError("Please confirm your age or your parent or guardian's permission.");
    if (!user!.preferredName) setAppState({ welcomeNext: "new" }); // first time here: "Welcome to Learn Ibani, Name"
    updateUser({ preferredName: value.trim(), ...(needAge ? { ageConfirmed: true } : {}) });
    nav(routeFor({ ...user!, preferredName: value.trim() }), { replace: true });
  }

  return (
    <AuthShell>
      <h1 className="h2" style={{ textAlign: "center" }}>What should we call you?</h1>
      <p className="muted" style={{ textAlign: "center" }}>
        This is the name we will use to greet you. You can change it later in your profile.
      </p>
      <form className="stack" onSubmit={submit} noValidate>
        <TextField id="pname" label="Preferred name" autoComplete="nickname" autoFocus value={value}
          onChange={(e) => { setValue(e.target.value); setError(""); }} error={error} />
        {needAge && (
          <label className="check">
            <input type="checkbox" checked={age} onChange={(e) => { setAge(e.target.checked); setError(""); }} />
            <span>I am 18 or older, or my parent or guardian agrees that I can use Learn Ibani.</span>
          </label>
        )}
        <button className="btn btn-primary btn-block">Continue</button>
      </form>
    </AuthShell>
  );
}
