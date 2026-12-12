#!/usr/bin/env python3
"""rex-ctl: reusable stdlib client for the rex server (control + data WS).

Verified against rex server API revision 24.

Wire notes (learned the hard way):
  * client->server WS frames MUST set the mask bit (0x80) in byte 2.
  * the server interleaves {type:event} frames with {type:response} frames and
    may push events *before* the response to the request that caused them.
    So a naive "send then read the next frame" client loses events. This client
    runs a reader thread that demuxes events from responses.
  * every response carries `seq` = the last event already accounted for when the
    request started. Combine a result with events by skipping events with
    seq <= response.seq (see llms.txt "Combining Results With Events").
"""
import socket, os, base64, json, struct, itertools, threading, queue, time

DEFAULT_SOCK = os.environ.get("REX_SERVER", "/run/user/1000/rex/server.sock")
API_REVISION = 24


# ---------------------------------------------------------------- low-level WS
class WS:
    def __init__(self, sock):
        self.s = sock
        self._rk = threading.Lock()

    @classmethod
    def connect(cls, sock_path=DEFAULT_SOCK, path="/api/control",
                subprotocol="rex.control.v1"):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(sock_path)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {path} HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
               f"Sec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: {subprotocol}\r\n\r\n")
        s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = s.recv(4096)
            if not d:
                raise EOFError("closed during handshake")
            buf += d
        head, _, rest = buf.partition(b"\r\n\r\n")
        if b"101" not in head.split(b"\r\n")[0]:
            raise SystemExit("handshake failed: " + head.decode(errors="replace"))
        w = cls(s)
        w._buf = rest
        return w

    def _readn(self, n):
        while len(self._buf) < n:
            d = self.s.recv(65536)
            if not d:
                raise EOFError("socket closed")
            self._buf += d
        out, self._buf = self._buf[:n], self._buf[n:]
        return out

    def send_frame(self, obj, opcode=0x1):
        data = obj if isinstance(obj, (bytes, bytearray)) else json.dumps(obj).encode()
        n = len(data)
        hdr = bytearray([0x80 | opcode])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126); hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127); hdr += struct.pack(">Q", n)
        mask = os.urandom(4)
        hdr += mask
        masked = bytes(data[i] ^ mask[i % 4] for i in range(n))
        with self._rk:
            self.s.sendall(bytes(hdr) + masked)

    def recv_frame(self):
        while True:
            b1, b2 = self._readn(2)
            op, masked, n = b1 & 0x0f, b2 & 0x80, b2 & 0x7f
            if n == 126:
                n = struct.unpack(">H", self._readn(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._readn(8))[0]
            mk = self._readn(4) if masked else None
            payload = self._readn(n)
            if mk:
                payload = bytes(payload[i] ^ mk[i % 4] for i in range(n))
            if op == 0x9:
                self.send_frame(payload, opcode=0xA); continue
            if op == 0xA:
                continue
            if op == 0x8:
                raise EOFError("close frame")
            if op in (0x1, 0x2):
                return payload
            # continuation frames: not needed for our payload sizes

    def settimeout(self, t):
        self.s.settimeout(t)

    def close(self):
        try:
            self.s.close()
        except OSError:
            pass


# ------------------------------------------------------------------ Rex client
class Rex:
    def __init__(self, sock_path=DEFAULT_SOCK, name="rexctl", events=True):
        self.ws = WS.connect(sock_path)
        self.ws.send_frame({"type": "hello", "api_revision": API_REVISION,
                            "client": {"kind": "cli", "name": name,
                                       "platform": "linux", "version": "0.1.0"}})
        self.welcome = json.loads(self.ws.recv_frame())
        assert self.welcome.get("type") == "welcome", self.welcome
        self._ids = itertools.count(1)
        self._resp = {}            # id -> queue of response
        self._pending = {}         # id -> threading.Event
        self._lock = threading.Lock()
        self.events = queue.Queue()   # all {event} frames
        self._stop = False
        self._reader = None
        if events:
            self.start_reader()

    def start_reader(self):
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self):
        while not self._stop:
            try:
                m = json.loads(self.ws.recv_frame())
            except (EOFError, OSError):
                break
            t = m.get("type")
            if t == "event":
                self.events.put(m)
            elif t == "response":
                rid = m.get("id")
                with self._lock:
                    ev = self._pending.pop(rid, None)
                    self._resp[rid] = m
                if ev:
                    ev.set()
        # unblock any waiters
        with self._lock:
            for ev in self._pending.values():
                ev.set()

    def send(self, method, payload=None):
        rid = str(next(self._ids))
        msg = {"type": "request", "id": rid, "method": method}
        if payload is not None:
            msg["payload"] = payload
        ev = threading.Event()
        with self._lock:
            self._pending[rid] = ev
        self.ws.send_frame(msg)
        return rid, ev

    def call(self, method, payload=None, timeout=30):
        """Send a request and block for its response. Returns the response dict.
        Raises RexError on an error response. Events are delivered to self.events
        by the reader thread, not consumed here."""
        rid, ev = self.send(method, payload)
        if not ev.wait(timeout):
            raise TimeoutError(f"no response to {method} ({rid})")
        with self._lock:
            m = self._resp.pop(rid, None)
        if m is None:
            raise EOFError("connection closed before response")
        if "error" in m:
            raise RexError(method, m["error"])
        return m

    def call_payload(self, method, payload=None, timeout=30):
        return self.call(method, payload, timeout).get("payload")

    # ---- events -------------------------------------------------------------
    def next_event(self, timeout=None):
        return self.events.get(timeout=timeout)

    def drain_events(self, seconds=0.0):
        out = []
        end = time.time() + seconds
        while True:
            try:
                out.append(self.events.get(timeout=max(0.0, end - time.time())))
            except queue.Empty:
                break
        return out

    # ---- convenience --------------------------------------------------------
    def bootstrap(self, event_scope="all", preferred_session_id=None):
        p = {"event_scope": event_scope}
        if preferred_session_id:
            p["preferred_session_id"] = preferred_session_id
        return self.call_payload("session.bootstrap", p)

    def attach(self, session_id):
        return self.call_payload("session.attach", {"session_id": session_id})

    def attach_all(self, event_scope="all"):
        return self.call_payload("session.attach_all", {"event_scope": event_scope})

    def sessions(self):
        p = self.call_payload("session.list")
        return p.get("sessions") or []

    def blocks(self, session_id):
        p = self.call_payload("session.list_blocks", {"session_id": session_id})
        return p.get("blocks") or []

    def first_shell_block(self, session_id, flavor="com.superlogical.terminal.shell"):
        for b in self.blocks(session_id):
            if b.get("flavor") == flavor:
                return b["block_id"]
        return None

    def find_session(self, ref):
        """Resolve a session by exact ID, exact label, or unique label prefix."""
        for s in self.sessions():
            if s["session_id"] == ref or s["label"] == ref:
                return s["session_id"]
        cands = [s for s in self.sessions() if s["label"].startswith(ref)]
        if len(cands) == 1:
            return cands[0]["session_id"]
        raise KeyError(f"no unique session for {ref!r}")

    def find_block(self, session_id, ref, flavor=None):
        """Resolve a block by exact ID, label, or (optionally) its flavor."""
        blocks = self.blocks(session_id)
        if flavor is not None:
            blocks = [b for b in blocks if b.get("flavor") == flavor]
        for b in blocks:
            if b.get("block_id") == ref or b.get("label") == ref:
                return b["block_id"]
        cands = [b for b in blocks if (b.get("label") or "").startswith(ref)]
        if len(cands) == 1:
            return cands[0]["block_id"]
        if len(blocks) == 1:
            return blocks[0]["block_id"]
        raise KeyError(f"no unique block for {ref!r} in {session_id}")

    def resize(self, session_id, block_id, columns, rows):
        args = {"columns": int(columns), "rows": int(rows)}
        return self.call_payload("block.method", {
            "session_id": session_id, "block_id": block_id,
            "method": "resize", "args": args})

    def format(self, session_id, block_id, fmt="text", **extra):
        args = {"format": fmt}
        args.update(extra)
        return self.call_payload("block.method", {
            "session_id": session_id, "block_id": block_id,
            "method": "format", "args": args}).get("content", "")

    def write(self, session_id, block_id, data):
        return self.call_payload("block.method", {
            "session_id": session_id, "block_id": block_id,
            "method": "write", "args": {"data": data}})

    def fmt(self, session_id, block_id, content):
        return self.call_payload("block.method", {
            "session_id": session_id, "block_id": block_id,
            "method": "format", "args": {"content": content}})

    def create_session(self, label=None, windows=None):
        p = {}
        if label:
            p["label"] = label
        if windows:
            p["initial_windows"] = windows
        return self.call_payload("session.create", p)

    @staticmethod
    def shell_window(command=None, window_label=None):
        opts = {}
        if command:
            opts["command"] = command if isinstance(command, list) else ["sh", "-c", command]
        w = {"layout": {"block": {"flavor": "com.superlogical.terminal.shell"}}}
        if window_label:
            w["window_label"] = window_label
        if opts:
            w["layout"]["block"]["options"] = opts
        return w

    def close(self):
        self._stop = True
        self.ws.close()


class RexError(Exception):
    def __init__(self, method, error):
        self.method = method
        self.error = error
        super().__init__(f"{method}: {json.dumps(error)}")


if __name__ == "__main__":
    r = Rex(name="rexctl-smoke")
    st = r.call_payload("server.status")
    print("server rev", st["api_revision"], "sessions", st["session_count"])
    print("sessions:", json.dumps(r.sessions()))
    print("welcome client:", r.welcome["client"]["id"][:24])
    r.close()
