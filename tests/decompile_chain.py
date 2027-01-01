#!/usr/bin/env python3
"""End-to-end: blood-router -> each direct CLI client (--serve) -> a fake upstream.

Checks that a provider/model request reaches the client, that the client strips the
provider prefix and sends the bare model upstream, that the client's own credential is
used, and that its answer comes back through the router.

Usage: decompile_chain.py ./blood-router [DIR_WITH_claudefinder_devinfinder_opencodefinder_grokfinder]
"""
import http.client, http.server, json, os, socket, subprocess, sys, tempfile, threading, time

BIN = os.path.abspath(sys.argv[1])
DECOMPILE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.expanduser("~/muthu/deemwarworkspace/decompile")
CLIENTS = {
    "claude": ("claudefinder/claude-direct-client.mjs", "claude-sonnet-5-5", "claude-test-key", "x-api-key"),
    "devin": ("devinfinder/devin-direct-client.mjs", "gpt-6-sol-medium", "devin-test-key", None),
    "opencode": ("opencodefinder/opencode-direct-client.mjs", "alpha", "opencode-test-key", "authorization"),
    "grok": ("grokfinder/grok-direct-client.mjs", "grok-4.7", "grok-test-key", "authorization"),
}
CALLER = "caller-test-key"
seen = []
lock = threading.Lock()
fails = 0


def check(name, ok, note=""):
    global fails
    fails += not ok
    print("PASS" if ok else "FAIL", name, note if not ok else "")


def free():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def ok_msg(content):
    return json.dumps({"id": "x", "object": "chat.completion", "created": 1, "model": "m",
                       "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                       "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4}}).encode()


class Fake(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def reply(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n)
        with lock:
            seen.append((self.path, dict(self.headers), raw))
        p = self.path
        if p.endswith("/chat/completions"):
            return self.reply(200, ok_msg("ok"))
        if p.endswith("/v1/messages"):
            body = {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-sonnet-5-5",
                    "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn", "stop_sequence": None,
                    "usage": {"input_tokens": 3, "output_tokens": 1}}
            return self.reply(200, json.dumps(body).encode())
        if p.endswith("/v1/responses"):
            body = {"id": "resp_1", "object": "response", "model": "grok-4.7", "status": "completed",
                    "output": [{"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "ok"}]}],
                    "usage": {"input_tokens": 3, "output_tokens": 1}}
            return self.reply(200, json.dumps(body).encode())
        if "GetChatMessage" in p:
            # Connect stream: one protobuf delta (field 3 = "ok") then an end-of-stream JSON envelope.
            payload = b"\x1a\x02ok"
            end = b"{}"
            data = b"\x00" + len(payload).to_bytes(4, "big") + payload + b"\x02" + len(end).to_bytes(4, "big") + end
            return self.reply(200, data, "application/connect+proto")
        self.reply(404, b'{"error":"no such fake path"}')


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64
    daemon_threads = True


def wait_http(port, path, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            c.request("GET", path)
            r = c.getresponse()
            r.read()
            if r.status == 200:
                return True
        except OSError:
            time.sleep(0.1)
    return False


def router_call(port, model, timeout=30):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "hi"}]})
    c.request("POST", "/v1/chat/completions", body, {"Authorization": "Bearer " + CALLER, "Content-Type": "application/json"})
    r = c.getresponse()
    return r.status, r.read()


fake = Server(("127.0.0.1", 0), Fake)
threading.Thread(target=fake.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp()
fake_url = "http://127.0.0.1:%d" % fake.server_port
procs = []
router_port = free()
try:
    providers = []
    client_ports = {}
    for name, (rel, model, key, _hdr) in CLIENTS.items():
        cport = free()
        client_ports[name] = cport
        env = {"HOME": tmp, "PATH": os.environ["PATH"]}
        if name == "claude":
            env.update({"CLAUDE_CONFIG_DIR": os.path.join(tmp, "claude"), "ANTHROPIC_API_KEY": key,
                        "ANTHROPIC_BASE_URL": fake_url, "CLAUDE_DIRECT_SESSION_DIR": os.path.join(tmp, "claude-sessions")})
        elif name == "opencode":
            env.update({"OPENCODE_GO_API_KEY": key, "OPENCODE_GO_BASE_URL": fake_url + "/v1",
                        "OPENCODE_GO_SESSION_DIR": os.path.join(tmp, "opencode-sessions")})
        elif name == "grok":
            env.update({"GROK_ACCESS_TOKEN": key, "GROK_HOME": os.path.join(tmp, "grok"),
                        "GROK_CLI_CHAT_PROXY_BASE_URL": fake_url + "/v1",
                        "GROK_DIRECT_SESSION_DIR": os.path.join(tmp, "grok-sessions")})
        elif name == "devin":
            env.update({"WINDSURF_API_KEY": key, "WINDSURF_API_SERVER_URL": fake_url,
                        "DEVIN_DIRECT_SESSION_DIR": os.path.join(tmp, "devin-sessions")})
        # devin's --serve needs an explicit --model until its defaultModel shadowing bug is fixed.
        args = ["node", os.path.join(DECOMPILE, rel)]
        if name == "devin":
            args += ["--model", model]
        args += ["--serve", str(cport)]
        p = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        procs.append(p)
        check(name + " client --serve is up", wait_http(cport, "/v1/models"), "see process log")
        providers.append({"name": name, "base_url": "http://127.0.0.1:%d/v1" % cport, "models": [model]})
    cfg = os.path.join(tmp, "router.json")
    json.dump({"port": router_port, "api_key_env": "ROUTER_TEST_KEY", "providers": providers}, open(cfg, "w"))
    renv = {"HOME": tmp, "PATH": os.environ["PATH"], "ROUTER_TEST_KEY": CALLER}
    rp = subprocess.Popen([BIN, cfg], env=renv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    procs.append(rp)
    check("blood-router is up with the four clients", wait_http(router_port, "/healthz"), "see router log")
    for name, (_rel, model, key, hdr) in CLIENTS.items():
        before = len(seen)
        st, body = router_call(router_port, name + "/" + model)
        try:
            j = json.loads(body)
            text = (j.get("choices") or [{}])[0].get("message", {}).get("content")
            err = j.get("error")
        except ValueError:
            text, err = None, body[:200]
        check(name + ": " + name + "/" + model + " answers through the router", st == 200 and text == "ok", (st, err, body[:300]))
        reqs = seen[before:]
        check(name + ": exactly one upstream call", len(reqs) == 1, reqs)
        if reqs:
            path, headers, raw = reqs[0]
            low = {k.lower(): v for k, v in headers.items()}
            if name == "claude":
                check("claude: Anthropic Messages path and bare model", path == "/v1/messages" and json.loads(raw)["model"] == model, (path, raw[:200]))
                check("claude: its own key went upstream", low.get("x-api-key") == key and CALLER not in str(headers), list(low))
            elif name == "opencode":
                check("opencode: chat path and bare model", path == "/v1/chat/completions" and json.loads(raw)["model"] == model, (path, raw[:200]))
                check("opencode: its own key went upstream", low.get("authorization") == "Bearer " + key and CALLER not in str(headers), list(low))
                check("opencode: session header sent", bool(low.get("x-opencode-session")), list(low))
            elif name == "grok":
                check("grok: Responses path and bare model", path == "/v1/responses" and json.loads(raw)["model"] == model, (path, raw[:200]))
                check("grok: its own key went upstream", low.get("authorization") == "Bearer " + key and CALLER not in str(headers), list(low))
            elif name == "devin":
                check("devin: GetChatMessage RPC path", path == "/exa.api_server_pb.ApiServerService/GetChatMessage", path)
                check("devin: model and its key in the protobuf body", model.encode() in raw and key.encode() in raw and CALLER.encode() not in raw, raw[:120])
    # the catalog endpoints see every local provider
    c = http.client.HTTPConnection("127.0.0.1", router_port, timeout=5)
    c.request("GET", "/v1/providers", headers={"Authorization": "Bearer " + CALLER})
    r = c.getresponse()
    prov = {p["id"]: p for p in json.loads(r.read())["data"]}
    check("providers lists all four local providers as available",
          all(prov.get(n, {}).get("available") is True for n in CLIENTS), prov)
    check("router is still running", rp.poll() is None)
finally:
    for p in procs:
        try:
            p.kill()
        except OSError:
            pass
    fake.shutdown()
print("ALL PASSED" if not fails else "FAILED %d" % fails)
sys.exit(bool(fails))
