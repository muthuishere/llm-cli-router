# Using llm-cli-router with Karya

Karya supports `llm-cli-router` out of the box with dynamic model discovery from `GET /v1/models` and no API key.

## 1. Make sure llm-cli-router is running

```sh
llm-cli-router service install   # or run ./llm-cli-router in a terminal
curl -s http://127.0.0.1:4141/v1/providers
```

## 2. Connect Karya to the router

Run the built-in configurator:

```sh
llm-cli-router configure karya
```

Optionally set a default model or preview the change first:

```sh
llm-cli-router configure karya --model devin/swe-2-flash-medium
llm-cli-router configure karya --dry-run
```

Under the hood this runs:

```sh
karya connect llm-cli-router -no-key -url http://127.0.0.1:4141/v1
```

(or writes `~/.config/karya/providers.yaml` directly if `karya` is not yet on `PATH`), and clears any stale `~/.karya/cache/models/llm-cli-router.json`.

**Do not pass `-model` to `karya connect`.** Without a hardcoded model list, Karya discovers all models from `GET http://127.0.0.1:4141/v1/models` dynamically (the same way it does for OpenRouter) and caches them for 7 days in `~/.karya/cache/models/llm-cli-router.json`.

## 3. Resulting `~/.config/karya/providers.yaml`

`karya connect` writes:

```yaml
model: llm-cli-router/devin/swe-2-flash-medium
providers:
  llm-cli-router:
    baseURL: http://127.0.0.1:4141/v1
    noKey: true
```

Set `model:` to whichever `<provider>/<model>` you want as your default (for example `llm-cli-router/devin/swe-2-flash-medium` for the free Devin model, or `llm-cli-router/opencode/deepseek-v4.1-flash`).

## 4. Switch models or refresh the catalog

- **One-off command:**
  ```sh
  KARYA_MODEL=llm-cli-router/opencode/deepseek-v4.1-flash karya -p "Reply with: ok"
  ```
- **Inside an interactive Karya session:**
  ```text
  /model llm-cli-router/devin/swe-2-flash-medium
  ```
- **Refresh cached models** (after changing `config.yaml` or adding a CLI login):
  ```text
  /models llm-cli-router refresh
  ```
  Or delete `~/.karya/cache/models/llm-cli-router.json`.

## Known caveats

- `karya providers test` currently rejects `noKey` local providers (tracked in [muthuishere/karya#19](https://github.com/muthuishere/karya/issues/19)), but `karya -p "..."` and interactive sessions work normally.
- If a provider returns HTTP 502 wrapping an upstream HTTP 401 (`OAuth access token has been revoked`), refresh that CLI's login and restart the router (`llm-cli-router service install`).
