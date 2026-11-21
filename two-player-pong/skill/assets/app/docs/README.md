# Paddle Duel – mobile app project

Local two-player paddle game, packaged with Capacitor 8 for Google Play and the App Store.

```
www/                 the game (index.html) + installable-web-app files (manifest, offline cache, icons)
assets/              icon + splash sources → `npm run icons` makes every size
store/               screenshots, Play feature graphic + icon, listing text, privacy policy template
scripts/             patch-native.mjs – run after adding the native platforms
native-extras/       iOS privacy manifest (no tracking, no data collected)
server/              online relay server (no dependencies) + VPS setup guide
capacitor.config.json, package.json
RELEASE-GUIDE.md     ← start here
```

Quick start: `npm install && npx cap add android && npx cap add ios && npm run patch && npm run icons && npx cap sync`

Play it in a browser: open `www/index.html`. To install it as a web app on a phone, host `www/` on any HTTPS site and use "Add to Home Screen". It then works offline.
