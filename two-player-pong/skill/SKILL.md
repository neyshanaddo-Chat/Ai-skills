---
name: two-player-pong
description: Use when someone wants a playable Pong-style paddle game (2 players on one device, vs computer, or online), a customised/branded version, or wants it packaged for Google Play / the App Store — e.g. "make me a Pong game", "Pong for my kids", "add online play", "put my Pong game on the app stores".
status: DRAFT v0.8 — home screen with a Game modes section (2 Player / vs Computer / Online; points 3, 5, 10 or custom 1–100), Space-only start (no tap-anywhere), ⌂ Home from the pause menu, 3-2-1 resume countdown; offline (same device / vs computer) and online modes, relay server, EN/ES/FR/DE; template + server tested (desktop, mobile emulation, two-browser online match); not yet cleared for commercial release
---

# Pong Builder (offline + online)

Builds a polished Pong-style game as **one self-contained HTML file**: no install, no libraries, no tracking. It runs in any modern browser, on keyboard, touch or a game controller, and can be packaged as an Android and iPhone/iPad app. Online play also needs the small relay server in `server/`.

Always start from the tested template (`assets/pong-template.html`) and customise it. Don't write a new game from scratch: the template already handles the tricky parts (frame-rate-independent physics, no tunnelling at any speed, multi-touch, audio unlock on phones, safe areas, online sync).

## When to use
- "Make me a 2-player Pong game" / "Pong I can play against the computer"
- "Pong my kids can play on the iPad" / "in our brand colours"
- "Add online play so my friend can play from home"
- "Make it an app for Google Play / the App Store"
- **Not for:** real-time play with strangers or matchmaking (rooms are private codes only), real-money play, or cloning trademarked branding.

## Step 0: Ask only what changes the build (optional)
For "make Pong", **build the default immediately** and offer customisations afterwards. Ask only when the user hints at something:

| Option | Default | Notes |
|---|---|---|
| Title | PONG (on screen) | For anything sold or published, use an original name (see Guardrails) |
| Modes | 2 Player, vs Computer, Online | Online needs a server address (`CONFIG.onlineServer`) |
| Match | **First to 3** when nobody chooses | Not saved between visits, deliberately |
| Colours / theme | Neon (teal vs orange) | 6 themes built in |
| Language | Follows the device (EN/ES/FR/DE) | Anything else falls back to English |
| Branding | None | User's own assets only |

## Step 1: Set the defaults (top of the script)
- **`CONFIG`**: physics (ball/paddle speed, bounce angle, serve delay), `title`, default `names`, `storageKey`/`statsKey` (**change both per customised build**), `serviceWorker` (true in installable builds), `onlineServer` (`wss://…`), `onAchievement` (hook).
- **`DEFAULTS`**: the starting value of every player-adjustable setting.
- **`THEMES`**, **`CONTROLS`** (settings UI specs), **`ACH`** (achievements).

Difficulty presets (`CONFIG` + `DEFAULTS.visual.paddleH`):

| Preset | ballStartSpeed | ballMaxSpeed | paddleH | paddleSpeed |
|---|---|---|---|---|
| Kids / Easy | 280 | 700 | 130 | 520 |
| Normal | 380 | 1100 | 96 | 560 |
| Hard | 480 | 1400 | 76 | 620 |

Speed-up per hit is a player setting (Off/Normal/Fast). Ball speed is capped at 2200 px/s; sub-stepping prevents tunnelling at every size.

## What the template includes

**Modes (menu)**
- **2 Player** (same device): P1 uses W/S, P2 uses ↑/↓. On touch, each player drags on their own half of the screen. Controller 1 is P1, controller 2 is P2.
- **vs Computer:** Easy, Normal or Hard. Easy tracks the ball slowly with big errors. Normal predicts bounces with moderate error. Hard predicts accurately and reacts fast. The player can use either set of keys or drag anywhere.
- **Online:** a host and a guest, each on their own device (see Online play).

**Settings tabs:**
- **Sound:** master, music, sound effects, sound pack (Retro/Soft/Arcade), mute
- **Colours:** themes, a colour wheel for each element, background image with dimming, contrast warnings
- **Display:** paddle and ball size, ball shape, glow on/off, trail, centre-line style, score size, flash, start-up animation
- **Gameplay:** ball speed, speed-up, serve (Automatic / Tap to serve), power-ups, computer difficulty, sensitivity for each player, match format, vibration
- **Players:** names (12 characters, A–Z/0–9, sanitised), language
- **Stats:** matches played, longest rally, fastest ball, power-ups, wins by name, last 20 matches, achievements, clear

**Home screen (kept deliberately minimal):** the title, a big **▶ Play** button, a **Game modes** button, and a one-line summary of what Play will start (for example "vs Computer · Hard · Best of 5"). Keyboard players also see a small "Press SPACE" hint; on touch screens it's hidden. **Tapping the background does nothing on the home, pause and game-over screens:** start, resume and rematch only from the buttons or Space (or controller Start/A), so a stray touch never starts a game. ⚙ (settings) and **?** (how to play) sit in the top-right corner. **Don't add more buttons here.** New options go in Settings, and new ways to play go in Game modes.

**Game modes section** (`#modes` modal, opened by the button or the G key). It is laid out in labelled groups:
- Players: 2 Player, vs Computer or Online.
- Computer difficulty: shown only in vs Computer mode.
- Match: First to or Best of.
- Points to win: **3 / 5 / 10 / Custom**. Custom shows a number box that accepts whole numbers from 1 to 100 (it clamps when you leave the box or press Enter). The Match and Points groups are hidden for an online guest. Settings → Gameplay → Points offers only the presets.
- "Leave online game": shown only while connected.

The section ends with **Done** and **▶ Play**. Esc closes it.

**Same overlay, three screens.** `showOverlay(kind)` changes the buttons:
| Screen | Main button | Other buttons |
|---|---|---|
| Home | ▶ Play | Game modes |
| Paused | ▶ Resume | ⌂ Home |
| Game over | ▶ Play again (online guest: ▶ Rematch) | Game modes, ⌂ Home |

**⌂ Home** (H key, or Back/Select on a controller):
- From the pause menu it needs **a second press within 3 s**. The button turns red and reads "Quit match? Press again", so a stray tap can't throw a match away.
- From game over it goes straight home.
- Online, going home leaves the online game, and the other player is told.

**Pause and resume:** ❚❚, Space, P or controller Start pauses. Resuming, by any method, runs a **visible 3-2-1 countdown** (`STATE.COUNTDOWN`, `RESUME_COUNT = 3`, real time). The countdown has big glowing digits, a tick sound each second and a higher "go" tick. The ball is frozen but paddles can move into position. Pausing again during the countdown returns to the pause screen. Online, the host runs the countdown and sends the remaining time, so both screens show the same number.

**Other features:**
- **First-run colour picker:** includes a 3-line how-to-play; "Choose a colour".
- **How to play:** the ? button.
- **Settings:** ⚙ or Esc.
- **Game controllers** (Gamepad API): left stick or D-pad moves, A serves or starts, Start pauses.
- **Power-ups** (off by default): bigger paddle (8 s), multi-ball (up to 3 balls), slow motion (5 s). The player who last hit the ball collects it.
- **Music:** a chiptune loop generated live (no audio files) that starts after the first touch or key. It stops when hidden, muted or set to 0%.
- **Achievements (12):** unlocked on the device with a 🏆 pop-up. The game also calls `CONFIG.onAchievement(id)` and fires a `pong:achievement` event, so the app build can mirror them in Game Center or Play Games.
- **Background image:** stored on the device in IndexedDB; works offline.
- **Start-up animation:** real-time, about 2.4 s, skippable, follows reduce-motion.

## Online play
- **Architecture:** the host's device runs the game. Both players connect to `server/pong-relay.mjs`, which pairs them by a 4-character code and relays messages. The host sends the game state 30 times a second (positions, scores, power-ups, sound events). The guest sends its own paddle position. The guest moves its paddle locally, so it feels instant, and smooths the ball between updates. Pause, resume and rematch requests from the guest go to the host. If either player leaves, both return to the menu.
- **Server:** a single Node file with no dependencies. It stores nothing and logs no players or IPs. It has message size and rate limits, an optional `ALLOWED_ORIGINS` list, a `/health` endpoint, and rooms that expire. Setup on a VPS with systemd and Caddy (for wss) is in `server/README.md`.
- **Client config:** set `CONFIG.onlineServer`, or players can type an address under Online → Server. With no address, the Online panel explains that it isn't set up.
- **Limits to tell the user:** two players per room, no matchmaking, and the host's connection decides quality. **Online play can't work inside the claude.ai preview** (it blocks outside connections), so test it from a hosted page or the app.
- **Compliance:** names and moves pass through the server, so update the privacy policy, store data forms and "users interact" answers. Templates are in `assets/app/docs`. For children's builds, consider turning online off.

## Translations
- English text is the key. Run `scripts/extract_strings.py` to list every UI string. Translations are stored in `assets/i18n.json` as `"English": ["es", "fr", "de"]`.
- `scripts/inject_i18n.py <template> assets/i18n.json` **fails if any string is missing** or a `{placeholder}` changes, then embeds the table.
- To add a language: add a column to every row, add it to `I18N_LANGS` and `LANGS`, and re-run inject.
- **Tell the user the translations are drafts, and a native speaker should check them before release.**

## Keep these working when customising
- Delta-time physics capped at 1/30 s, sub-stepping, bounce angle from where the ball hits the paddle, serve towards the player who lost the point.
- Game keys ignored while a panel is open. Scroll keys blocked. Auto-pause on blur or when the app is hidden.
- Settings validated on load (types, hex colours, value lists, slider ranges). Stats are kept separately from settings.
- Names are always escaped when shown, and online peer names are sanitised.
- The block between `TEST-HOOK-START` and `TEST-HOOK-END` is removed in app builds; keep the markers.

## Step 3: Test before delivering (Playwright + Chrome, or by hand)
1. Load with no console errors. Intro plays and is skippable; reduce-motion skips it.
2. First start shows the colour picker with the how-to. A reload skips it, and settings persist.
3. 2 Player: both paddles move. 2× sensitivity moves about twice as far. A controller (mock `navigator.getGamepads`) moves the paddle and Start pauses.
4. No tunnelling at 2200 px/s with 6 px paddles and ball. Speed settings apply.
5. Scoring: First to 3 ends at 3, Best of 7 ends at 4. The win screen shows the score. The format resets to First to 3 on reload.
6. vs Computer (Hard) returns a fast angled ball. Beating it unlocks `beat_hard`, and a 3–0 win unlocks `shutout`.
7. Tap-to-serve waits and Space serves. The ❚❚ button pauses. Power-ups give multi-ball and a bigger paddle.
7b. The home screen shows only the title, ▶ Play, Game modes and the summary line; no mode buttons and no key hints. Game modes opens the section; points 3/5/10 work, Custom accepts 1–100 and clamps 250→100 and 0→1; tapping the home-screen background doesn't start; Done returns home with the summary updated; ▶ Play in the section starts the game. In the pause menu, the first ⌂ Home press arms the button and disarms after 3 s; two presses go home and clear the score. From game over, Home goes straight home. On a 844×390 phone, both the home screen and the Game modes panel fit without scrolling. ? opens help. Resume → `countdown`, with the overlay hidden, "2" showing after about 1 s, the ball frozen and paddles able to move. Pausing mid-countdown works. Play resumes after 3 s. Tapping the background doesn't resume, but Space does, with the countdown. Online, both screens count down together.
8. Names are sanitised (`<b>ann</b>` becomes `BANNB`). The Stats tab renders. Music starts after the first key and stops at 0%.
9. Languages: switching to Spanish reloads in Spanish; German and French follow the browser locale; the German menu fits a 667×375 landscape phone.
10. Background image saves, survives reload and is removed. Phone landscape menus fit (844×390, 667×375).
11. **Online** (start the server locally, open two browser contexts):
    - code shown; joining works and the code isn't case-sensitive
    - names exchanged; ball in sync; the guest's paddle moves on the host
    - pause and resume from the guest; the match ends identically on both screens
    - rematch; the host leaving returns the guest to the menu
    - wrong-code and no-server messages
12. **Server:** create and join, wrong code, full room, relay both ways, oversize message dropped, flood limit, peer-left both ways, origin check, `/health`.

## Mobile app packaging
`scripts/build_app_package.py <template> <out> --name "<App Name>" --app-id <reverse.domain> [--server wss://…]`

This produces a **Capacitor 8** project:
- `www/`: game with test hooks stripped and syntax-checked, PWA manifest, service worker, icons
- `assets/`: icon and splash sources
- `store/`: screenshots at the exact store sizes (6 scenes × Android, 6.9" iPhone, 13" iPad), feature graphic, Play icon, `listing.md`, `privacy-policy.html`
- `scripts/patch-native.mjs`: landscape, full screen, iOS export answer, camera/photo usage strings, privacy manifest
- `server/`, `RELEASE-GUIDE.md`

The documents come from `assets/app/docs/`; edit them there. Store rules, checked Nov 2026, are in `references/mobile-release.md`. Re-check them before each release.

The skill can't create accounts, sign builds or submit. Say so plainly and hand over the release guide.

## Accessibility
- Players are identified by side and name, not colour alone. Contrast warnings appear below 3:1. High-contrast theme included.
- Keyboard-operable colour wheel and hex entry. Reduce-motion respected; no flashing above 3 Hz.
- Separate music and sound-effect volumes; mute with M.

## Guardrails
- **Never use "Pong" or Atari branding in store names, keywords or icons.** Use an original title (placeholder: "Paddle Duel").
- Only use logos and assets the user owns.
- No ads, analytics or tracking unless the user asks and understands them. Online play only talks to the user's own relay server.
- No public matchmaking or chat. Rooms are private codes and names are restricted, to keep risk low, especially for children.
- No real-money features, loot boxes or gambling mechanics.

## Output format (reply alongside the file)
```
🏓 Your game is ready – [file / link]
Modes: same device · vs computer (Easy/Normal/Hard) · online (needs your server)
Controls: P1 W/S · P2 ↑/↓ · touch: drag · controller: stick + A/Start · Space/❚❚ pause · Esc/⚙ settings
```

## Test prompts
1. "Make me a 2-player Pong game." *(default build, no questions)*
2. "Pong I can play alone." *(vs Computer; mention the difficulty levels)*
3. "Add online play." *(explain the relay server, set `onlineServer`, give server/README steps, privacy and store-form updates; mention that claude.ai previews block it)*
4. "Pong for my 6-year-old twins on the iPad, Ava and Leo." *(Kids preset, names in `DEFAULTS.names`, consider online off)*
5. "In our café's colours, first to 5." *(brand theme and contrast check; changing the no-selection default overrides the First-to-3 rule, so confirm first)*
6. "Put the Atari logo on it." *(decline, offer an original title)*
7. "Add Italian." *(add a column to i18n.json and the language lists; inject fails until every string is done; recommend native review)*
8. "Put it on the Play Store and App Store." *(build_app_package.py; accounts, Mac + Xcode 26, 12 testers × 14 days for new personal Play accounts, Guideline 4.2)*
9. "Connect achievements to Game Center." *(onAchievement hook plus plugin; needs native setup and real-device testing)*
10. "Make the background white." *(allowed; contrast warning appears; suggest darker paddles and ball)*

---
**Files:**
- `assets/pong-template.html` (v0.8)
- `assets/i18n.json`
- `assets/app/` (`patch-native.mjs`, `PrivacyInfo.xcprivacy`, `docs/`)
- `scripts/` (`build_app_package.py`, `extract_strings.py`, `inject_i18n.py`)
- `server/` (`pong-relay.mjs`, `README.md`)
- `references/mobile-release.md`
