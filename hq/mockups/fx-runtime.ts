// HQ "moments" runtime: phone vibration + the slow-phone fallback (agreed 16 Dec, for the after-launch build).
// Ready to drop into hq/web/src; not wired into the live app yet.

const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches

// ---- Vibration -------------------------------------------------------------------------------
// Android Chrome only: iPhone Safari has no vibration API, so these do nothing there.
// Chrome also ignores vibrate() until the person has tapped the page once, so the level-up
// buzz on opening HQ only fires if they have touched the screen; the pull-to-refresh ones always can.
function vib(pattern: number | number[]) {
  if (!("vibrate" in navigator) || calm() || document.visibilityState !== "visible") return
  try { navigator.vibrate(pattern) } catch { /* not allowed yet */ }
}
export const buzz = {
  rev: () => vib(12),                  // pull passes the threshold: the wheel revs
  launch: () => vib([8, 30, 18]),      // squat, then launch
  reveal: () => vib([20, 40, 35]),     // level-up: the new number shows through the smoke
}

// ---- Slow-phone fallback ---------------------------------------------------------------------
// "full": wispy smoke (SVG turbulence), all puffs.  "lite": plain soft smoke, half the puffs.
// "still": reduced motion, no wheel or smoke, the new number just appears.
export type Tier = "full" | "lite" | "still"
const KEY = "hq-fx"

export function fxTier(): Tier {
  if (calm()) return "still"
  const saved = localStorage.getItem(KEY)
  if (saved === "lite") return "lite"
  const mem = (navigator as Navigator & { deviceMemory?: number }).deviceMemory
  return mem !== undefined && mem <= 2 ? "lite" : "full"   // deviceMemory: Chrome only; others start "full"
}

// Watch the first part of a moment. If frames come slower than ~40 fps on average,
// switch this run to "lite" straight away and remember it for next time.
export function watchFrames(root: HTMLElement, ms = 600) {
  if (fxTier() !== "full") { root.classList.add("fx-lite"); return }
  let frames = 0
  const start = performance.now()
  const tick = (t: number) => {
    frames++
    if (t - start < ms) return void requestAnimationFrame(tick)
    if ((t - start) / frames > 25) { root.classList.add("fx-lite"); localStorage.setItem(KEY, "lite") }
  }
  requestAnimationFrame(tick)
}

/* CSS that goes with it (motion.css):
.fx-lite .fx { filter: none; }                             // no turbulence
.fx-lite .jet i:nth-child(2n), .fx-lite .bil i:nth-child(2n) { display: none; }
*/
