# Paddle Duel: getting it onto Google Play and the App Store

This folder is a ready-made **Capacitor 8** project. Capacitor wraps the game (one HTML file in `www/`) in a real Android app and a real iPhone/iPad app. The game is bundled inside the app, so it works with no internet.

What's already done for you:
- Game tuned for phones: landscape lock, notch/safe-area support, sound unlocks on first tap, pauses when you switch apps, vibration on hits, compact layout for short screens
- App icon and splash-screen artwork (`assets/`), turned into every required size by `npm run icons`
- Store graphics: screenshots for Android phone, 6.9" iPhone and 13" iPad, Play feature graphic and Play icon (`store/`)
- Draft store listing text with character counts (`store/listing.md`) and a privacy policy template (`store/privacy-policy.html`)
- `scripts/patch-native.mjs`: applies landscape lock, full screen, hidden status bar, the iOS "no encryption" export answer and the camera/photo wording to the native projects
- iOS privacy manifest declaring no tracking and no data collection (`native-extras/PrivacyInfo.xcprivacy`)
- **Online relay server** (`server/pong-relay.mjs`, no dependencies) plus setup steps for your VPS (`server/README.md`)

What only you can do: create the developer accounts, sign the apps with your own keys, build on your own computers, and submit. The steps are below.

---

## 0. Decide these first (they're hard to change later)

| Item | Placeholder | What to do |
|---|---|---|
| App name | Paddle Duel | Choose a name you can own. **Not "Pong"** (Atari trade mark). Search IP Australia, both stores and the web. |
| App ID / bundle ID | `com.example.paddleduel` | Reverse of a domain you control, e.g. `au.com.yourbusiness.paddleduel`. **Can never be changed** once published. Edit `capacitor.config.json` **before** step 2. |
| Privacy policy URL | – | Fill in `store/privacy-policy.html` and host it on your website. Apple requires one for every app. Google asks for one in App content. |
| Support URL / email | – | A simple contact page. Apple requires a support URL. |
| Developer account type (Google) | – | **Organisation** account (needs a D-U-N-S number for your business) skips the 12-tester rule below. **Personal** account: closed test first. |

If you rename the app, also change `CONFIG.title` in `www/index.html` (the name shown in the game) and `appName` in `capacitor.config.json`.

**Online play:** set up the relay server first (`server/README.md`, about 20 minutes on a VPS), then put its address in `www/index.html` → `onlineServer: 'wss://pong.yourdomain.com'` (or rebuild with `--server`). If you ship without a server, the Online button just explains that online play isn't available, and everything else works.

## 1. What you need

| | Android | iPhone / iPad |
|---|---|---|
| Computer | Windows, Mac or Linux | **A Mac** (required by Apple) |
| Software | Node.js 22+, Android Studio (Otter 2025.2.1 or newer), which includes JDK 21 | Node.js 22+, **Xcode 26 or newer** (since 28 April 2026 App Store Connect only accepts builds made with Xcode 26 and the iOS 26 SDK) |
| Account | Google Play Console: **US$25 one-time** | Apple Developer Program: annual fee (check the current AUD price on developer.apple.com) |
| Test device | Any Android phone or tablet | An iPhone or iPad (strongly recommended) |

## 2. Set up the project (once)

```bash
npm install                 # installs Capacitor 8 + the haptics and splash-screen plugins
npx cap add android         # creates the android/ folder
npx cap add ios             # Mac only: creates the ios/ folder
npm run patch               # landscape, full screen, export answer, camera/photo wording, privacy manifest
npm run icons               # makes every icon + splash size from assets/
npx cap sync                # copies the game into both apps
```

**iOS, one manual step:** open the project (`npm run open:ios`), then in Xcode drag `ios/App/App/PrivacyInfo.xcprivacy` into the **App** folder in the left sidebar and tick the **App** target.

Run `npm run patch` again whenever you delete and re-add a platform.

## 3. Test on real devices

- Android: `npm run open:android`, plug in the phone (USB debugging on), then press ▶ Run.
- iOS: `npm run open:ios`, choose your Team under *Signing & Capabilities*, pick your iPhone, then press ▶ Run.

Checklist:
- [ ] Start-up animation plays and tapping skips it
- [ ] Sound plays after the first tap; volume sliders work
- [ ] The screen stays landscape when you rotate the device
- [ ] Nothing hides under the notch or home bar
- [ ] Two people can drag at the same time, one on each half
- [ ] Vibration on hits (turn off in Settings → Gameplay)
- [ ] Settings → Colours → Choose image… opens the photo picker (try "Take Photo" too) and the background stays after closing the app
- [ ] Switching apps or locking the screen pauses the game
- [ ] Airplane mode: everything except Online still works
- [ ] vs Computer on each difficulty; a game controller (Bluetooth) moves the paddle
- [ ] Online: host on one phone, join from another with the code; pause, rematch, and close one app (the other should return to the menu)
- [ ] Change the phone's language to Spanish, French or German and check the game follows it

## 4. Version numbers (each upload must be higher)

- Android: `android/app/build.gradle` → `versionCode` (1, 2, 3 …) and `versionName` ("1.0.0")
- iOS: Xcode → App target → General → **Version** ("1.0.0") and **Build** (1, 2, 3 …)

## 5. Google Play

1. **Check the target SDK.** From 31 August 2026, new apps must target **Android 16 (API 36)**. Capacitor 8 already sets `targetSdkVersion = 36` in `android/variables.gradle`, but check it.
2. **Build a signed bundle.** Android Studio → *Build → Generate Signed App Bundle* → create an **upload key**. ⚠️ Back up the keystore file and passwords (password manager + offline copy). Losing them makes updates painful.
3. **Play Console → Create app**, then fill in **App content**: privacy policy URL, Ads = No, App access = all functionality available, Content rating questionnaire (users interact = yes if online is on), Target audience, and **Data safety** (see `store/listing.md`; it depends on whether online play is on).
4. **Store listing:** copy from `store/listing.md`; upload `play-icon-512.png`, `play-feature-graphic-1024x500.png` and `screenshots/android-phone/*`.
5. **Personal account created after 13 Nov 2023:** upload the bundle to **Closed testing**, invite **at least 12 testers** and keep them opted in for **14 days in a row**, then apply for production access (Google asks a few questions about the test). Organisation accounts can go straight to Production.
6. **Production → Create release** → upload the same `.aab` → Send for review.

## 6. Apple App Store

1. **App Store Connect → Apps → +** → use the same bundle ID as `capacitor.config.json`.
2. **Xcode:** select *Any iOS Device* → *Product → Archive* → *Distribute App → App Store Connect*.
3. **TestFlight:** install it on your own device and run the checklist again.
4. **App information:** name, subtitle, category, privacy policy URL and support URL (from `store/listing.md`).
5. **App Privacy:** **Data Not Collected** (see the note in `store/listing.md` if online play is on).
6. **Age rating questionnaire:** answer None/No to everything.
7. **Screenshots:** 6.9" iPhone from `screenshots/iphone-6.9/` and 13" iPad from `screenshots/ipad-13/`. If you don't want iPad support, remove iPad under *General → Supported Destinations* before archiving.
8. **Export compliance** is answered automatically (`ITSAppUsesNonExemptEncryption = NO`).
9. Add the **review notes** from `store/listing.md` → **Submit for Review**.

**The main Apple risk is Guideline 4.2 (Minimum Functionality).** Apple rejects apps that feel like a repackaged website. In this build, the game is fully bundled and works offline, uses native vibration and a landscape lock, has no web links or login, and has plenty of settings. The game now also has a computer opponent, online play, controller support, achievements and four languages, which all help. If Apple still rejects it, reply in Resolution Center explaining that it's a complete game. Connecting the built-in achievements to Game Center (below) adds more native depth.

**Game Center / Google Play Games (optional):** the game unlocks 12 achievements itself and announces each one with `CONFIG.onAchievement(id)` and a `pong:achievement` browser event. To mirror them in Game Center / Play Games:
1. Create the 12 achievements in App Store Connect and Play Console, using the IDs in the game: `first_match`, `ten_matches`, `rally20`, `rally50`, `shutout`, `comeback`, `speed`, `beat_easy`, `beat_normal`, `beat_hard`, `collector`, `online_win`.
2. Add a Capacitor game-services plugin and sign the player in.
3. Set `onAchievement` to call the plugin's unlock function.

This step needs native setup and testing on real devices, so it isn't pre-wired.

## 7. Updating the game later

1. Rebuild `www/index.html` from the latest template, or edit it directly.
2. `npx cap sync`
3. Increase the version numbers (step 4), build and upload again.

## 8. Rough timeline

| Step | Time |
|---|---|
| Accounts (Apple identity check, Google verification, D-U-N-S if organisation) | a few days to 2 weeks |
| Project setup + device testing | ½–1 day |
| Google closed test (personal accounts only) | 14 days minimum |
| Store review | usually 1–3 days each, can be longer |

---
Store listing languages: the game supports EN/ES/FR/DE, so you can add translated listings in both stores (see `store/listing.md`).

Checked November 2026: Capacitor 8.x (Capacitor 9 is expected around the end of November 2026; staying on 8 is fine), Google Play target API 36, Apple Xcode 26 / iOS 26 SDK, Google 12-testers-for-14-days rule. Store rules change often, so check the current requirements before submitting.
