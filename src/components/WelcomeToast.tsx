import { useEffect } from "react";
import { displayName, setState, useAppState } from "../api";

/*
  One friendly line right after signing in.
  First time:  "Welcome to Learn Ibani, Name"      Returning:  "Welcome, Name"
*/
export default function WelcomeToast() {
  const { welcomeNext, user } = useAppState();
  useEffect(() => {
    if (!welcomeNext) return;
    const t = setTimeout(() => setState({ welcomeNext: null }), 4500);
    return () => clearTimeout(t);
  }, [welcomeNext]);
  if (!welcomeNext || !user) return null;
  const name = displayName(user);
  return (
    <div className="welcome-toast" role="status" onClick={() => setState({ welcomeNext: null })}>
      {welcomeNext === "new" ? `Welcome to Learn Ibani, ${name}` : `Welcome, ${name}`}
    </div>
  );
}
