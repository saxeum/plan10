import socket, os, base64, json, struct, itertools, sys

SOCK="/run/user/1000/rex/server.sock"

def ws_connect(sock_path, path="/api/control", subprotocol="rex.control.v1"):
    s=socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(sock_path)
    key=base64.b64encode(os.urandom(16)).decode()
    req=(f"GET {path} HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\n"
         f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
         f"Sec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: {subprotocol}\r\n\r\n")
    s.sendall(req.encode())
    # read headers
    buf=b""
    while b"\r\n\r\n" not in buf:
        buf+=s.recv(4096)
    head,_,rest=buf.partition(b"\r\n\r\n")
    status=head.split(b"\r\n")[0].decode()
    if "101" not in status:
        raise SystemExit("handshake failed: "+head.decode(errors="replace"))
    return _WS(s, rest)

class _WS:
    def __init__(self,s,buf=b""):
        self.s=s; self.buf=buf
    def _readn(self,n):
        while len(self.buf)<n:
            d=self.s.recv(65536)
            if not d: raise EOFError("socket closed")
            self.buf+=d
        out,self.buf=self.buf[:n],self.buf[n:]
        return out
    def send(self,obj,opcode=0x1):
        data=json.dumps(obj).encode() if not isinstance(obj,(bytes,bytearray)) else obj
        b1=0x80|opcode
        n=len(data)
        hdr=bytearray([b1])
        if n<126: hdr.append(0x80|n)
        elif n<65536: hdr.append(0x80|126); hdr+=struct.pack(">H",n)
        else: hdr.append(0x80|127); hdr+=struct.pack(">Q",n)
        # client frames must be masked
        mask=os.urandom(4); hdr+=mask
        masked=bytes(data[i]^mask[i%4] for i in range(n))
        self.s.sendall(bytes(hdr)+masked)
    def recv(self):
        while True:
            b1,b2=self._readn(2)
            op=b1&0x0f
            masked=b2&0x80
            n=b2&0x7f
            if n==126: n=struct.unpack(">H",self._readn(2))[0]
            elif n==127: n=struct.unpack(">Q",self._readn(8))[0]
            mk=self._readn(4) if masked else None
            payload=self._readn(n)
            if mk: payload=bytes(payload[i]^mk[i%4] for i in range(n))
            if op==0x9:  # ping -> pong
                self._pong(payload); continue
            if op==0xA: continue  # pong
            if op==0x8: raise EOFError("close frame")
            if op in (0x1,0x2): return payload
            # frag handling omitted (datasets are small here)
    def _pong(self,payload):
        mask=os.urandom(4); n=len(payload)
        self.s.sendall(bytes([0x8A,n])+mask+bytes(payload[i]^mask[i%4] for i in range(n)))

def client():
    ws=ws_connect(SOCK)
    ws.send({"type":"hello","api_revision":24,
             "client":{"kind":"cli","name":"rexplay","platform":"linux","version":"0.0.1"}})
    welcome=json.loads(ws.recv())
    assert welcome.get("type")=="welcome", welcome
    return ws, welcome

def call(ws, method, payload=None, _ids=itertools.count(1)):
    rid=str(next(_ids))
    msg={"type":"request","id":rid,"method":method}
    if payload is not None: msg["payload"]=payload
    ws.send(msg)
    while True:
        m=json.loads(ws.recv())
        if m.get("type")=="response" and m.get("id")==rid:
            return m

if __name__=="__main__":
    ws,w=client()
    print("WELCOME:", json.dumps({k:w[k] for k in w if k!='limits' or True})[:300])
    r=call(ws,"server.status")
    print("server.status:", json.dumps(r.get("payload"),indent=None)[:200])
    r=call(ws,"session.list")
    print("session.list:", json.dumps(r.get("payload")))
