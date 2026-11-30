import { useState } from "react";
import Icon from "./Icon";
import { validatePassword } from "../api";

type Props = {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  onBlur?: () => void;
  error?: string;
  autoComplete: string;
  showRules?: boolean;
};

export default function PasswordField({ id, label, value, onChange, onBlur, error, autoComplete, showRules }: Props) {
  const [show, setShow] = useState(false);
  const check = validatePassword(value);
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="pw">
        <input
          id={id}
          type={show ? "text" : "password"}
          autoComplete={autoComplete}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onBlur={onBlur}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-err` : undefined}
        />
        <button
          type="button"
          className="pw-toggle"
          aria-label={show ? "Hide password" : "Show password"}
          aria-pressed={show}
          onClick={() => setShow((s) => !s)}
        >
          <Icon name={show ? "eyeoff" : "eye"} size={20} />
        </button>
      </div>
      {showRules && !value && <p className="hint">At least 8 characters with upper and lower case, a number and a symbol.</p>}
      {showRules && !!value && (
        <>
          <div className="meter" aria-hidden="true">
            <i data-score={check.score} style={{ width: `${check.score * 20}%` }} />
          </div>
          {!check.ok && (
            <ul className="rules" aria-label="Password rules">
              {check.results.map((r) => (
                <li key={r.id} className={r.ok ? "ok" : ""}>
                  <Icon name={r.ok ? "check" : "close"} size={14} />
                  {r.label}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      {error && (
        <p className="error" id={`${id}-err`} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
