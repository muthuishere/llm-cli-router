#!/usr/bin/env python3
"""Checks a built llm-cli-router against SPEC.md using a fake provider. Usage: acceptance.py ./llm-cli-router"""
import http.client, http.server, json, os, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
BIN = os.path.abspath(sys.argv[1]); CALLER, UPKEY = "caller-test-key", "provider-test-key"
seen = []; lock = threading.Lock(); fails = 0
TOOL = {"id": "c1", "object": "chat.completion", "choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "get_weather", "arguments": "{\"city\":\"Chennai\"}"}}]}}]}
PARTS = [b'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"p%d"}}]}}]}\n\n' % i for i in range(5)] + [b"data: [DONE]\n\n"]
class Fake(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, code, data, kind="application/json"):
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self): self.send(200, json.dumps({"data": [{"id": "models/alpha"}, {"id": "beta"}]}).encode())
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        with lock: seen.append((self.path, dict(self.headers), body))
        if b'"limited"' in body: return self.send(429, b'{"error":{"message":"slow down"}}')
        if b'"stream":true' in body:
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for p in PARTS: self.wfile.write(b"%x\r\n%s\r\n" % (len(p), p)); self.wfile.flush(); time.sleep(.2)
            self.wfile.write(b"0\r\n\r\n"); return
        self.send(200, json.dumps(TOOL).encode())
class Server(http.server.ThreadingHTTPServer): request_queue_size = 512; daemon_threads = True
fake = Server(("127.0.0.1", 0), Fake); threading.Thread(target=fake.serve_forever, daemon=True).start()
def check(name, ok, note=""):
    global fails; fails += not ok; print("PASS" if ok else "FAIL", name, note if not ok else "")
def free():
    import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
PORT = free(); tmp = tempfile.mkdtemp(); cfg = os.path.join(tmp, "router.json"); up = "http://127.0.0.1:%d/v1" % fake.server_port
base = {"port": PORT, "providers": [{"name": "fake", "base_url": up + "/", "api_key_env": "FAKE_KEY"}, {"name": "openrouter", "base_url": up, "models": ["x/y"]}, {"name": "nokey", "base_url": up, "api_key_env": "MISSING_KEY"}, {"name": "down", "base_url": "http://127.0.0.1:%d/v1" % free(), "models": ["m"]}, {"name": "local", "base_url": up, "models": ["grok-4.7", "only-local"]}, {"name": "second", "base_url": up, "models": ["grok-4.7"]}]}
def config(d): open(cfg, "w").write(json.dumps(d))
config(base); ENV = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "LLM_CLI_ROUTER_API_KEY": CALLER, "FAKE_KEY": UPKEY}
def start_fails(env, d=None):
    if d is not None: config(d)
    r = subprocess.run([BIN, cfg], env=env, capture_output=True, text=True, timeout=20); config(base); return r.returncode, r.stderr
def call(method, path, body=None, key=CALLER, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30); h = dict(headers or {})
    if key: h["Authorization"] = "Bearer " + key
    c.request(method, path, body, h); r = c.getresponse(); return r.status, dict(r.getheaders()), r.read()
rc, err = start_fails({k: v for k, v in ENV.items() if k != "LLM_CLI_ROUTER_API_KEY"}); check("R6 refuses to start without a caller key", rc == 2 and "LLM_CLI_ROUTER_API_KEY" in err, err)
rc, err = start_fails(ENV, {"port": PORT, "providers": [base["providers"][2]]}); check("R6 refuses to start without a provider", rc == 2, err)
logs = open(os.path.join(tmp, "log"), "w+"); proc = subprocess.Popen([BIN, cfg], env=ENV, stdout=logs, stderr=logs)
try:
    for _ in range(100):
        try: call("GET", "/healthz", key=None); break
        except OSError: time.sleep(.05)
    st, h, page = call("GET", "/", key=None); check("page shows how to connect", st == 200 and b"base_url" in page and b"tools=[" in page and "text/html" in h.get("Content-Type", ""), (st, h))
    check("R4 page holds no keys", CALLER.encode() not in page and UPKEY.encode() not in page)
    st, h, b = call("GET", "/v1/models"); ids = [m["id"] for m in json.loads(b)["data"]]; check("models are listed as provider/model", ids == ["fake/alpha", "fake/beta", "openrouter/x/y", "down/m", "local/grok-4.7", "local/only-local", "second/grok-4.7"], ids)
    check("/api/v1 alias", call("GET", "/api/v1/models")[2] == b)
    st, h, b = call("GET", "/v1/providers", key=None); check("R5 401 /v1/providers", st == 401, st)
    st, h, b = call("GET", "/v1/providers"); prov = {p["id"]: p for p in json.loads(b)["data"]}
    check("providers list ready and skipped", st == 200 and prov["fake"]["available"] is True and prov["nokey"]["available"] is False and prov["local"]["available"] is True and prov["local"]["model_count"] == 2 and set(prov) == {"fake", "openrouter", "nokey", "down", "local", "second"}, prov)
    check("/api/v1/providers alias", call("GET", "/api/v1/providers")[2] == b)
    check("R4 providers hold no keys", CALLER.encode() not in b and UPKEY.encode() not in b)
    st, h, b = call("GET", "/v1/models/providers"); groups = {g["model"]: [x["id"] for x in g["providers"]] for g in json.loads(b)["data"]}
    check("model lists every provider that offers it", st == 200 and groups.get("grok-4.7") == ["local/grok-4.7", "second/grok-4.7"] and groups.get("alpha") == ["fake/alpha"], groups)
    check("/api/v1/models/providers alias", call("GET", "/api/v1/models/providers")[2] == b)
    st, h, b = call("GET", "/v1/models/local/grok-4.7/endpoints"); ep = json.loads(b)["data"]
    check("OpenRouter-shaped endpoints for provider/model", st == 200 and ep["id"] == "local/grok-4.7" and ep["name"] == "grok-4.7" and ep["endpoints"] == [{"provider_name": "local", "tag": "local", "model_id": "local/grok-4.7", "status": 0}], ep)
    st, h, b = call("GET", "/v1/models/nokey/gpt/endpoints"); check("endpoints 404 for a skipped provider", st == 404 and "error" in json.loads(b), (st, b))
    st, h, b = call("GET", "/v1/models/nope/gpt/endpoints"); check("endpoints 404 for an unknown provider", st == 404, st)
    for m, p in (("GET", "/v1/models"), ("POST", "/v1/chat/completions")):
        for k in (None, "wrong", CALLER + "x"):
            st, h, b = call(m, p, None if m == "GET" else b'{"model":"fake/alpha"}', k); check("R5 401 %s %s" % (p, k), st == 401 and json.loads(b)["error"]["code"] == "invalid_api_key", (st, b))
    check("nothing reached the provider without a key", not seen)
    raw = b'{ "tools":[{"type":"function","function":{"name":"get_weather","parameters":{"type":"object","properties":{"model":{"type":"string"}}}}}], "model" : "fake/alpha" ,"temperature":1.50,"future_option":{"a":[1,null]},"messages":[{"role":"user","content":"\xe0\xae\xb5\xe0\xae\xa3 \\u00e9 $x"}],"tool_choice":"auto"}'
    st, h, b = call("POST", "/v1/chat/completions", raw, headers={"HTTP-Referer": "https://app.test"}); path, uh, ub = seen[-1]
    check("R1 body is byte-exact apart from the model", ub == raw.replace(b'"fake/alpha"', b'"alpha"'), ub)
    check("R2 tool call reply unchanged", st == 200 and b == json.dumps(TOOL).encode(), (st, b))
    check("R4 provider gets its own key only", uh.get("Authorization") == "Bearer " + UPKEY and CALLER not in str(uh), "headers differ")
    check("app headers forwarded", uh.get("HTTP-Referer") == "https://app.test" or uh.get("Http-Referer") == "https://app.test", list(uh))
    call("POST", "/v1/chat/completions", b'{"model":"meta/llama"}'); check("R3 unknown prefix goes to openrouter with its full name", seen[-1][2] == b'{"model":"meta/llama"}' and "Authorization" not in seen[-1][1])
    st, h, b = call("POST", "/v1/chat/completions", b'{"model":"local/grok-4.7"}'); path, uh, ub = seen[-1]
    check("provider without a key gets no Authorization", st == 200 and "Authorization" not in uh and ub == b'{"model":"grok-4.7"}', (st, uh, ub))
    for p in ("embeddings", "responses"): call("POST", "/v1/" + p, b'{"model":"fake/alpha"}'); check("forwards /" + p, seen[-1][0] == "/v1/" + p, seen[-1][0])
    st, h, b = call("POST", "/v1/chat/completions", b'{"model":"fake/alpha","x":"limited"}'); check("R2 provider errors pass through", st == 429 and b == b'{"error":{"message":"slow down"}}', (st, b))
    for body, want in ((b"{", 400), (b"{}", 400), (b'{"model":1}', 400), (b'{"model":"plain"}', 404)):
        st, h, b = call("POST", "/v1/chat/completions", body); check("R5 %d for %s" % (want, body.decode()), st == want and "message" in json.loads(b)["error"], (st, b))
    st, h, b = call("GET", "/nope"); check("R5 404 path", st == 404 and "error" in json.loads(b), (st, b))
    st, h, b = call("POST", "/v1/chat/completions", b'{"model":"down/m"}'); check("unreachable provider answers 502/503/504", st in (502, 503, 504), (st, b)); print("     unreachable provider:", st, b[:200])
    def stream(_=0):
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30); t = time.time(); c.request("POST", "/v1/chat/completions", b'{"model":"fake/alpha","stream":true}', {"Authorization": "Bearer " + CALLER}); r = c.getresponse(); first = r.read1(4096); a = time.time() - t; rest = r.read(); return r.status, first + rest, a, time.time() - t
    st, b, a, z = stream(); check("R2 stream arrives piece by piece", st == 200 and b == b"".join(PARTS) and a < .25 and z > .9, (st, a, z, b)); print("     first piece %.0f ms, whole stream %.0f ms" % (a * 1e3, z * 1e3))
    def pieces(port, path, key):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=30); t = time.time(); c.request("POST", path, b'{"model":"fake/alpha","stream":true}', {"Authorization": "Bearer " + key}); r = c.getresponse(); out = []
        while r.read1(4096): out.append(round((time.time() - t) * 1e3))
        return out
    print("     piece times ms, direct:", pieces(fake.server_port, "/v1/chat/completions", "x")); print("     piece times ms, gateway:", pieces(PORT, "/v1/chat/completions", CALLER))
    with ThreadPoolExecutor(200) as ex: rs = list(ex.map(stream, range(200)))
    check("200 streams at once, all complete", all(r[0] == 200 and r[1] == b"".join(PARTS) for r in rs), [r[0] for r in rs if r[0] != 200][:5]); print("     slowest %.0f ms" % (max(r[3] for r in rs) * 1e3))
    big = b'{"model":"fake/alpha","image":"' + b"A" * 20_000_000 + b'"}'; st, h, b = call("POST", "/v1/chat/completions", big); check("R8 20 MB body", st == 200 and len(seen[-1][2]) == len(big) - 5, st)
    lsof = subprocess.run(["lsof", "-nP", "-a", "-p", str(proc.pid), "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True).stdout; check("R7 listens on this machine only", "127.0.0.1:%d" % PORT in lsof and "*:" not in lsof, lsof)
    logs.flush(); logs.seek(0); text = logs.read(); check("R4 no keys in the log", CALLER not in text and UPKEY not in text); check("R6 provider without a key is skipped", "nokey: skipped" in text, text)
    check("still running", proc.poll() is None); print("     memory MB:", int(subprocess.run(["ps", "-o", "rss=", "-p", str(proc.pid)], capture_output=True, text=True).stdout) // 1024)
finally: proc.kill()
print("FAILED %d" % fails if fails else "ALL PASSED"); sys.exit(bool(fails))
