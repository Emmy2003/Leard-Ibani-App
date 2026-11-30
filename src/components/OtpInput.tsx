import { ClipboardEvent, KeyboardEvent, useRef } from "react";

type Props = { value: string; onChange: (v: string) => void; length?: number; disabled?: boolean; invalid?: boolean };

/** Six boxes, one digit each. Supports typing, backspace, arrow keys, paste and autofill. */
export default function OtpInput({ value, onChange, length = 6, disabled, invalid }: Props) {
  const refs = useRef<(HTMLInputElement | null)[]>([]);
  const digits = Array.from({ length }, (_, i) => value[i] || "");
  const focus = (i: number) => refs.current[Math.max(0, Math.min(length - 1, i))]?.focus();

  function change(i: number, raw: string) {
    const v = raw.replace(/\D/g, "");
    const arr = digits.slice();
    if (!v) {
      arr[i] = "";
      onChange(arr.join(""));
      return;
    }
    const chars = v.slice(0, length - i).split("");
    chars.forEach((ch, k) => (arr[i + k] = ch));
    onChange(arr.join(""));
    focus(i + chars.length);
  }
  function key(i: number, e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Backspace" && !digits[i] && i > 0) {
      e.preventDefault();
      const arr = digits.slice();
      arr[i - 1] = "";
      onChange(arr.join(""));
      focus(i - 1);
    } else if (e.key === "ArrowLeft") focus(i - 1);
    else if (e.key === "ArrowRight") focus(i + 1);
  }
  function paste(e: ClipboardEvent<HTMLInputElement>) {
    e.preventDefault();
    const t = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, length);
    onChange(t);
    focus(t.length);
  }

  return (
    <div className="otp" role="group" aria-label="6 digit code">
      {digits.map((d, i) => (
        <input
          key={i}
          ref={(el) => {
            refs.current[i] = el;
          }}
          className={"otp-box" + (invalid ? " bad" : "")}
          inputMode="numeric"
          autoComplete={i === 0 ? "one-time-code" : "off"}
          maxLength={length}
          aria-label={`Digit ${i + 1}`}
          value={d}
          disabled={disabled}
          onChange={(e) => change(i, e.target.value)}
          onKeyDown={(e) => key(i, e)}
          onPaste={paste}
          onFocus={(e) => e.target.select()}
        />
      ))}
    </div>
  );
}
