> [!IMPORTANT]
> **Retired — merged into [lobby](https://github.com/dtch1997/lobby)** (v0.3.0, 2026-07-10).
> The provider seam lives on as `lobby.tunnel` (same API: `tunnel(port)`,
> `Tunnel`, `register_provider`, `parse_tunnel_url`); the standalone
> `serve(directory)` is replaced by `lobby.serve_dir`, which also registers the
> app on the shared hub index. This repo is archived and will receive no updates.

# marquee

Put a public URL in front of a local server — behind a pluggable **tunnel seam**.

`serve("dir")` stands up a local `http.server` over a directory and a tunnel in
front of it, then hands you back `(url, stop)`. Swap the tunnel **provider**
without touching your code: zero-account [cloudflared](https://github.com/cloudflare/cloudflared)
by default, zero-*install* [localhost.run](https://localhost.run/) over the `ssh`
you already have, or account-based [ngrok](https://ngrok.com/) for reliability.

The core is pure stdlib (no runtime deps); a provider only needs its own tool on
PATH (a binary, or `ssh`), and only when you call it.

```python
from marquee import serve, tunnel

url, stop = serve("runs")                           # cloudflared -> https://<random>.trycloudflare.com/status.html
# ... share the link; tear down when done ...
stop()

url, stop = serve("site", provider="localhost.run") # zero-install ssh fallback -> https://<random>.lhr.life/...
url, stop = serve("runs", provider="ngrok")         # account-based -> https://<random>.ngrok-free.app/...

url, stop = tunnel(8000, provider="cloudflare")     # just the tunnel, for a server you already run
```

CLI:

```bash
marquee runs                       # prints the URL, holds it open until Ctrl-C
marquee site -p localhost.run -e index.html
```

## Providers

| name (+aliases) | tool needed | account? | URL | notes |
|---|---|---|---|---|
| `cloudflare` (`cloudflared`) | `cloudflared` binary | no | `*.trycloudflare.com` | **default**; HTTPS; no SLA (200-concurrent / no-SSE caps) |
| `localhost.run` (`lhr`, `localhostrun`) | `ssh` (already present) | no | `*.lhr.life` | zero-install; free URLs rotate periodically |
| `ngrok` | `ngrok` binary | **yes** (`ngrok config add-authtoken …`) | `*.ngrok-free.app` | most reliable; free tier ~2 h / 1 GB; URL read from the `:4040` agent API |

Pick by name (string) or pass a `Tunnel` instance. `serve(...)`/`tunnel(...)` raise
`TunnelError` if the chosen tool is missing or no URL appears within `wait` seconds.

## Custom providers

A provider is a `Tunnel`: give it a `name`, the `binary` it needs, a `url_re` to
find the public URL in the tool's output, and an `argv(port)`. The default `open()`
spawns the process, scans its log for the URL with a timeout, holds it alive, and
SIGTERMs it on `stop()`. Override `open()` for a different discovery strategy (as
`Ngrok` does, polling its local agent API).

```python
from marquee import Tunnel, register_provider, serve
import re

class Bore(Tunnel):                       # raw-TCP, self-hostable: bore.pub
    name = "bore"
    binary = "bore"
    url_re = re.compile(r"bore\.pub:\d+")
    def argv(self, port):
        return ["bore", "local", str(port), "--to", "bore.pub"]

register_provider(Bore())
url, stop = serve("runs", provider="bore")
```

## Install

```bash
pip install git+https://github.com/dtch1997/marquee
```
