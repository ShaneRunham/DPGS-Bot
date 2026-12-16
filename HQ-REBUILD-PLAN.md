# DPGS HQ rebuild plan (React), written 2026-12-15

Shane's decisions (15 Dec): launch delayed 1-2 weeks for a full overhaul; front end rebuilt in React; DPGS pink
`#ff2d6f` on near-black stays; design skill = impeccable (installed, no hooks); taste-skill skipped.
The launch timer `hq-golive.timer` is disabled until the new date is set.

## How it will work

- **Front end:** React + TypeScript + Vite + Tailwind v4 in `hq/web/`. Built on the PC with `npm run build` into
  `hq/web/dist/`; the bot serves those files. No Node running on the server, nothing new to keep alive.
- **Back end:** stays `hqweb.py` in the bot (aiohttp, 127.0.0.1:8090, same Tailscale address). Each page's data
  becomes a JSON endpoint (`/api/v2/home`, `/api/v2/ranks`, ...), built from the same code that makes today's HTML.
  Login, sessions, access rules (`allowed`, `app_staff`, `NO_STAFF`), push, plates and card images are kept as
  they are: same address, so logins carry over.
- **Side by side:** the new app lives at `/v2/` and only Shane can open it (like the old `/next` preview). The
  current app keeps working for the testers until the new one is switched in at launch.
- **From the link list:** parts from Aceternity, React Bits, 21st.dev, ObsidianUI, BoardUI and bencho are copied
  in one by one (they're copy-paste components, not big dependencies) and restyled to DPGS pink. GSAP for motion.
  transitions.dev for page transitions. Not used: Lenis (does little on phones), taste-skill.
- **Speed budget:** HQ is used on phones, often mid-range Android. Every page checked on Shane's phone for
  load time, smoothness (fps) and idle CPU, as before (`tools/hq-checks/`). Effects that hurt this get cut.

## Steps

| # | What | Done when |
|---|---|---|
| 0 | **Delay notice** to members (they were told Wed 7pm) | Shane approves the DM preview, posts or says go |
| 1 | **Design direction:** `impeccable init` + `document` (PRODUCT.md, DESIGN.md), then 2-3 looks for Home mocked into a real phone screenshot | Shane picks one |
| 2 | **Set-up:** Vite/React/Tailwind project, `/v2/` route (Shane only), app shell (top bar, bottom tabs, wide-screen sidebar), service worker + manifest | Shell opens on the phone as the installed app |
| 3 | **Data:** JSON endpoints for every page, with tests next to the existing ones | `unittest` passes |
| 4 | **Pages moved over**, one at a time: Home, Ranks, Clips, Crew, Me, profiles, plate maker, Staff, Mod log, login/offline | Each matches today's app (nothing lost), checked on phone + tablet + PC |
| 5 | **Polish pass** with impeccable (`critique`, `audit`, `polish`) and the speed checks | No P0/P1 findings left; phone smooth |
| 6 | **The 12 ideas** (agreed 11 Dec), in this order: app icon shortcuts, notify everyone (Shane only), rules + who to ask, #announcements, crew anniversaries, activity feed, staff member history, Flavibot Music + DJ Mode; then who's online dots, #main-chat peek, Join links on busy voice, Open in Discord | Each previewed in Shane's DMs and checked on device |
| 7 | **Tester round:** switch testers (Kingpin, Wheelie racer, Bryddz on iPhone) to the new app | Their feedback fixed |
| 8 | **Launch:** new date on `hq-golive.timer`, launch card re-previewed, old HTML pages removed afterwards | Live |

Steps 6's last four slip to after launch if time is short (same rule as before).

## Decided 15 Dec

- **New launch: Wed 30 Dec 19:00.** Delay notice: `hq_delay.py preview` DMed to Shane 15 Dec; `post` only on his go.
- **Activity feed recording started 15 Dec** (`feed.py` → `feed.json`, gitignored): level-ups (`levels.level_up`),
  crew joins + promotions (`crew.set_rank`), new plates / new plate text (`plates.set_text`, covers Discord + app).
  Tests write to a temp file (`tests/test_feed.py`). Nothing reads it yet: the new Home will.

## Rules carried over

Everything in `HQ-HANDOFF.md` still applies: previews in Shane's DMs before anything member-visible, test on the
real devices, never post about the app where Co-Owners can read it, restart the bot at most once a minute.
- **Look: keep today's design (Shane 15 Dec).** Three new looks were mocked (race livery, ride-out flyer, Discord-style)
  and a refined Discord-style one; Shane: "looks cheap compared to what it used to look like". So the rebuild copies
  today's look exactly: `hq/web/src/legacy.css` is `hqweb.CSS` (with the `.next` polish rules applied to all).
  New features are built in that style. Don't propose a new visual direction again unless he asks.
- **Step 2 started 15 Dec:** `hq/web` (Vite 8, React 19, TS, Tailwind v4 without preflight), `npm run build` →
  `hq/web/dist` (gitignored, so rebuild after a fresh clone). `hqv2.py` serves `/v2/*` + `/api/v2/{me,home}`, Shane
  only (`may_see`). Home is ported and matches today's (checked side by side, 15 Dec). Still to do in step 2: the
  install card, service worker + manifest for /v2, the wide-screen sidebar check; then step 3/4 for the other pages.
- **Later 15 Dec, the straight copy "doesn't look or feel any better".** Shane wants all four: smoother/alive, richer in
  the same style, more features, faster; reference = the Bike Life Society site. /v2/ Home now has a photo hero (newest
  #media picture, pink glow fallback; the old Discord banners in assets/ are no longer used), live "riding BLS" pill,
  name in pink Instrument Serif italic, glow Play button, JetBrains Mono pill section labels, your-level card, count-ups,
  rise/pop motion, sliding tabs, last data cached on the device for an instant first paint.
- **15 Dec evening: every page is now in /v2/** (React, hq/web/src/pages: Home, Ranks, Crew, Rider = Me + /u/<id>,
  Clips, Staff, ModLog), each restyled BLS-site style and checked on Shane's phone (his screenshots). Data: hqv2.py
  `/api/v2/{me,home,ranks,crew,rider,clips,staff,modlog}`; staff buttons POST to today's `/api/<action>` (same checks
  and #staff-log lines). Shane's calls: Crew = face grids (4 per row), Ranks top 10 + Show all, Clips 8 + Show more,
  no photo hero (colour only), activity feed on Home (3 weeks backfilled by tools/feed_backfill.py), voice face grid at 5+.
  hqweb's tlocal()/discord_plain() return <time> tags: use hqv2.plain_time() on them.
  **Still on today's app (plate maker moved 15 Dec, see below):** notification switches (need the installable /v2 step: service worker +
  manifest with /v2 scope), install card. Next: that step, then step 5 polish, step 6 ideas, testers, launch 30 Dec.
- **Plate maker in /v2 (15 Dec):** /v2/plate (Pages/Plate.tsx). Data from /api/v2/plate (hqv2.plate: closed/unearned/
  impounded/ok + options as data via hqv2.plate_groups, same groups as hqweb.plate_opts). Preview and save use today's
  /api/m/plate-preview and plate-save (the preview reply now also carries `groups`). Preview sticks to the top on phones;
  Save shows only once something changed. Redone same day after Shane's "could look better": plate + category tabs pinned,
  one category below as picture tiles. Thumbnails: tools/plate_swatches.py -> hq/swatch/ (gitignored, served at /v2/sw/);
  rerun it after adding a design, font or frame. Plate and card image URLs carry ?v=<hash of the plate record> so a save shows at once.
- **Step 5 polish (15 Dec):** tools/hq-checks/v2_audit.py (every /v2 page, phone size, CPU 4x slower: timing, fps, tap targets,
  names, impeccable detect over CDP; report in /tmp/hq-checks/v2/report.json). Before: 16 contrast fails, 78 tiny labels,
  unnamed links, h1->h3 jumps, <44px targets. Fixed: --t3 #71717a->#8b8b94, pink buttons/switches #e62a66->#c70c45
  (white text passes; --acc itself unchanged), labels min 11px, section titles h2, avatar/clip links named, targets 44px,
  shimmer off with reduced motion, Home "Get pinged" pointed at /v2/me. All pages 60 fps idle + scroll, LCP 0.2-0.9 s.
  Kept on purpose (Shane's BLS look): pink glows, pill above titles, Inter, springy switches, "Lvl" 9.5px badge caption.
  Still to do: the same checks on Shane's real phone (needs Wireless debugging on).
- **Step 6 so far (15 Dec):** (c) shortcuts My plate/Ranks/Clips with icons (public sc-*.png); (h) Notify everyone on Staff
  (Shane only, /api/v2/notify-test|notify-all, test first, 3 a day via hq_notify.json, Mod log line); (f) /v2/rules (the #rules
  card live, hqv2.RULES_MSG; staff grid by plates.role_key); (a) #announcements: Home + /v2/news (hqv2.discord_html escapes
  then adds tags, tested); (e) crew anniversaries: crew.tenure() -> feed "anniv" + 3-day profile banner; the push to the
  rider is OFF until Shane's go: HQ_ANNIV=on in .env.
  (g) staff profile History (hqv2.modlog rows keep `ids`; rider() matches the member id; links to /v2/staff/log?q=);
  (j) #main-chat peek on Home (hqv2.chat_peek, cached 20 s, skips bots/replies, GIF links show the embed picture);
  (k) Join pill on voice channels the viewer can join; (l) Open in Discord on full news cards + rideout line.
  (b) Music card on Home -> flavibot.xyz/music-player; Flavibot DJ Mode (15 Dec, Shane's go): @everyone = Connect Bot,
  Add Songs, View Queue (Skip turned off); 🎧 DJ role = all (free plan: 2 entries max). (i) online dots: presences intent on (15 Dec); person() adds `on` (online/idle/dnd);
  Crew faces get a dot + "N online now", profiles show the status. Step 6 done in code.
- **Android checks on Shane's Pixel (15 Dec):** installed /v2 app: LCP 0.17-0.32 s, 60 fps scrolling (Home, Crew, Ranks, Clips).
  Join VC opens Discord's Main VC sheet (no auto-join); main-chat link opens the channel; once, the first tap only opened
  Discord's last screen. Music link opens the Flavibot player. The installed app still had the OLD shortcuts (Leaderboard,
  The crew, My profile): Chrome updates WebAPKs itself within ~a day, or remove + re-add. Still open: iPhone (Bryddz), add-song as alt.
- **iPhone checks (15 Dec):** Linux WebKit pass (Playwright docker, iPhone 15 Pro, 11 pages): no overflow/errors. Real iPhone 15
  iOS 17 Safari via BrowserStack Automate (free plan, 100 min; key in ~/.config/browserstack.env, not in git; script
  tools/hq-checks/bs_iphone.py, needs selenium + Appium-Python-Client in a venv): Home/Crew/plate/Ranks/Me all right, callout none, no link menu on long-press
  (0.8 min used). iPhone SE 2022 iOS 15: rank tiles/chips/podium went solid (Lightning CSS's color-mix fallback is the
  full colour) -> @supports-not fallbacks in motion.css; long-press selected text -> a,button user-select:none. Fixed and
  rechecked. Add to Home Screen on iPhone 15 (bs a2hs script): icon + name right, opens /v2/ standalone, signed in.
  Real iPhone by jorgeskies (15 Dec, iOS 26+): signed in, installed, notifications on + test sent; Shane: "it all worked". Today's app has raw color-mix (no build fallback), so it degrades fine.
- **Step 7 started (15 Dec):** HQ_V2_TEST=on in .env (with HQ_PUBLIC=staff) lets hqweb.TESTERS into /v2. Invite card
  (tools/dm_testers.py, banner assets/hq-v2-testers.png) DMed to Shane, who forwards it to Kingpin, Wheelie racer, Bryddz.
  jorgeskies (n0tjxrge787) added too. **Shane 15 Dec: testers until Sat 19 Dec, then launch early** (was Wed 30 Dec).
- **Plate wall in the app (15 Dec, Shane: before launch):** /v2/plates (hqv2.plate_wall: staff by role, riders newest first,
  /plate/<id>.png?w=400), linked from Crew. Plate maker backdrop lit (was near-black).
- **Launch ARMED (15 Dec, Shane: card good, go Sat 19 Dec 19:00):** hq-golive.timer -> hq_golive.py sets HQ_PUBLIC=on, which
  makes hqv2.live(): /v2 opens to everyone allowed and old pages 302 into /v2 (hqv2.old_to_v2; old installs follow). Address
  stays /v2/. Then hq_launch.py post: card v6 + buttons (Open HQ, plate wall), @everyone. Push dedupe: a /v2 subscription
  (app=v2) drops the member's old-app subs on the same push service (tests/test_v2launch.py). Hold: systemctl --user disable --now hq-golive.timer
  Dedupe checked on Shane's Pixel 15 Dec: 3 subs -> 1 (app=v2). Caveat: drops old Chrome subs on PC/tablet too (same push service).
  Launch also sets HQ_ANNIV=on (anniversary pings, Shane 15 Dec).
- **Launch extras (16 Dec, Shane):** first-visit welcome sheet on Home (welcome.tsx, portal to body, once per device via
  hqv2:welcomed); Staff tab 'Using the app' (hqv2.app_users from hq_v2_seen.json). Next after launch maybe: notification inbox. Rules "who to ask" lines approved as they are.
- **/v2 installable (15 Dec):** hq/web/public/{manifest.webmanifest (id/scope /v2/), sw.js (scope /v2/: network-first
  pages with the saved shell offline, built files kept, push + notification taps; old-app push URLs map to /v2/...)},
  served without login (hqweb.route lets /v2/sw.js and /v2/manifest.webmanifest through). Me has the real notification
  switches (today's /api/m/push-*), Home has the install card. Headless Brave: SW controls /v2/, no installability errors.
  **At launch:** /v2 becomes / : change manifest id/start_url/scope and SW scope to /, and one device subscribed in both
  apps gets each push twice until the old subscription is dropped (unsubscribe old-SW subs or dedupe by uid).

- 16 Dec: v1 retired early (Shane: "I just want one up"). hqv2.live() is now also true during the tester round (HQ_PUBLIC=staff + HQ_V2_TEST=on), so every old page redirects into /v2 and /hq lands on /v2. Old code stays as the fallback; delete it in step 8, about a week after launch.

- 16 Dec: Shane: "Build the notification inbox after launch" (idea 3: an in-app list of past notifications). Start after Sat 19 Dec launch; preview to Shane before it goes live.

- 16 Dec: LOOKS OVERHAUL agreed for AFTER launch (Shane). Brief: "same feel, levelled up" (keep pink on near-black), problem: "looks too AI slop". Likely tells to rethink: the "• LABEL" mono pill above every section, serif-italic last word in every page title, pink glow/gradient on buttons and cards, letter-spaced mono everywhere, radial pink haze behind every page. Start with before/after mock-ups on Shane's real screens (2-3 pages) before touching code.
- 16 Dec, Shane refined it: "more iOS glass effect look with a little less pink". So: frosted translucent glass surfaces (blur + saturate, thin light edge, soft depth) over a subtle backdrop, pink kept as the accent only (buttons/active states), not washes and glows. The AI-slop list above is my guess, not his.
- 16 Dec, CHOSEN references (Shane): Apple Weather (glass cards over a full-screen backdrop: Home) + Apple Sports (glass score cards/tables: Ranks, stats), Raycast (raycast.com) for how little pink: pink only on primary buttons/active tab/highlights. Skills: impeccable (direction + mock-ups), ui-design dark-mode-design/colour-palette, visual-critique against the references. Test blur perf on Pixel + BrowserStack iPhones.
- 16 Dec: rough CSS-reskin glass sketch (same layout, less pink) REJECTED by Shane: "looks like a downgrade". He wants a real visual overhaul: new layouts/structure, not recolouring. Next: 2-3 from-scratch Home mock-ups led by the Weather/Sports references (full-bleed imagery, big numbers, one focal element), sent as on-phone images to pick from.
- 16 Dec: 3 from-scratch Home mock-ups DMed to Shane (hq/mockups/: A Weather, B Sports, C Garage; gen.py makes them from saved API JSON). Waiting on his pick.
- 16 Dec: Shane asked for "a mix of A and B with a smidge of C" -> D (hq/mockups/d-mix.png) sent.
- 16 Dec: "mix that with current v2" -> E Home (all v2 Home sections, serif pink greeting) + F Ranks (glass podium + list) sent (hq/mockups/).
- 16 Dec: Shane: backdrop must be the SAME on every page (one photo, one treatment: crew street photo, light blur, darkened).
- 16 Dec: Shane liked E/F with one backdrop ("Looks good"); wants idle movement -> MOTION in gen.py: backdrop drift (pre-blurred image, transform only), staggered glass sheen, breathing live dots, BLS number roll, green speaking ring, #1 medal glint; reduced-motion off. Videos hq/mockups/*-m.mp4.
- 16 Dec: sheen band replaced (Shane: "could look better") by a specular rim light travelling round each glass card (conic-gradient border via @property --a, 16 s, staggered) + faint drifting top reflection. Build note: limit to on-screen cards for performance.
- 16 Dec: motion videos now filmed frame by frame (hq/mockups/film.py: freezes CSS animations, steps 30 fps, 2x screenshots) since live screencast was low-res/choppy; rim made a bit brighter (.9, 1.5px).
- 16 Dec: rim-only rejected (Shane: "actual sheen rather than a rim") -> take 3: wide soft diagonal gleam across the surface (plus-lighter, brighter at top) + edge lighting where it passes, cascading down the cards 0.22 s apart, 7 s cycle.
- 16 Dec: Shane: sheen "could look more professional" -> take 4: ONE shared light source (radial glow, background fixed to screen, drifting 20 s alternate via @property --lx/--ly; glow .2, edge .8 after "a bit brighter"); cards show their part of it, edges brighten near it. iOS Safari ignores background-attachment:fixed: real build sets per-card offsets in JS.
- 16 Dec, MORE references added (Shane): Whoop (dark premium stats: big rings, one key number per screen -> level ring, You card), Strava (crew activity with kudos, club leaderboards, segment "your best" -> crew activity reactions, personal Ranks), Forza Horizon menus (bold festival car-culture tiles and type -> bike-life attitude). Alongside Apple Weather + Apple Sports + Raycast.
- 16 Dec: G Home + H Ranks with the new refs sent (hq/mockups/g-home.png, h-ranks.png): Forza RIDE NOW photo tile + bold italic headings; Whoop 3-ring "Your week" card; Strava props on activity, place-movement arrows on Ranks, YOU tag. Props/arrows are placeholder numbers (need: props storage, daily rank snapshot).
- 16 Dec: big "Riding BLS 271" hero dropped (Shane: "Don't really like the big riding bls"); greeting leads (hq/mockups/g2-home.png), live count stays on the RIDE NOW tile.
- 16 Dec: Shane asked for "a few completely different designs" -> 3 sent (hq/mockups/x1-bento, x2-social, x3-game; gen2.py): Bento one-screen tiles, Social feed with crew stories + props, Game pause-menu with player card + ticker. Waiting on his pick vs the glass direction (g2-home).
- 16 Dec: Shane unsure, asked for "a mix of all 3" -> x4-mix (hq/mockups/x4-mix.png): game player card + PLAY BLS tile + ticker, social stories + props, bento tiles; one screen.
- 16 Dec: x4 mix REJECTED ("cheap and tacky"): mixing game italics + story rings + flat bento + ticker = no single visual language. Lesson: one material, one light, restrained palette, one clear lead. Recommended to Shane: lock the glass direction (g2-home + h-ranks + shared light); maybe a quiet glass crew-stories row.
- 16 Dec: Shane: "Not too keen on the full iOS look, just wanted slight hints". New direction = TODAY'S v2 + slight iOS touches (hq/mockups/hint.css, home-hint.png, ranks-hint.png): floating frosted tab bar, slightly translucent blurred cards with thin top light edge + rounder corners, quieter pink glows, very faint shared light. Layout/pink/pills/serif unchanged.
- 16 Dec: Shane: "V2 could look less ai slop and slightly less pink" + "a little android material you inspiration". -> hq/mockups/hint3.css (+ home-v3/ranks-v3/crew-v3.png): plain sentence-case section headings (no mono pills), two-tone titles in Inter (no serif italic), no mono numbers, dark hero card, page haze gone, white rank-row lines, podium numbers in Inter; iOS: floating frosted tab bar, translucent cards w/ top light edge; M3: tonal tint (--m-surf/--m-tonal #3b2a32/--m-on-tonal #ffd9e2) on cards + secondary buttons, tonal nav pill, outlined segmented switch, 24-28px corners, pill buttons.
- 16 Dec: hint3 still "could look way better". Patching v2 with CSS has hit its limit. Asked Shane for 2-3 screenshots of apps he finds premium, or which of cleaner / richer / sharper. Next: proper redesign of core components (type scale, spacing, cards, imagery) after launch, from his references.
- 16 Dec: Shane unsure which apps to take from -> taste test sent (hq/mockups/taste.png): same level+top3 piece in A Clean, B Rich, C Sharp, D Street, E Soft, F Glass. Waiting on his favourite 1-2 and least.
- 16 Dec: taste test answer: B (Rich) + E (Soft) + F (Glass); not A/C/D. -> y-home/y-ranks (hq/mockups/gen3.py): plate hero, tonal pill rows (E), frosted panels over one blurred backdrop, floating glass tab bar w/ tonal active pill, soft pink bar #ffb1c8, on-tonal #ffd9e2, pink only on primary buttons + own row; no mono pills, no serif.
- 16 Dec: y-home still "too AI made" (every section a rounded card, generic type, no signature). -> z-home "plate language" (hq/mockups/gen4.py): plate hero un-boxed with shadow+reflection, stats as gold mini number plates with bolts, Oswald (plate font) headings/numbers, sections on the page with hairlines, glass only on Play BLS + tab bar.
- 16 Dec: Shane: plate-language z-home "looks okay, will need a lot of perfection and refinement"; he pasted advice to lock a design system first. -> hq/DESIGN.md written (tokens, signature elements, boxes rule, pink rule, banned list, per-page process). All overhaul work follows it.
- 16 Dec: Home refinement round 1 (hq/mockups/gen5.py, z2-home.png, z2-home-tilt.mp4): tilt-light plate (deviceorientation drives --tx/--ty; masked light band), clean drop-shadow (plate PNG has transparent margins, so box-shadow drew a box), mini plates with gold frame + labels outside, 17px headings, tokens/4px/focus/aria. Hallmark sloplint 46 -> 19 FAIL. Review skills installed: web-design-guidelines, mobile-native, emil-design-eng, review-animations, hallmark (audit only). DM preview sent.
- 16 Dec: Home round 2 moments (hq/mockups/gen6.py): level-up (sweep, Level plate flip, XP refill, toast across the top bar), long-press plate sheet (Vaul curve; Edit plate / Share as image / Plate wall), pull-to-refresh chrome gear (Shane swapped it from a bolt), plate light by time of day (afternoon neutral, evening amber, night blue, "Late one" greeting). DM previews sent; waiting for keepers.
- 16 Dec: pull-to-refresh take 3 = burnout wheel (gen7.py, r3-burnout.mp4): Shane found the gear not animated enough. Wheel drops + spins up on pull, burnout while loading (smeared spokes, shake, smoke out the back), launches right with a tyre mark before the page returns.
- 16 Dec: pull-to-refresh take 5 (gen9.py, r6-*): Shane sent 4 wheel refs; sport style "looks shit" (dropped), dirt style better -> refined dirt wheel (block knobs, slim gold rim + inner wall, 36 crossed spokes + nipples, chrome hub with dome bolts/windows); rev kick, spoke smear, shudder, jet + billows + rubber bits, squat + launch burst.
- 16 Dec: pull-to-refresh wheel now a Blender render (hq/mockups/wheel3d/wheel.py, Cycles CPU ~12 s at 512px; run via blender-core run_in_blender.py from ~/.cache/hq-wheel, flatpak cannot read /tmp). Shane: drawn SVG wheel "big and cheap". 5 refinement passes: wave disc + satin gold carrier, tapered knobs, laced satin spokes, reflection-only softbox (light visible_diffuse=False) so metals shine but rubber stays matte, AgX Punchy for gold. Shown at 48px. Next if approved: spin frames (period 10 deg) + motion-blur frames, smaller lower smoke.
- 16 Dec: hub redone (Shane: centre looked like an old-car hubcap) -> one-piece wave disc, 6 hex bolts, hex axle nut, hollow axle; approved "Looks good". Burnout take 7 (gen10.py, r8-burnout*.mp4): sprites wheel3d/wheel-sharp.webp (36x10deg, 290 KB) + wheel-blur.webp (6 frames, Cycles motion blur 130deg, 54 KB); 48px; smaller low smoke. Gotchas: steps() end frame must be W*35 with jump-none or the wheel blanks; keep sharp opaque until blur is in.
- 16 Dec: burnout smoke thickened (approved direction). Level-up v2 with the 3D wheel (gen11.py, r9-levelup*.mp4): wheel rolls in on the stat plates, burnout smoke fully hides Level while 30->31 swaps, launches off, smoke clears to a glowing 31, then plate sweep + toast. No tyre mark here (it struck through the labels).
- 16 Dec: level-up v3 (gen12.py, r10-levelup*.mp4): Shane "could do with refinement". Rolling synced to distance via generated step keyframes from the cubic-bezier (sprite frames up = clockwise = rolling right; v2 rolled backwards), SVG feTurbulence+feDisplacementMap on the smoke box (filter needs a sized box, not a 0x0 origin), settle + glint on 31 as smoke thins, big-plate sweep on the same beat, ~3.5 s. Gotcha: scaling .in covered the mini gold frame; scale the number only.
- 16 Dec: Shane: add vibration + slow-phone fallback (mockups/fx-runtime.ts), keep the plate sheet, clock light dropped, do the other pages + the talking check. Talking line was mock-only (HQ has muted/deaf/live, not speaking) -> mocks now say "<first> and N others"; "in voice for 2h" needs bot to record voice join times (after launch). Pages in plate language: gen14.py -> p-ranks/crew/clips/me.jpg (podium of real plates, chase line, plate wall strip, plates in crew rows, top clip card, Me with plate + sheet hint). Rank-up moment gen15.py/r12-rankup.mp4. DESIGN.md gained a Moments section.
