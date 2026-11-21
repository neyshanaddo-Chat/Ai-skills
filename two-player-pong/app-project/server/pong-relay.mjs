#!/usr/bin/env node
// Pong online relay server – zero dependencies (Node.js 18+).
//
// Pairs two players with a 4-character room code and passes their game messages between them.
// It stores nothing on disk, keeps no logs of players or IP addresses, and forgets a room as soon as it ends.
// The host's browser/app runs the game; this server only relays.
//
//   PORT=8787 ALLOWED_ORIGINS="https://yourgame.com,https://localhost,capacitor://localhost" node pong-relay.mjs
//
// Put it behind HTTPS (e.g. Caddy or nginx) so the game can connect with wss://  – see server/README.md.
import http from 'node:http';
import crypto from 'node:crypto';

const PORT = Number(process.env.PORT) || 8787;
const HOST = process.env.HOST || '0.0.0.0';
const ORIGINS = (process.env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
const MAX_ROOMS = Number(process.env.MAX_ROOMS) || 1000;
const MAX_CONNS = Number(process.env.MAX_CONNS) || 3000;
const ROOM_TTL_MS = 3 * 60 * 60 * 1000;          // rooms close after 3 hours regardless
const WAIT_TTL_MS = 15 * 60 * 1000;              // a host waiting alone gives up after 15 minutes
const MAX_MSG = 16 * 1024;                       // bytes per message
const MAX_MSGS_PER_SEC = 120;
const CODE_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';   // no 0/O, 1/I

const rooms = new Map();                         // code -> { host, guest, created }
const conns = new Set();

const server = http.createServer((req, res) => {
  if (req.url === '/health') {
    res.writeHead(200, { 'content-type': 'text/plain', 'cache-control': 'no-store' });
    res.end(`ok rooms=${rooms.size} connections=${conns.size}\n`);
  } else { res.writeHead(404); res.end(); }
});

server.on('upgrade', (req, socket) => {
  const key = req.headers['sec-websocket-key'];
  const bad = code => { socket.write(`HTTP/1.1 ${code}\r\nConnection: close\r\n\r\n`); socket.destroy(); };
  if (!key || (req.headers.upgrade || '').toLowerCase() !== 'websocket') return bad('400 Bad Request');
  if (ORIGINS.length && !ORIGINS.includes(req.headers.origin)) return bad('403 Forbidden');
  if (conns.size >= MAX_CONNS) return bad('503 Service Unavailable');
  const accept = crypto.createHash('sha1').update(key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
  socket.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n' +
               `Sec-WebSocket-Accept: ${accept}\r\n\r\n`);
  socket.setNoDelay(true);
  conns.add(new Conn(socket));
});

class Conn {
  constructor(s) {
    this.s = s; this.buf = Buffer.alloc(0); this.frag = null;
    this.room = null; this.role = null; this.alive = true;
    this.win = Date.now(); this.count = 0;
    s.on('data', d => this.onData(d));
    s.on('close', () => this.onClose());
    s.on('error', () => {});
  }
  onData(d) {
    this.buf = this.buf.length ? Buffer.concat([this.buf, d]) : d;
    if (this.buf.length > 4 * MAX_MSG) return this.kill();
    for (;;) {
      const f = parseFrame(this.buf);
      if (!f) break;
      if (f.err) return this.kill();
      this.buf = this.buf.subarray(f.len);
      this.onFrame(f);
      if (this.s.destroyed) return;
    }
  }
  onFrame(f) {
    this.alive = true;
    if (f.op === 8) { this.raw(8, Buffer.alloc(0)); this.s.end(); return; }   // close
    if (f.op === 9) { this.raw(10, f.payload); return; }                    // ping → pong
    if (f.op === 10) return;                                                // pong
    if (f.op === 1 || f.op === 2) this.frag = [];
    else if (f.op !== 0 || !this.frag) return this.kill();
    this.frag.push(f.payload);
    const size = this.frag.reduce((n, b) => n + b.length, 0);
    if (size > MAX_MSG) return this.kill();
    if (!f.fin) return;
    const text = Buffer.concat(this.frag).toString('utf8'); this.frag = null;
    const now = Date.now();
    if (now - this.win >= 1000) { this.win = now; this.count = 0; }
    if (++this.count > MAX_MSGS_PER_SEC) return;                            // drop floods
    let m; try { m = JSON.parse(text); } catch (e) { return; }
    if (m && typeof m === 'object') handle(this, m);
  }
  send(obj) { this.raw(1, Buffer.from(JSON.stringify(obj))); }
  raw(op, payload) {
    if (this.s.destroyed || !this.s.writable) return;
    const n = payload.length; let h;
    if (n < 126) h = Buffer.from([0x80 | op, n]);
    else if (n < 65536) { h = Buffer.alloc(4); h[0] = 0x80 | op; h[1] = 126; h.writeUInt16BE(n, 2); }
    else { h = Buffer.alloc(10); h[0] = 0x80 | op; h[1] = 127; h.writeBigUInt64BE(BigInt(n), 2); }
    this.s.write(Buffer.concat([h, payload]));
  }
  kill() { try { this.s.destroy(); } catch (e) { /* */ } }
  onClose() { conns.delete(this); leave(this); }
}

function parseFrame(b) {
  if (b.length < 2) return null;
  const fin = (b[0] & 0x80) !== 0, op = b[0] & 0x0f, masked = (b[1] & 0x80) !== 0;
  if (!masked) return { err: true };                                        // clients must mask (RFC 6455)
  let len = b[1] & 0x7f, off = 2;
  if (len === 126) { if (b.length < 4) return null; len = b.readUInt16BE(2); off = 4; }
  else if (len === 127) {
    if (b.length < 10) return null;
    const big = b.readBigUInt64BE(2);
    if (big > BigInt(MAX_MSG)) return { err: true };
    len = Number(big); off = 10;
  }
  if (len > MAX_MSG) return { err: true };
  if (b.length < off + 4 + len) return null;
  const mask = b.subarray(off, off + 4), p = Buffer.from(b.subarray(off + 4, off + 4 + len));
  for (let i = 0; i < p.length; i++) p[i] ^= mask[i & 3];
  return { fin, op, payload: p, len: off + 4 + len };
}

function newCode() {
  let c;
  do { c = Array.from({ length: 4 }, () => CODE_CHARS[crypto.randomInt(CODE_CHARS.length)]).join(''); } while (rooms.has(c));
  return c;
}

function handle(c, m) {
  if (m.t === 'create') {
    if (c.room) return;
    if (rooms.size >= MAX_ROOMS) return c.send({ t: 'error', e: 'busy' });
    const code = newCode();
    rooms.set(code, { host: c, guest: null, created: Date.now() });
    c.room = code; c.role = 'host';
    c.send({ t: 'created', code });
  } else if (m.t === 'join') {
    if (c.room) return;
    const code = String(m.code || '').toUpperCase().slice(0, 8);
    const r = rooms.get(code);
    if (!r) return c.send({ t: 'error', e: 'nosuchroom' });
    if (r.guest) return c.send({ t: 'error', e: 'full' });
    r.guest = c; c.room = code; c.role = 'guest';
    c.send({ t: 'joined', code });
    r.host.send({ t: 'peer-joined' });
  } else if (m.t === 'relay') {
    const r = rooms.get(c.room);
    if (!r) return;
    const other = c.role === 'host' ? r.guest : r.host;
    if (other) other.send({ t: 'relay', d: m.d });
  }
}

function leave(c) {
  const r = c.room && rooms.get(c.room);
  if (!r) return;
  const other = c.role === 'host' ? r.guest : r.host;
  rooms.delete(c.room);                        // a room never outlives either player
  if (other) { other.room = null; other.role = null; other.send({ t: 'peer-left' }); }
  c.room = null;
}

// keep-alive pings, drop dead connections and expired rooms
setInterval(() => {
  for (const c of conns) {
    if (!c.alive) { c.kill(); continue; }
    c.alive = false; c.raw(9, Buffer.alloc(0));
  }
  const now = Date.now();
  for (const [code, r] of rooms) {
    if (now - r.created > ROOM_TTL_MS || (!r.guest && now - r.created > WAIT_TTL_MS)) {
      rooms.delete(code); r.host.kill(); if (r.guest) r.guest.kill();
    }
  }
}, 30000).unref();

server.listen(PORT, HOST, () => console.log(`Pong relay listening on ${HOST}:${PORT}` + (ORIGINS.length ? ` (origins: ${ORIGINS.join(', ')})` : ' (any origin)')));
const stop = () => { console.log('Shutting down'); for (const c of conns) c.kill(); server.close(() => process.exit(0)); setTimeout(() => process.exit(0), 2000).unref(); };
process.on('SIGTERM', stop); process.on('SIGINT', stop);
