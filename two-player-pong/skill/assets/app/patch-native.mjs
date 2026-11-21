// Run after `npx cap add android` / `npx cap add ios` (and again if you ever delete and re-add a platform):
//   node scripts/patch-native.mjs
// Makes the native projects match the game: landscape only, full screen, no status bar,
// "no encryption" export answer for iOS, and copies the iOS privacy manifest in.
// Safe to run more than once. Uses only Node built-ins.
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
let changed = 0;
const log = m => console.log('• ' + m);

// ---------- Android ----------
const manifest = path.join(root, 'android/app/src/main/AndroidManifest.xml');
if (fs.existsSync(manifest)) {
  let x = fs.readFileSync(manifest, 'utf8');
  // the launcher activity is the one Capacitor names .MainActivity
  x = x.replace(/<activity\b([^>]*?android:name="\.MainActivity"[^>]*?)>/s, (m, attrs) => {
    if (/android:screenOrientation=/.test(attrs)) attrs = attrs.replace(/android:screenOrientation="[^"]*"/, 'android:screenOrientation="sensorLandscape"');
    else attrs += '\n            android:screenOrientation="sensorLandscape"';
    return `<activity${attrs}>`;
  });
  fs.writeFileSync(manifest, x); changed++;
  log('Android: MainActivity locked to landscape (sensorLandscape)');
} else log('Android project not found – run `npx cap add android` first (skipped)');

// ---------- iOS ----------
const plistPath = path.join(root, 'ios/App/App/Info.plist');
if (fs.existsSync(plistPath)) {
  let p = fs.readFileSync(plistPath, 'utf8');
  const landscape = '<array>\n\t\t<string>UIInterfaceOrientationLandscapeLeft</string>\n\t\t<string>UIInterfaceOrientationLandscapeRight</string>\n\t</array>';
  const setKey = (key, valueXml) => {
    const re = new RegExp(`(<key>${key.replace(/[~]/g, '\\~')}</key>\\s*)(<array>[\\s\\S]*?</array>|<true/>|<false/>|<string>[\\s\\S]*?</string>)`);
    if (re.test(p)) p = p.replace(re, `$1${valueXml}`);
    else p = p.replace(/<\/dict>\s*<\/plist>\s*$/, `\t<key>${key}</key>\n\t${valueXml}\n</dict>\n</plist>\n`);
  };
  setKey('UISupportedInterfaceOrientations', landscape);
  setKey('UISupportedInterfaceOrientations~ipad', landscape);
  setKey('UIRequiresFullScreen', '<true/>');
  setKey('UIStatusBarHidden', '<true/>');
  setKey('UIViewControllerBasedStatusBarAppearance', '<false/>');
  setKey('ITSAppUsesNonExemptEncryption', '<false/>');
  // The background-image picker (<input type="file">) offers "Take Photo" on iOS: without these
  // usage strings the app crashes if a player chooses the camera.
  setKey('NSCameraUsageDescription', '<string>Take a photo to use as the background of the court (optional).</string>');
  setKey('NSPhotoLibraryUsageDescription', '<string>Choose a picture to use as the background of the court (optional). It stays on this device.</string>');
  fs.writeFileSync(plistPath, p); changed++;
  log('iOS: landscape only, full screen, status bar hidden, export compliance = no encryption, photo/camera wording');

  const src = path.join(root, 'native-extras/PrivacyInfo.xcprivacy');
  const dst = path.join(root, 'ios/App/App/PrivacyInfo.xcprivacy');
  if (fs.existsSync(src) && !fs.existsSync(dst)) {
    fs.copyFileSync(src, dst);
    log('iOS: PrivacyInfo.xcprivacy copied → in Xcode, drag it into the App group (tick "App" target) once');
  }
} else log('iOS project not found – run `npx cap add ios` first (skipped)');

console.log(changed ? 'Done. Now run: npx cap sync' : 'Nothing patched.');
