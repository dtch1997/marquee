"""Unit tests for marquee. The live tunnel integrations aren't exercised (no
cloudflared/ssh/ngrok in CI); we cover the provider seam, URL extraction, the
registry, and serve() composition with a fake provider."""
import re

import pytest

from marquee import (Cloudflare, LocalhostRun, Ngrok, PROVIDERS, Tunnel,
                     TunnelError, parse_tunnel_url, serve, tunnel)
from marquee import core


# --- URL extraction -------------------------------------------------------- #
def test_cloudflare_extract_and_parse_tunnel_url():
    log = ("INF Starting tunnel\n"
           "INF |  https://brave-cloud-1234.trycloudflare.com  |\n"
           "INF Connection registered\n")
    assert Cloudflare().extract(log) == "https://brave-cloud-1234.trycloudflare.com"
    assert parse_tunnel_url(log) == "https://brave-cloud-1234.trycloudflare.com"
    assert parse_tunnel_url("nothing here") is None


def test_localhostrun_extract():
    assert LocalhostRun().extract("… https://abc123.lhr.life …") == "https://abc123.lhr.life"


def test_provider_argv_shapes():
    assert Cloudflare().argv(8000) == [
        "cloudflared", "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8000"]
    lhr = LocalhostRun().argv(8000)
    assert lhr[0] == "ssh" and "-R" in lhr and "80:localhost:8000" in lhr
    assert "nokey@localhost.run" in lhr


# --- registry -------------------------------------------------------------- #
def test_registry_names_and_aliases():
    assert isinstance(PROVIDERS["cloudflare"], Cloudflare)
    assert PROVIDERS["cloudflared"] is PROVIDERS["cloudflare"]      # alias
    assert isinstance(PROVIDERS["localhost.run"], LocalhostRun)
    assert PROVIDERS["lhr"] is PROVIDERS["localhost.run"]
    assert isinstance(PROVIDERS["ngrok"], Ngrok)


def test_unknown_provider_errors():
    with pytest.raises(TunnelError, match="unknown tunnel provider"):
        tunnel(8000, provider="nope")


def test_missing_binary_errors(monkeypatch):
    monkeypatch.setattr(core.shutil, "which", lambda _name: None)
    with pytest.raises(TunnelError, match="cloudflared"):
        tunnel(8000, provider="cloudflare", wait=0.1)
    with pytest.raises(TunnelError, match="ngrok"):
        tunnel(8000, provider="ngrok", wait=0.1)


# --- serve() composition with a custom (fake) provider --------------------- #
class _Fake(Tunnel):
    name = "fake"

    def open(self, port, *, wait=40.0):
        self.opened_port = port
        return f"https://fake.example/{port}", lambda: setattr(self, "stopped", True)


def test_serve_starts_server_and_composes_url(tmp_path):
    (tmp_path / "status.html").write_text("<h1>ok</h1>")
    fake = _Fake()
    url, stop = serve(tmp_path, provider=fake, port=0)   # port=0 -> picks a free one
    try:
        assert re.fullmatch(r"https://fake\.example/\d+/status\.html", url)
        assert fake.opened_port and fake.opened_port == int(url.split("/")[3])
    finally:
        stop()
    assert getattr(fake, "stopped", False)               # tunnel stop was called


def test_serve_entry_none_links_root(tmp_path):
    fake = _Fake()
    url, stop = serve(tmp_path, provider=fake, entry="", port=0)
    try:
        assert url.endswith("/") and "/status.html" not in url
    finally:
        stop()
