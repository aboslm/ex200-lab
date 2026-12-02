#!/usr/bin/env node
// Local web server for the simulator: serves the page/assets and bridges a
// WebSocket to a real SSH session on the VM. No npm dependencies.
"use strict";

const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { spawn } = require("child_process");

const PORT = 8000;
const ROOT = path.resolve(__dirname, "..", "..");
const ASSETS = path.join(__dirname, "assets");
const KEY = path.join(ROOT, "lab", "vm", "id_ed25519");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
};

function serveFile(res, file) {
  fs.readFile(file, (err, data) => {
    if (err) {
      res.writeHead(404, { "Content-Type": "text/plain" });
      res.end("not found");
      return;
    }
    res.writeHead(200, {
      "Content-Type": MIME[path.extname(file)] || "application/octet-stream",
      "Cache-Control": "no-store",
    });
    res.end(data);
  });
}

const server = http.createServer((req, res) => {
  let url = decodeURIComponent((req.url || "/").split("?")[0]);
  if (url === "/") url = "/EX200-exam-simulator.html";

  let base, rel;
  if (url.startsWith("/assets/")) {
    base = ASSETS;
    rel = url.slice("/assets/".length);
  } else {
    base = ROOT;
    rel = url.slice(1);
  }

  const file = path.resolve(base, rel);
  if (file !== base && !file.startsWith(base + path.sep)) {
    res.writeHead(403);
    res.end("forbidden");
    return;
  }
  serveFile(res, file);
});

function frame(text) {
  const payload = Buffer.from(text, "utf8");
  let head;
  if (payload.length < 126) {
    head = Buffer.from([0x81, payload.length]);
  } else if (payload.length < 65536) {
    head = Buffer.alloc(4);
    head[0] = 0x81;
    head[1] = 126;
    head.writeUInt16BE(payload.length, 2);
  } else {
    head = Buffer.alloc(10);
    head[0] = 0x81;
    head[1] = 127;
    head.writeBigUInt64BE(BigInt(payload.length), 2);
  }
  return Buffer.concat([head, payload]);
}

server.on("upgrade", (req, socket) => {
  if ((req.headers.upgrade || "").toLowerCase() !== "websocket") {
    socket.destroy();
    return;
  }
  const key = req.headers["sec-websocket-key"];
  if (!key) {
    socket.destroy();
    return;
  }
  const accept = crypto
    .createHash("sha1")
    .update(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")
    .digest("base64");

  socket.write(
    "HTTP/1.1 101 Switching Protocols\r\n" +
      "Upgrade: websocket\r\n" +
      "Connection: Upgrade\r\n" +
      `Sec-WebSocket-Accept: ${accept}\r\n\r\n`
  );
  socket.setNoDelay(true);

  const ssh = spawn(
    "ssh",
    [
      "-tt",
      "-i", KEY,
      "-p", "2222",
      "-o", "StrictHostKeyChecking=no",
      "-o", "UserKnownHostsFile=/dev/null",
      "-o", "LogLevel=ERROR",
      "root@127.0.0.1",
    ],
    { env: { ...process.env, TERM: "xterm-256color" } }
  );

  let closed = false;
  const send = (text) => {
    if (closed || socket.destroyed) return;
    try {
      socket.write(frame(text));
    } catch (e) {
      /* ignore */
    }
  };
  const kill = () => {
    try { ssh.kill("SIGHUP"); } catch (e) {}
  };

  ssh.stdout.on("data", (d) => send(d.toString("utf8")));

  let errbuf = "";
  ssh.stderr.on("data", (d) => {
    errbuf += d.toString("utf8");
    const lines = errbuf.split("\n");
    errbuf = lines.pop() || "";
    for (const line of lines) {
      if (/post-quantum|store now|openssh\.com\/pq|Permanently added/i.test(line)) continue;
      send(line + "\r\n");
    }
  });

  ssh.on("exit", () => {
    if (!closed) {
      send("\r\n[ssh session closed]\r\n");
      try { socket.end(); } catch (e) {}
    }
  });

  let buf = Buffer.alloc(0);
  socket.on("data", (chunk) => {
    buf = Buffer.concat([buf, chunk]);
    let offset = 0;
    while (offset + 2 <= buf.length) {
      const b0 = buf[offset];
      const b1 = buf[offset + 1];
      const opcode = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let len = b1 & 0x7f;
      let p = offset + 2;

      if (len === 126) {
        if (p + 2 > buf.length) break;
        len = buf.readUInt16BE(p);
        p += 2;
      } else if (len === 127) {
        if (p + 8 > buf.length) break;
        len = Number(buf.readBigUInt64BE(p));
        p += 8;
      }

      let mask;
      if (masked) {
        if (p + 4 > buf.length) break;
        mask = buf.subarray(p, p + 4);
        p += 4;
      }
      if (p + len > buf.length) break;

      const payload = Buffer.from(buf.subarray(p, p + len));
      if (masked && mask) {
        for (let i = 0; i < payload.length; i++) payload[i] ^= mask[i % 4];
      }

      if (opcode === 0x8) {
        closed = true;
        kill();
        try { socket.end(); } catch (e) {}
        return;
      }
      if (opcode === 0x1 || opcode === 0x2) {
        try { ssh.stdin.write(payload); } catch (e) {}
      }
      offset = p + len;
    }
    buf = buf.subarray(offset);
  });

  socket.on("close", () => { closed = true; kill(); });
  socket.on("error", () => { closed = true; kill(); });
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`simulator: http://127.0.0.1:${PORT}/`);
  console.log(`terminal:  ws://127.0.0.1:${PORT}/ws`);
});
