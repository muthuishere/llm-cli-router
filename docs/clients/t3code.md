# Using llm-cli-router with T3 Code

T3 Code acts as an agent control surface that drives underlying CLI agents (such as **OpenCode**, **Codex**, or **Claude**) rather than calling LLM APIs directly.

Because `llm-cli-router` exposes an **OpenAI-compatible** inbound API (`/v1/chat/completions` and `/v1/responses`) rather than Anthropic's `/v1/messages` endpoint, the cleanest way to use `llm-cli-router` in T3 Code is through the **OpenCode** provider.

## 1. Make sure llm-cli-router is running

```sh
llm-cli-router service install   # or run ./llm-cli-router in a terminal
curl -s http://127.0.0.1:4141/v1/providers
```

## 2. Recommended: Connect via the OpenCode provider

1. **Configure OpenCode** to use `llm-cli-router` by running:
   ```sh
   llm-cli-router configure t3code
   ```
   (This configures `~/.config/opencode/opencode.json` — see [opencode.md](opencode.md) for manual steps.)
2. **Verify OpenCode can reach the router:**
   ```sh
   opencode --model llm-cli-router/devin/swe-2-flash-medium
   ```
3. **Add/configure the OpenCode provider in T3 Code:**
   - Open **T3 Code** → **Settings** → **Providers**.
   - Enable or click **Add provider** and choose **OpenCode**.
   - Under **Models**, add the `llm-cli-router` model IDs you configured in `opencode.json`, for example:
     - `llm-cli-router/devin/swe-2-flash-medium`
     - `llm-cli-router/opencode/deepseek-v4.1-flash`
     - `llm-cli-router/claude/claude-sonnet-5-5`
     - `llm-cli-router/grok/grok-4.7`
4. **(Optional) Route background title generation through the router:**
   - Go to **Settings** → **Threads** → **Text generation model** and pick a fast/free model such as `llm-cli-router/devin/swe-2-flash-medium`.

## Alternative: OpenAI / Codex provider environment override

If your T3 Code version exposes an OpenAI-compatible or Codex provider instance with custom environment variables:

1. Open **Settings** → **Providers** → select or add your OpenAI/Codex provider instance.
2. In **Environment**, set:
   - `OPENAI_BASE_URL` = `http://127.0.0.1:4141/v1`
   - `OPENAI_API_KEY` = `none`
3. Under **Models**, register the router's `<provider>/<model>` slugs directly (for example `devin/swe-2-flash-medium` or `opencode/deepseek-v4.1-flash`).

## Important note about T3 Code's Claude provider

Do **not** set `ANTHROPIC_BASE_URL=http://127.0.0.1:4141` on T3 Code's **Claude** driver. `llm-cli-router` speaks Anthropic Messages *outbound* to Claude, but its *inbound* API is OpenAI-compatible (`/v1/chat/completions`, `/v1/responses`), not `/v1/messages`. Use the **OpenCode** provider path above to access Claude, Devin, OpenCode, and Grok models through T3 Code.
