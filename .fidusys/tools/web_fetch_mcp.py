#!/usr/bin/env python3
"""Web Fetch MCP Server - Hardened Python implementation"""

import html
import ipaddress
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

if sys.platform == "win32":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", write_through=True)
    sys.stderr.reconfigure(encoding="utf-8", write_through=True)

MAX_BYTES = 2 * 1024 * 1024


def log(msg):
    print(f"[WebFetch MCP] {msg}", file=sys.stderr, flush=True)


def mcp_reply(req_id, result=None, error=None):
    if req_id is None:
        return
    resp = {"jsonrpc": "2.0", "id": req_id}
    if error:
        resp["error"] = error
    else:
        resp["result"] = result
    sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def make_content(data, is_error=False):
    text = (
        json.dumps(data, ensure_ascii=False, indent=2)
        if isinstance(data, (dict, list))
        else str(data)
    )
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def _is_safe_public_url(url: str):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False, "Only http/https URLs with valid host are allowed"
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return False, f"Blocked local host: {host}"
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if getattr(ip, "ipv4_mapped", None):
                ip = ip.ipv4_mapped
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_multicast
                or ip.is_unspecified
            ):
                return False, f"Blocked non-public IP: {ip}"
    except socket.gaierror:
        pass
    return True, ""


def html_to_markdown(html_content: str) -> str:
    text = html_content
    text = re.sub(
        r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(
        r"<h1[^>]*>(.*?)</h1>", r"# \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"<h2[^>]*>(.*?)</h2>", r"## \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"<h3[^>]*>(.*?)</h3>", r"### \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"<h4[^>]*>(.*?)</h4>", r"#### \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"<h5[^>]*>(.*?)</h5>", r"##### \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"<h6[^>]*>(.*?)</h6>", r"###### \1\n", text, flags=re.DOTALL | re.IGNORECASE
    )
    text = re.sub(
        r"""<a\b[^>]*\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))[^>]*>(.*?)</a>""",
        lambda m: f"[{m.group(4).strip()}]({m.group(1) or m.group(2) or m.group(3)})",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\n\s*\n", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_repeats = 3
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            safe, reason = _is_safe_public_url(redirected.full_url)
            if not safe:
                raise urllib.error.URLError(f"SSRF_BLOCKED: {reason}")
        return redirected


def fetch_url(url: str):
    if not url:
        return make_content({"error": "url parameter is required"}, is_error=True)
    safe, reason = _is_safe_public_url(url)
    if not safe:
        return make_content(
            {"url": url, "error": f"SSRF_BLOCKED: {reason}"}, is_error=True
        )
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        opener = urllib.request.build_opener(_SafeRedirectHandler())
        with opener.open(req, timeout=15) as response:
            content_type = response.headers.get("Content-Type", "")
            raw = response.read(MAX_BYTES + 1)
            truncated = len(raw) > MAX_BYTES
            if truncated:
                raw = raw[:MAX_BYTES]
            if (
                "text/html" in content_type
                or "text/" in content_type
                or "json" in content_type
                or "xml" in content_type
            ):
                encoding = response.headers.get_content_charset() or "utf-8"
                html_str = raw.decode(encoding, errors="replace")
                markdown = (
                    html_to_markdown(html_str) if "html" in content_type else html_str
                )
                return {
                    "url": url,
                    "content_type": content_type,
                    "markdown": markdown,
                    "length": len(markdown),
                    "truncated": truncated,
                }
            return {
                "url": url,
                "content_type": content_type,
                "raw_bytes": len(raw),
                "note": "Non-text content",
            }
    except Exception as e:
        return make_content({"url": url, "error": str(e)}, is_error=True)


HANDLERS = {
    "web_fetch": lambda args: fetch_url(args.get("url", "")),
}


def main():
    log("WebFetch MCP v1.1 Online")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            method, rid, params = (
                req.get("method"),
                req.get("id"),
                req.get("params", {}),
            )
            if method == "initialize":
                mcp_reply(
                    rid,
                    {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": {"name": "web-fetch", "version": "1.1.0"},
                    },
                )
            elif method == "ping":
                mcp_reply(rid, {})
            elif method == "notifications/initialized":
                continue
            elif method == "tools/list":
                tools_list = [
                    {
                        "name": n,
                        "description": "Fetch public HTTP/HTTPS web page and convert HTML to Markdown",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"url": {"type": "string"}},
                            "required": ["url"],
                        },
                    }
                    for n in HANDLERS
                ]
                mcp_reply(rid, {"tools": tools_list})
            elif method == "tools/call":
                name = params.get("name")
                if name in HANDLERS:
                    try:
                        res = HANDLERS[name](params.get("arguments", {}))
                        mcp_reply(
                            rid,
                            res
                            if isinstance(res, dict) and "content" in res
                            else make_content(res),
                        )
                    except Exception as e:
                        mcp_reply(rid, make_content({"error": str(e)}, is_error=True))
                else:
                    mcp_reply(
                        rid,
                        error={
                            "code": -32601,
                            "message": "Method " + str(name) + " not found",
                        },
                    )
        except Exception as e:
            log(f"Fatal loop error: {e}")


if __name__ == "__main__":
    main()
