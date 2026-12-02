#!/usr/bin/env python3
"""
smoke_test.py -- local, cross-platform self-test for mcpd.py.

Runs entirely on this Windows/dev PC: starts mcpd.py as a subprocess with
--no-tls, a temp token file, and a temp job dir, then drives it over plain
HTTP with urllib (stdlib only). Does NOT require any of the Linux/BusyBox
device commands to exist -- the info/pentest tools are expected to report
clean, structured errors on an unsupported host, not crash the server.

Exit code 0 = all checks passed, non-zero = at least one failure (see the
printed PASS/FAIL lines for which).
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MCPD = os.path.join(HERE, "mcpd.py")

PASS = []
FAIL = []


def check(name, condition, detail=""):
    if condition:
        PASS.append(name)
        print("PASS: %s" % name)
    else:
        FAIL.append(name)
        print("FAIL: %s  %s" % (name, detail))


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def post(base_url, token, payload, timeout=10):
    """Returns (status_code, parsed_json_or_None, raw_body)."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        base_url + "/mcp", data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    if token is not None:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            status = resp.status
    except urllib.error.HTTPError as e:
        body = e.read()
        status = e.code
    try:
        parsed = json.loads(body) if body else None
    except ValueError:
        parsed = None
    return status, parsed, body


def main():
    tmpdir = tempfile.mkdtemp(prefix="mcpd_smoke_")
    token_file = os.path.join(tmpdir, "token")
    job_dir = os.path.join(tmpdir, "jobs")
    os.makedirs(job_dir, exist_ok=True)
    token = "smoketest-token-0123456789"
    with open(token_file, "w") as f:
        f.write(token)

    port = free_port()
    base_url = "http://127.0.0.1:%d" % port

    env = dict(os.environ)
    proc = subprocess.Popen(
        [sys.executable, MCPD,
         "--no-tls", "--bind", "127.0.0.1", "--port", str(port),
         "--token-file", token_file, "--job-dir", job_dir],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env,
    )

    try:
        # Wait for the server to come up.
        up = False
        for _ in range(50):
            try:
                urllib.request.urlopen(base_url + "/mcp", timeout=0.5)
            except urllib.error.HTTPError:
                up = True  # any HTTP response (even 405/401) means it's listening
                break
            except Exception:
                time.sleep(0.2)
        if not up:
            out = proc.stdout.read() if proc.stdout else ""
            check("server started", False, "server did not come up; log:\n" + out)
            return 1

        # 1. No / wrong bearer token -> 401
        status, parsed, _ = post(base_url, None, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        check("no-token request returns 401", status == 401, "got %s" % status)

        status, parsed, _ = post(base_url, "wrong-token", {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        check("wrong-token request returns 401", status == 401, "got %s" % status)

        # 2. initialize with correct token -> success
        status, parsed, _ = post(base_url, token, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        ok = (status == 200 and parsed and parsed.get("result", {}).get("protocolVersion")
              and parsed["result"].get("serverInfo"))
        check("initialize returns protocolVersion + serverInfo", ok, "got %s" % parsed)

        # notifications/initialized -> 202 / empty body
        status, parsed, body = post(base_url, token,
                                     {"jsonrpc": "2.0", "method": "notifications/initialized"})
        check("notifications/initialized returns 202/no body", status == 202 and body == b"",
              "got status=%s body=%r" % (status, body))

        # 3. tools/list -> every tool present, each with a valid inputSchema
        status, parsed, _ = post(base_url, token, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = (parsed or {}).get("result", {}).get("tools", [])
        expected_names = {
            "get_services", "list_interfaces", "list_radios", "get_resources",
            "job_list", "job_status", "job_output", "job_stop",
            "airodump_start", "hcxdumptool_start", "aireplay_start", "mdk4_start",
            "airbase_start", "tcpdump_start", "horst_start",
            "aircrack_run", "nmap_run", "arp_scan_run", "reaver_run", "wash_scan",
            "pixiewps_run", "hcx_convert", "macchanger_run", "iw_run", "scapy_run",
            "pineap_run",
        }
        got_names = {t["name"] for t in tools}
        check("tools/list returns all expected tools", expected_names.issubset(got_names),
              "missing: %s" % (expected_names - got_names))
        schemas_ok = all(
            isinstance(t.get("inputSchema"), dict) and t["inputSchema"].get("type") == "object"
            for t in tools
        )
        check("every tool has a valid inputSchema", schemas_ok)

        # 4. tools/call an unknown tool -> structured/JSON-RPC error, not a crash
        status, parsed, _ = post(base_url, token, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "no_such_tool", "arguments": {}},
        })
        is_error = status == 200 and parsed and "error" in parsed
        check("unknown tool returns a JSON-RPC error (no crash)", is_error, "got %s" % parsed)

        # 5. Argument validation: shell metacharacter is rejected before exec
        status, parsed, _ = post(base_url, token, {
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {
                "name": "nmap_run",
                "arguments": {"targets": ["127.0.0.1; rm -rf /"], "scan_type": "ping"},
            },
        })
        rejected = status == 200 and parsed and "error" in parsed and parsed["error"]["code"] == -32602
        check("shell metacharacter in nmap_run target is rejected pre-exec", rejected, "got %s" % parsed)

        # also check a clean positive-control validation error (missing required arg)
        status, parsed, _ = post(base_url, token, {
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "nmap_run", "arguments": {}},
        })
        rejected2 = status == 200 and parsed and "error" in parsed
        check("missing required argument is rejected", rejected2, "got %s" % parsed)

        # 6. A sync tool pointed at a binary that doesn't exist on this (Windows) host
        #    must return a clean structured error, not crash the server. (nmap itself
        #    turned out to be installed on this dev machine, so use pineap -- a Hak5
        #    proprietary binary that is never present off-device.)
        status, parsed, _ = post(base_url, token, {
            "jsonrpc": "2.0", "id": 6, "method": "tools/call",
            "params": {
                "name": "pineap_run",
                "arguments": {"command": "get_status"},
            },
        })
        result = (parsed or {}).get("result", {})
        content_text = ""
        if result.get("content"):
            content_text = result["content"][0].get("text", "")
        clean_error = status == 200 and result.get("isError") is True and len(content_text) > 0
        check("missing-binary tool call returns a clean structured error", clean_error,
              "got %s" % parsed)

        # Info tool must also degrade gracefully (no Linux commands on this host).
        status, parsed, _ = post(base_url, token, {
            "jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {"name": "get_resources", "arguments": {}},
        })
        info_ok = status == 200 and "result" in (parsed or {})
        check("info tool (get_resources) returns without crashing on this host", info_ok,
              "got %s" % parsed)

        # Server still alive after all of the above (no crash).
        alive = proc.poll() is None
        check("server process is still alive after all calls", alive)

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)

    print()
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
