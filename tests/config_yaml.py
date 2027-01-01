#!/usr/bin/env python3
"""YAML config: exclude lists and the one-day model cache.

Usage: config_yaml.py ./llm-cli-router
"""
import http.client, http.server, json, os, socket, subprocess, sys, tempfile, threading, time

BIN = os.path.abspath(sys.argv[1])
CALLER = "caller-$ENV_SECRET_VAR"
seen = []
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


class Fake(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        body = json.dumps({"data": [{"id": "models/alpha"}, {"id": "beta"}]}).encode()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(n)
        body = json.dumps({"id": "x", "object": "chat.completion", "created": 1, "model": "m",
                           "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64
    daemon_threads = True


def wait_health(port, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
            c.request("GET", "/healthz")
            r = c.getresponse()
            r.read()
            if r.status == 200:
                return True
        except OSError:
            time.sleep(0.1)
    return False


def get_json(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("GET", path, headers={"Authorization": "Bearer " + CALLER})
    r = c.getresponse()
    return r.status, json.loads(r.read())


fake = Server(("127.0.0.1", 0), Fake)
threading.Thread(target=fake.serve_forever, daemon=True).start()
up = "http://127.0.0.1:%d/v1" % fake.server_port
tmp = tempfile.mkdtemp()
cache = os.path.join(tmp, "cache")
port = free()
cfg = os.path.join(tmp, "config.yaml")
open(cfg, "w").write("""
# test config
port: %d
network: false
api_key_env: YAML_ROUTER_KEY
exclude:
  providers: [devin, off]
  models:
    - grok/grok-4.6
    - kimi-k3
    - fetched/alpha
providers:
  - name: claude
    base_url: %s
    models:
      - claude-sonnet-5-5
      - claude-opus-5-5
  - name: grok
    base_url: %s
    models: [grok-4.7, grok-4.6]
  - name: devin
    base_url: %s
    models: [gpt-6-sol-medium]
  - name: off
    base_url: %s
    models: [x]
  - name: opencode
    base_url: %s
    models:
      - deepseek-v4.1-flash
      - kimi-k3
  - name: fetched
    base_url: %s
  - name: openai
    base_url: %s
    api_key_env: MISSING_KEY
""" % (port, up, up, up, up, up, up, up))
env = {"HOME": tmp, "PATH": os.environ["PATH"], "YAML_ROUTER_KEY": CALLER, "XDG_CACHE_HOME": cache}
log1 = os.path.join(tmp, "log1")
p = subprocess.Popen([BIN, cfg], env=env, stdout=open(log1, "w+"), stderr=subprocess.STDOUT)
try:
    check("starts on a YAML config", wait_health(port), open(log1).read()[:500])
    st, models = get_json(port, "/v1/models")
    ids = [m["id"] for m in models["data"]]
    check("excluded models and providers leave /v1/models",
          st == 200 and ids == ["claude/claude-sonnet-5-5", "claude/claude-opus-5-5", "grok/grok-4.7", "opencode/deepseek-v4.1-flash", "fetched/beta"], ids)
    st, prov = get_json(port, "/v1/providers")
    by = {x["id"]: x for x in prov["data"]}
    check("excluded providers are absent from /v1/providers", set(by) == {"claude", "grok", "opencode", "fetched", "openai"}, list(by))
    check("a provider without its key is listed but unavailable", by["openai"]["available"] is False and by["claude"]["available"] is True, by)
    time.sleep(0.2)
    log = open(log1).read()
    check("the log says what was excluded and skipped",
          "devin: excluded" in log and "off: excluded" in log and "openai: skipped" in log, log[:600])
    cache_file = os.path.join(cache, "llmclirouter", "fetched.json")
    check("the fetched model list is cached", os.path.exists(cache_file) and '"alpha"' in open(cache_file).read(), cache_file)
finally:
    p.kill()
    p.wait()
# second start: the fake is gone; the cached list must still be there for a day
fake.shutdown()
log2 = os.path.join(tmp, "log2")
p2 = subprocess.Popen([BIN, cfg], env=env, stdout=open(log2, "w+"), stderr=subprocess.STDOUT)
try:
    check("starts with the fake provider down, from cache", wait_health(port), open(log2).read()[:500])
    ids = [m["id"] for m in get_json(port, "/v1/models")[1]["data"]]
    check("cached models are still listed", "fetched/beta" in ids and "fetched/alpha" not in ids, ids)
    time.sleep(0.2)
    check("the log says the model list came from cache", "(cached)" in open(log2).read(), open(log2).read()[:600])
finally:
    p2.kill()
print("ALL PASSED" if not fails else "FAILED %d" % fails)
sys.exit(bool(fails))
