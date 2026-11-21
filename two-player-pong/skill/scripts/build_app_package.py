#!/usr/bin/env python3
"""
Builds a store-ready Capacitor app package from the Pong template.

Usage:  python3 build_app_package.py <template.html> <out_dir> [--name "Paddle Duel"] [--app-id com.example.paddleduel]

Needs: rsvg-convert (icons), Python Pillow, Playwright + Chrome (store screenshots).
Produces: www/ (game + PWA files), assets/ (icon + splash sources for @capacitor/assets),
store/ (screenshots, feature graphic, Play icon), capacitor.config.json, package.json,
scripts/patch-native.mjs, native-extras/PrivacyInfo.xcprivacy.
Listing text, privacy policy and release guide are written separately (see references/mobile-release.md).
"""
import argparse, json, os, re, shutil, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("template"); ap.add_argument("out")
ap.add_argument("--name", default="Paddle Duel")
ap.add_argument("--app-id", default="com.example.paddleduel")
ap.add_argument("--chrome", default="/usr/bin/google-chrome")
ap.add_argument("--server", default="", help="online relay address, e.g. wss://pong.example.com (empty = online mode shows 'not set up')")
a = ap.parse_args()

NAME, APP_ID, OUT = a.name, a.app_id, a.out
TITLE = NAME.upper()
BG, P1, P2, NET = "#0b0f14", "#4fd1c5", "#f6ad55", "#2a3542"
os.makedirs(OUT, exist_ok=True)
for d in ["www/icons", "assets", "store/screenshots/android-phone", "store/screenshots/iphone-6.9",
          "store/screenshots/ipad-13", "scripts", "native-extras"]:
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
P = lambda *x: os.path.join(OUT, *x)

# ---------------------------------------------------------------- www/index.html
src = open(a.template, encoding="utf-8").read()
slug = re.sub(r"[^a-z0-9]+", "", NAME.lower())
app = src.replace("title: 'PONG',", f"title: '{TITLE}',")
app = app.replace("storageKey: 'pong.settings.v2',", f"storageKey: '{slug}.settings.v1',")
app = app.replace("serviceWorker: false,", "serviceWorker: true, ")
if a.server:
    assert re.match(r"^wss?://[\w.\-:/]+$", a.server), "server must look like wss://host"
    app, n = re.subn(r"onlineServer: '',(\s+// your relay)", lambda m: f"onlineServer: '{a.server}',{m.group(1)}", app)
    assert n == 1
app = app.replace("<title>PONG – 2 Player</title>", f"<title>{NAME}</title>")
app = app.replace("<!--APP-HEAD-->", """<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="192x192" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">""")
app_release = re.sub(r"\n[ \t]*// TEST-HOOK-START.*?// TEST-HOOK-END[^\n]*", "", app, flags=re.S)
assert "window.__pong" not in app_release and "TEST-HOOK" not in app_release
open(P("www", "index.html"), "w", encoding="utf-8").write(app_release)
if shutil.which("node"):                                   # fail fast if stripping broke the game's code
    js = app_release[app_release.index("<script>") + 8:app_release.rindex("</script>")]
    chk = P("..", ".syntax-check.js"); open(chk, "w", encoding="utf-8").write(js)
    r = subprocess.run(["node", "--check", chk], capture_output=True, text=True); os.remove(chk)
    assert r.returncode == 0, "www/index.html has a JavaScript error:\n" + r.stderr
shot_page = P("..", f".{slug}-screenshot.html")           # test copy (keeps __pong) for screenshots
open(shot_page, "w", encoding="utf-8").write(app)

json.dump({
    "name": NAME, "short_name": NAME[:12], "description": "Local two-player paddle game. Works offline.",
    "start_url": ".", "scope": ".", "display": "fullscreen", "orientation": "landscape",
    "background_color": BG, "theme_color": BG,
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]
}, open(P("www", "manifest.webmanifest"), "w"), indent=2)

open(P("www", "sw.js"), "w").write(f"""// Offline cache for the installable web version (not used inside the store apps)
const CACHE = '{slug}-v1';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png', 'icons/apple-touch-icon.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {{
  if (e.request.method !== 'GET') return;
  e.respondWith(caches.match(e.request, {{ ignoreSearch: true }}).then(r => r || fetch(e.request)));
}});
""")

# ---------------------------------------------------------------- artwork (SVG -> PNG)
def motif(cx, cy, s, glow=True):
    """Two paddles, dashed centre line and a ball, centred at (cx,cy), s = scale (1 = fits 1024 icon)."""
    pw, ph, gap = 64 * s, 330 * s, 250 * s
    f = ' filter="url(#g)"' if glow else ""
    dashes = "".join(f'<rect x="{cx-5*s}" y="{cy-420*s+i*84*s}" width="{10*s}" height="{46*s}" rx="{3*s}" fill="{NET}"/>' for i in range(10))
    return f"""{dashes}
  <rect x="{cx-gap-pw}" y="{cy-ph/2-40*s}" width="{pw}" height="{ph}" rx="{10*s}" fill="{P1}"{f}/>
  <rect x="{cx+gap}" y="{cy-ph/2+60*s}" width="{pw}" height="{ph}" rx="{10*s}" fill="{P2}"{f}/>
  <rect x="{cx+40*s}" y="{cy-70*s}" width="{56*s}" height="{56*s}" rx="{8*s}" fill="#ffffff"{f}/>
  <rect x="{cx-40*s}" y="{cy-40*s}" width="{40*s}" height="{40*s}" rx="{6*s}" fill="#ffffff" opacity=".25"/>
  <rect x="{cx-100*s}" y="{cy-12*s}" width="{30*s}" height="{30*s}" rx="{5*s}" fill="#ffffff" opacity=".12"/>"""

DEFS = f"""<defs>
  <filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <radialGradient id="bg" cx="50%" cy="45%" r="75%"><stop offset="0" stop-color="#16202c"/><stop offset="1" stop-color="{BG}"/></radialGradient>
</defs>"""

def svg(w, h, body, bg=True):
    fill = f'<rect width="{w}" height="{h}" fill="url(#bg)"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{fill}{body}</svg>'

def render(svg_text, out_png, w=None, h=None):
    tmp = out_png + ".svg"
    open(tmp, "w").write(svg_text)
    cmd = ["rsvg-convert", tmp, "-o", out_png] + (["-w", str(w)] if w else []) + (["-h", str(h)] if h else [])
    subprocess.run(cmd, check=True); os.remove(tmp)

def text(x, y, size, t, fill="#ffffff", anchor="middle", weight="bold", spacing=0.12):
    return (f'<text x="{x}" y="{y}" font-family="DejaVu Sans Mono, monospace" font-weight="{weight}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{size*spacing}">{t}</text>')

icon_full = svg(1024, 1024, motif(512, 512, 1.0))
render(icon_full, P("assets", "icon-only.png"))                         # iOS + Android legacy (no transparency)
render(svg(1024, 1024, motif(512, 512, 0.62), bg=False), P("assets", "icon-foreground.png"))   # Android adaptive (safe zone)
render(svg(1024, 1024, ""), P("assets", "icon-background.png"))
splash_body = motif(1366, 1250, 0.9) + text(1366, 1800, 150, TITLE)
render(svg(2732, 2732, splash_body), P("assets", "splash.png"))
render(svg(2732, 2732, splash_body), P("assets", "splash-dark.png"))
render(icon_full, P("www", "icons", "icon-512.png"), 512, 512)
render(icon_full, P("www", "icons", "icon-192.png"), 192, 192)
render(icon_full, P("www", "icons", "apple-touch-icon.png"), 180, 180)
render(svg(1024, 1024, motif(512, 512, 0.72)), P("www", "icons", "maskable-512.png"), 512, 512)
render(icon_full, P("store", "play-icon-512.png"), 512, 512)
fg_body = (f'<rect x="70" y="120" width="30" height="170" rx="6" fill="{P1}" filter="url(#g)"/>'
           f'<rect x="924" y="210" width="30" height="170" rx="6" fill="{P2}" filter="url(#g)"/>'
           f'<rect x="800" y="150" width="26" height="26" rx="5" fill="#ffffff" filter="url(#g)"/>'
           f'<rect x="760" y="166" width="18" height="18" rx="4" fill="#ffffff" opacity=".25"/>'
           f'<rect x="724" y="180" width="13" height="13" rx="3" fill="#ffffff" opacity=".12"/>'
           + text(512, 265, 72, TITLE)
           + text(512, 325, 24, "2-PLAYER · ONE SCREEN · OFFLINE", fill="#9fb0c0", weight="normal", spacing=0.08))
fg = svg(1024, 500, fg_body)
render(fg, P("store", "play-feature-graphic-1024x500.png"))

# strip alpha where stores forbid it (App Store icon, Play icon)
from PIL import Image
for f in [P("assets", "icon-only.png"), P("store", "play-icon-512.png")]:
    Image.open(f).convert("RGB").save(f)

# ---------------------------------------------------------------- store screenshots
from playwright.sync_api import sync_playwright
DEVICES = {  # folder: (css width, css height, scale) -> exact store pixel sizes
    "android-phone": (960, 540, 2),     # 1920x1080
    "iphone-6.9": (1434, 660, 2),       # 2868x1320
    "ipad-13": (1376, 1032, 2),         # 2752x2064
}
SCENES = [
    ("01-rally", "neon", "rally"), ("02-menu", "neon", "menu"), ("03-colours", "neon", "picker"),
    ("04-themes", "sunset", "settings"), ("05-retro", "retro", "rally"), ("06-achievements", "ocean", "stats"),
]
url = "file://" + os.path.abspath(shot_page)
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path=a.chrome, args=["--no-sandbox"])
    for folder, (w, h, sc) in DEVICES.items():
        for fname, theme, scene in SCENES:
            pg = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=sc, has_touch=True,
                                is_mobile=True, reduced_motion="reduce").new_page()
            pg.goto(url); pg.wait_for_timeout(150)
            if theme != "neon":
                pg.evaluate(f"""()=>{{document.getElementById('gearBtn').click();
                    document.querySelector('.tabs button[data-tab=colours]').click();
                    document.querySelector('#themeList button[data-theme={theme}]').click();
                    document.getElementById('closeSettings').click();}}""")
            if scene == "rally":
                pg.evaluate("""()=>{const g=__pong; g.prefs.coloursChosen=true; g.prefs.match={mode:'first',n:7}; g.newGame();
                    for(let i=0;i<120&&g.state!=='play';i++) g.update(1/60);
                    g.p1.score=4; g.p2.score=3; g.p1.y=210; g.p2.y=300;
                    g.ball.x=520; g.ball.y=250; g.ball.vx=-560; g.ball.vy=-240; g.ball.speed=610; g.ball.trail=[];
                    for(let i=0;i<14;i++){ g.update(1/60); g.p1.y=210; g.p2.y=300; } }""")
            elif scene == "picker":
                pg.evaluate("()=>{ document.querySelector('#pointsRow button[data-n=\"10\"]').click(); }")
                pg.tap("#playBtn")
            elif scene == "stats":
                pg.evaluate("""()=>{const g=__pong; Object.assign(g.stats,{played:12,longestRally:37,topSpeed:1100,powerups:6,
                    wins:{'ALEX':7,'SAM':5},ach:{first_match:1,ten_matches:1,rally20:1,shutout:1,beat_easy:1,beat_normal:1,collector:1},
                    matches:[{d:Date.now(),a:'ALEX',b:'SAM',s:[7,5],m:'local'},{d:Date.now(),a:'ALEX',b:'COMPUTER',s:[3,1],m:'cpu'}]});
                    document.getElementById('gearBtn').click(); document.querySelector('.tabs button[data-tab=stats]').click();}""")
            elif scene == "settings":
                pg.evaluate("""()=>{document.getElementById('gearBtn').click();
                    document.querySelector('.tabs button[data-tab=colours]').click();}""")
            pg.wait_for_timeout(120)
            pg.screenshot(path=P("store", "screenshots", folder, fname + ".png"))
            pg.context.close()
    br.close()
os.remove(shot_page)

# ---------------------------------------------------------------- Capacitor config + package.json
json.dump({
    "appId": APP_ID, "appName": NAME, "webDir": "www",
    "backgroundColor": BG,
    "ios": {"contentInset": "never", "backgroundColor": BG},
    "android": {"backgroundColor": BG},
    "plugins": {"SplashScreen": {"launchShowDuration": 700, "launchAutoHide": True,
                                 "backgroundColor": BG, "showSpinner": False}}
}, open(P("capacitor.config.json"), "w"), indent=2)

json.dump({
    "name": slug, "version": "1.0.0", "private": True,
    "description": f"{NAME} – local two-player paddle game (Capacitor app)",
    "scripts": {
        "add:android": "cap add android", "add:ios": "cap add ios",
        "patch": "node scripts/patch-native.mjs",
        "icons": f"capacitor-assets generate --iconBackgroundColor \"{BG}\" --iconBackgroundColorDark \"{BG}\" --splashBackgroundColor \"{BG}\" --splashBackgroundColorDark \"{BG}\"",
        "sync": "cap sync", "open:android": "cap open android", "open:ios": "cap open ios"
    },
    "dependencies": {"@capacitor/core": "^8.5.0", "@capacitor/android": "^8.5.0", "@capacitor/ios": "^8.5.0",
                     "@capacitor/haptics": "^8.0.0", "@capacitor/splash-screen": "^8.0.0"},
    "devDependencies": {"@capacitor/cli": "^8.5.0", "@capacitor/assets": "^3.0.5"},
    "engines": {"node": ">=22"}
}, open(P("package.json"), "w"), indent=2)
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, "..", "assets", "app", "patch-native.mjs"), P("scripts", "patch-native.mjs"))
shutil.copy(os.path.join(here, "..", "assets", "app", "PrivacyInfo.xcprivacy"), P("native-extras", "PrivacyInfo.xcprivacy"))
docs = os.path.join(here, "..", "assets", "app", "docs")
for fn, dst in [("listing.md", "store"), ("privacy-policy.html", "store"), ("RELEASE-GUIDE.md", ""), ("README.md", "")]:
    shutil.copy(os.path.join(docs, fn), P(dst, fn) if dst else P(fn))
os.makedirs(P("server"), exist_ok=True)
for fn in ["pong-relay.mjs", "README.md"]:
    shutil.copy(os.path.join(here, "..", "server", fn), P("server", fn))
print("built", OUT)
