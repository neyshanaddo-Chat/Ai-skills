# Online play: relay server setup

Online mode needs one small server that pairs two players by room code and passes their game messages between them.
`pong-relay.mjs` is that server: a single file with **no dependencies**, which needs Node.js 18 or newer.

- **What it does:** creates 4-character rooms, lets one guest join each room, and relays messages between the two players. The host's device runs the game.
- **What it stores:** nothing. No database, no files, no player logs, no IP logging. A room disappears when either player leaves. Rooms also close after 3 hours, or after 15 minutes if nobody joins.
- **Built-in limits:** 16 KB per message, 120 messages per second per player (the game sends about 30), and maximum rooms/connections. Optionally, it only accepts connections from the sites and apps you list.
- **Health check:** `GET /health` → `ok rooms=… connections=…`

## 1. Run it on your VPS (e.g. Hostinger KVM)

```bash
sudo mkdir -p /opt/pong && sudo cp pong-relay.mjs /opt/pong/
node --version          # needs v18+; install Node 22 LTS if missing
PORT=8787 node /opt/pong/pong-relay.mjs     # quick test, then Ctrl+C
```

### Keep it running with systemd

`/etc/systemd/system/pong-relay.service`:
```ini
[Unit]
Description=Pong online relay
After=network.target

[Service]
ExecStart=/usr/bin/node /opt/pong/pong-relay.mjs
Environment=PORT=8787
Environment=HOST=127.0.0.1
Environment=ALLOWED_ORIGINS=https://yourgame.com,https://localhost,capacitor://localhost
Restart=always
DynamicUser=yes
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload && sudo systemctl enable --now pong-relay
sudo systemctl status pong-relay
```

`ALLOWED_ORIGINS` lists who may connect:
- your website (where the web version is hosted)
- `https://localhost`, the Android app (Capacitor)
- `capacitor://localhost`, the iPhone/iPad app (Capacitor)

Leave it empty only for testing.

## 2. Add HTTPS (required)

Browsers and the store apps need a secure `wss://` connection. The simplest option is **Caddy**, which gets and renews the certificate automatically.

1. Point a subdomain at the VPS, e.g. an `A` record `pong.yourdomain.com` → your VPS IP.
2. Install Caddy (see caddyserver.com/docs/install), then edit `/etc/caddy/Caddyfile`:
   ```
   pong.yourdomain.com {
       reverse_proxy 127.0.0.1:8787
   }
   ```
3. Run `sudo systemctl reload caddy`, then open the firewall for ports 80 and 443 (in hPanel → VPS → Firewall, and/or with `ufw allow 80,443/tcp`).
4. Check: `curl https://pong.yourdomain.com/health` should print `ok rooms=0 …`

Already using nginx? Proxy the location with `proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade";`.

## 3. Point the game at it

In the game file, set:
```js
onlineServer: 'wss://pong.yourdomain.com',
```
Or pass `--server wss://pong.yourdomain.com` to `build_app_package.py`. Players can also type an address under **Online → Server**, which is handy for testing.

## 4. Before publishing with online play switched on

- **Privacy:** online play sends the player's chosen name and live game positions through your server. Nothing is stored, but update the privacy policy (the template has an "Online play" section ready).
- **Store forms:**
  - Apple's App Privacy can usually stay **Data Not Collected**, because data that's only processed in real time and not retained doesn't count. Re-read Apple's definitions before you submit.
  - Google's Data safety form treats data sent off the device as "collected" unless it's processed ephemerally. Declare the player name as processed ephemerally, or follow the form's guidance.
  - Both stores' content-rating questionnaires ask whether **users can interact**. With online play, answer **yes**. Players can only meet people they share a code with, and names are limited to 12 letters/numbers.
- **Children:** if you target under-13s, consider leaving online play off in that build. Set `onlineServer: ''` and the Online button explains it isn't available.
- **Running costs:** each match uses roughly 10–20 KB/s per player, so a small VPS handles hundreds of games at once.
