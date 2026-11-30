/*
  AUDIO
  Real native-speaker recordings go in /public/audio/<word-id>.mp3 and each
  word in content.json already points at that path.
  Until recordings exist, we try the file first and fall back to the browser's
  speech synthesis as a stand-in, so buttons always do something.
*/
export function speak(text: string, audioPath?: string) {
  if (audioPath) {
    const audio = new Audio(audioPath);
    audio.play().catch(() => speakFallback(text));
    audio.onerror = () => speakFallback(text);
    return;
  }
  speakFallback(text);
}

let fallbackTimer: number | undefined;
function speakFallback(text: string) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  window.clearTimeout(fallbackTimer);
  fallbackTimer = window.setTimeout(() => {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 0.85;
    window.speechSynthesis.speak(u);
  }, 0);
}
