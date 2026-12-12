import { useEffect, useRef, useState } from "react";
import Icon from "./Icon";
import { getSpecialChars } from "../api";

/*
  IBANI KEYPAD
  A small floating keyboard of the special Ibani letters (ẹ ị ọ ụ ṅ and friends), so players can
  type them anywhere in the app without hunting for them on their phone's own keyboard. Shown
  everywhere inside the signed-in app shell (mounted once in Layout). Tapping a letter inserts it
  into whichever text box the player typed into last, even though the keypad itself steals focus
  when it opens.
*/

// Remembers the last real text input/textarea the player focused, anywhere in the app, so a tap
// on the keypad (which is not itself a text box) still knows where the letter should go.
let lastField: HTMLInputElement | HTMLTextAreaElement | null = null;
if (typeof window !== "undefined") {
  window.addEventListener(
    "focusin",
    (e) => {
      const t = e.target;
      if (t instanceof HTMLInputElement && (t.type === "text" || t.type === "search")) lastField = t;
      else if (t instanceof HTMLTextAreaElement) lastField = t;
    },
    true
  );
}

function insertAtCursor(el: HTMLInputElement | HTMLTextAreaElement, text: string) {
  const start = el.selectionStart ?? el.value.length;
  const end = el.selectionEnd ?? el.value.length;
  const next = el.value.slice(0, start) + text + el.value.slice(end);
  const proto = el instanceof HTMLTextAreaElement ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
  const setter = Object.getOwnPropertyDescriptor(proto, "value")?.set;
  setter ? setter.call(el, next) : (el.value = next);
  el.dispatchEvent(new Event("input", { bubbles: true }));
  const pos = start + text.length;
  requestAnimationFrame(() => {
    el.focus();
    el.setSelectionRange(pos, pos);
  });
}

export default function IbaniKeypad() {
  const [open, setOpen] = useState(false);
  const chars = getSpecialChars();
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function onDown(e: MouseEvent) {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (!chars.length) return null;

  function tap(c: string) {
    if (lastField && document.contains(lastField)) insertAtCursor(lastField, c);
  }

  return (
    <div className="ibani-keypad" ref={panelRef}>
      {open && (
        <div className="ibani-keypad-panel" role="group" aria-label="Ibani letters">
          <div className="ibani-keypad-grid">
            {chars.map((c) => (
              <button key={c} type="button" className="ibani-key" onMouseDown={(e) => e.preventDefault()} onClick={() => tap(c)}>
                {c}
              </button>
            ))}
          </div>
          <p className="ibani-keypad-hint">Tap a letter to add it to the word you're typing.</p>
        </div>
      )}
      <button
        type="button"
        className="ibani-keypad-fab"
        aria-expanded={open}
        aria-label={open ? "Close Ibani keypad" : "Open Ibani keypad"}
        onClick={() => setOpen((v) => !v)}
      >
        {open ? <Icon name="close" size={20} /> : <span className="ibani-keypad-fab-glyph">ẹ̣</span>}
      </button>
    </div>
  );
}
