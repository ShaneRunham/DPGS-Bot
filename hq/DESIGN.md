# DPGS HQ design system

Locked 16 Dec 2026 from Shane's rounds of feedback. Reference mock-up: `hq/mockups/z-home.png` (made by `hq/mockups/gen4.py`).
Every new page and every refinement pass follows this file. To change it, change it here first, with Shane's OK.

## Direction in one line
The crew's own number plates are the design language, set in soft tonal colour and a little glass over one blurred crew photo.
Taste test: **B Rich + E Soft + F Glass**. Not Clean, Sharp or Street.

## Tokens

### Colour
| Token | Value | Use |
|---|---|---|
| `--page` | `#0b080a` | page colour under the backdrop |
| `--text` | `#ffffff` | main text |
| `--soft` | `#cdb5bd` | secondary text, labels, "see all" links |
| `--on` | `#ffd9e2` | text and icons on tonal surfaces, active tab |
| `--tonal` | `rgba(59,42,50,.6)` | tonal fills: active-tab pill, icon tiles, secondary buttons |
| `--glass` | `rgba(40,30,35,.45)` + `blur(26px) saturate(1.6)` | glass panels only (see "Boxes") |
| `--line` | `rgba(255,255,255,.09)` | hairlines between rows and under section headings |
| `--pink` | `#ff2d6f` | primary buttons and "you" markers only |
| `--bar` | `#ffb1c8` → `#ff2d6f` | progress bars |
| `--gold` | `#e9c46a` | mini-plate numbers and frames, #1 rank number |
| `--talk` | `#7ee2a8` | speaking ring, online dot |

### Type
- **Plate** = Oswald (`plate-draft/fonts/Oswald[wght].ttf`): section headings (20px, 600, uppercase, +.06em), rank numbers (24px), XP figures (21px, 500), mini-plate numbers (30px, 600), brand wordmark.
- **Inter**: everything else. Body 14.5–15px 500/600, secondary 12.5–13px, greeting 15px.
- Numbers use tabular figures.
- No other fonts. No monospace. No serif.
- **Exception to the frontend-design skill's "no all-caps labels" rule:** the uppercase plate-font headings stay. They copy the real plates, so they carry meaning here. Only headings and plate numbers are uppercase; never small labels, eyebrows or pills.

### Space and shape
- Page side padding 20px. Space between sections 30px. Rows 12px top and bottom.
- Radii: plates 9–12px; glass panels 22px; buttons and tab pill fully round.
- Shadows only under the plate hero and floating things (tab bar). Cards have no drop shadows.

### Backdrop
- One backdrop on every page: the crew street photo, `blur(20px) saturate(1.4) brightness(.62)`, darkening towards the bottom. Never a different backdrop per page (Shane).
- Optional idle motion (approved): slow backdrop drift and one shared soft light (20 s). Off under reduced motion. Only on-screen elements animate.

## Signature elements
1. **Plate hero**: the member's own plate, big, not in a box, with a soft shadow, a faint reflection and its colours glowing behind it.
2. **Mini plates**: key stats (Level, #week, #all time) as small number plates: dark fill, gold frame with an inner line, two bolt dots, the plate-font number in gold, a tiny plate-font label.
3. **Plate-font headings** with a hairline under them, and a quiet "see all" link on the right.
4. **Floating glass tab bar** with a tonal pill behind the active icon.

## Boxes (the main anti-template rule)
- Most content sits straight on the page, separated by space and hairlines.
- Glass panels are for **at most two things per screen**, and only things you tap as a unit (e.g. Play BLS, the tab bar).
- Never stack section after section in identical rounded cards.

## Hierarchy
- One lead per screen (Home: your plate). Everything else is quieter and smaller.
- Each section: heading, content, optional "see all". No sub-labels, no badges.
- Copy is one or two short lines.

## Pink
Pink only for: the primary button on a screen (one), your own row or marker, progress bars. Never as page haze, card washes, glows, tinted borders or headings.

## Banned (rejected by Shane on 16 Dec)
- Mono letter-spaced pill labels ("• ANNOUNCEMENTS").
- A serif italic accent word in titles.
- Pink haze, pink gradient slabs, glow shadows.
- Every section in the same rounded card.
- Huge sharp numbers (Sharp), skewed italic game type and ticker (Street), bare minimal (Clean).
- Rainbow story rings, mixing several visual languages on one screen.
- Purple/blue gradients, floating badges, decorative icons with no job.

## Process for each page
1. Mock it up as a static page with real data, following this file.
2. Check it against this file (tokens, boxes rule, pink rule, banned list).
3. Screenshot on the phone sizes and send Shane a preview.
4. Build it in `hq/web` only after his go.

## Moments (agreed 16 Dec)
One wheel, one smoke, used the same way everywhere. Mock-ups: `mockups/gen12.py` (level-up), `gen13.py` (pull to refresh), `gen15.py` (rank up); runtime: `mockups/fx-runtime.ts`.
- **The wheel** is the Blender render (`mockups/wheel3d/wheel.py`): dirt-bike wheel, gold rim, wave disc, hex axle nut. Never a drawn SVG wheel (looked cheap), never a hubcap. Sprites: `wheel-sharp.webp` (36 frames, 10 deg apart; frames going up = clockwise = rolling right) and `wheel-blur.webp` (6 motion-blur frames). When it rolls, the frame shown follows the distance travelled.
- **Smoke** is wispy (SVG turbulence on a sized box), kept low, never over the header. Burnout smoke hides a change (a number, a swap) and clears to reveal it.
- **Pull to refresh:** drop in, rev kick, burnout while loading, launch right with a short tyre mark.
- **Level-up:** roll in on the stat plates, smoke hides 30 -> 31, the number settles with a glint, the big plate sweep on the same beat, then the note. Once per level. No tyre mark on the plates.
- **Rank up:** roll in under the podium, smoke over the podium while the places swap, the chase line updates.
- **Hold your plate:** the sheet (Edit plate, Share as image, See the plate wall), Vaul-style.
- **Vibration** (Android only): rev, launch, reveal (`buzz` in fx-runtime). Never under reduced motion.
- **Slow phones:** `fxTier()`/`watchFrames()` switch to plain smoke and half the puffs if frames drop under ~40 fps, and remember it. Reduced motion: no wheel or smoke, the change just appears.
- Dropped: the clock-tinted plate light (16 Dec).
- Only real data: no "is talking" (HQ can't know who speaks). Voice shows who is in; "in voice for 2h" needs the bot to record join times first.
