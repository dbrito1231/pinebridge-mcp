#!/usr/bin/env python3
"""
mcpd.py -- MCP (Model Context Protocol) server for the Hak5 WiFi Pineapple Mark VII.

Pure Python 3.9 standard-library implementation. No third-party dependencies,
no pip, no compiler required. Designed to run on OpenWrt 21.02.1 / MIPS /
BusyBox with Python 3.9.7, ~148MB free RAM, no swap.

Transport : MCP "Streamable HTTP" -- one endpoint, POST /mcp, JSON-RPC 2.0,
            application/json responses only (no SSE, no GET stream).
Auth      : Bearer token (D1) checked with hmac.compare_digest BEFORE any
            JSON-RPC dispatch.
TLS       : On by default (D2), via ssl.SSLContext wrapping the listening
            socket. --no-tls is provided ONLY for local smoke testing.
Port/bind : Defaults to 0.0.0.0:8443 (D5), overridable by env/flags.
Jobs      : Long-running tools are backed by a small background job registry
            (D4) -- subprocess.Popen with argument LISTS, never shell=True.

See wp-mcp-server-2026.md (Phase 2) for the full design rationale, and
docs/tools/*.md for the per-tool option references this file wraps.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------------------------------------------------------------------------
# Configuration (env-var overridable; see README.md)
# ---------------------------------------------------------------------------

DEFAULT_TOKEN_FILE = "/etc/mcpd/token"
DEFAULT_CERT = "/etc/mcpd/mcpd.crt"
DEFAULT_KEY = "/etc/mcpd/mcpd.key"
DEFAULT_PORT = 8443
DEFAULT_BIND = "0.0.0.0"
DEFAULT_JOB_DIR = "/tmp/mcpd"

MAX_CONCURRENT_JOBS = 8
MAX_JOB_OUTPUT_BYTES = 10 * 1024 * 1024  # 10 MiB cap per job output file
DEFAULT_JOB_OUTPUT_READ = 64 * 1024      # 64 KiB default tail read
MAX_SYNC_TIMEOUT = 600                   # hard ceiling on any sync tool timeout
MAX_STDIO_CAPTURE = 200_000              # cap stdout/stderr we echo back
MAX_REQUEST_BODY = 1 * 1024 * 1024       # 1 MiB cap on a single JSON-RPC body

SERVER_NAME = "pineapple-mcpd"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2025-06-18"

# ---------------------------------------------------------------------------
# Argument-safety: shell-metacharacter / NUL rejection
# ---------------------------------------------------------------------------
# Every string that will end up as an argv element (typed params, extra_args,
# and the rendered final argv) is checked here. We never pass through a
# shell, so these characters have no special meaning to the OS -- but a
# downstream tool could still misinterpret them (and defense-in-depth costs
# nothing). Per the plan: reject `; | & $ \` > < \n` and NUL.
UNSAFE_CHARS = (";", "|", "&", "$", "`", ">", "<", "\n", "\r")


class ArgValidationError(ValueError):
    pass


def assert_safe_str(value) -> str:
    s = value if isinstance(value, str) else str(value)
    if "\x00" in s:
        raise ArgValidationError("NUL byte not allowed in argument")
    for ch in UNSAFE_CHARS:
        if ch in s:
            raise ArgValidationError(
                "disallowed shell metacharacter %r in argument %r" % (ch, s)
            )
    return s


def check_all_strings(value):
    """Recursively metachar-check a parameter value (str, or list of str)."""
    if isinstance(value, list):
        for item in value:
            check_all_strings(item)
    elif isinstance(value, bool):
        pass
    elif isinstance(value, (str, int, float)):
        assert_safe_str(value)
    # other types (None) are ignored; caller's type validation catches them


# ---------------------------------------------------------------------------
# Generic typed-parameter -> argv builder
# ---------------------------------------------------------------------------
# Each tool's `params` list is the single source of truth for both the
# JSON-schema in tools/list AND the argv construction here (KISS -- no
# hand-rolled per-tool schema). A param spec is a dict:
#   name        : JSON-RPC argument name
#   flag        : CLI flag string, or None for a positional argument
#   type        : "string" | "integer" | "boolean" | "array"
#   required    : bool (default False)
#   positional  : bool (derived: flag is None)
#   choices     : optional list of allowed string values (-> JSON enum)
#   value_map   : optional {input_value: actual_cli_token} mapping
#   array_repeat: for array-typed flagged params, repeat the flag per item
#                 (default False: join items with `join`, default ",")
#   desc        : human description (used in the schema and tool description)
#
# Tools whose CLI grammar can't be expressed this way (mode dispatch, choice
# -> different flag, etc.) supply their own `build(tool, args)` callable in
# the table instead; the schema is still generated from `params` either way.


def _map_value(spec, value):
    if "value_map" in spec:
        key = str(value)
        if key not in spec["value_map"]:
            raise ArgValidationError(
                "invalid value %r for %s (expected one of %s)"
                % (value, spec["name"], sorted(spec["value_map"]))
            )
        return spec["value_map"][key]
    return assert_safe_str(value)


def _render_flagged(spec, value):
    t = spec["type"]
    flag = spec["flag"]
    if t == "boolean":
        return [flag] if value else []
    if t == "array":
        items = [_map_value(spec, v) for v in value]
        if spec.get("array_repeat"):
            out = []
            for it in items:
                out += [flag, it]
            return out
        return [flag, spec.get("join", ",").join(items)]
    return [flag, _map_value(spec, value)]


def _render_positional(spec, value):
    if spec["type"] == "array":
        return [_map_value(spec, v) for v in value]
    return [_map_value(spec, value)]


def generic_build(tool, args):
    flagged = []
    positionals = []
    for spec in tool["params"]:
        name = spec["name"]
        if name not in args:
            continue
        value = args[name]
        if spec.get("positional"):
            positionals.append((spec, value))
        else:
            flagged.extend(_render_flagged(spec, value))
    argv = list(flagged)
    for spec, value in positionals:
        argv.extend(_render_positional(spec, value))
    return argv


def validate_arguments(tool, args):
    """Type/required/choice/metachar validation. Raises ArgValidationError."""
    if not isinstance(args, dict):
        raise ArgValidationError("arguments must be a JSON object")

    declared = {p["name"] for p in tool["params"]}
    allowed_extra = {"extra_args"} if tool.get("allow_extra_args", True) else set()
    if tool.get("mode") == "sync":
        allowed_extra.add("timeout_sec")

    for key in args:
        if key not in declared and key not in allowed_extra:
            raise ArgValidationError("unknown parameter: %s" % key)

    for spec in tool["params"]:
        name = spec["name"]
        if spec.get("required") and name not in args:
            raise ArgValidationError("missing required parameter: %s" % name)
        if name not in args:
            continue
        value = args[name]
        t = spec["type"]
        if t == "boolean" and not isinstance(value, bool):
            raise ArgValidationError("%s must be a boolean" % name)
        if t == "integer" and not isinstance(value, int):
            raise ArgValidationError("%s must be an integer" % name)
        if t == "array" and not isinstance(value, list):
            raise ArgValidationError("%s must be an array of strings" % name)
        if t == "string" and not isinstance(value, str):
            raise ArgValidationError("%s must be a string" % name)
        if spec.get("choices") and not isinstance(value, list):
            if str(value) not in [str(c) for c in spec["choices"]]:
                raise ArgValidationError(
                    "%s must be one of %s" % (name, spec["choices"])
                )
        check_all_strings(value)

    if "extra_args" in args:
        if not isinstance(args["extra_args"], list):
            raise ArgValidationError("extra_args must be an array of strings")
        check_all_strings(args["extra_args"])

    if "timeout_sec" in args and not isinstance(args["timeout_sec"], int):
        raise ArgValidationError("timeout_sec must be an integer")


def build_full_argv(tool, args):
    """Validate, build, and re-validate the final argv (defense in depth)."""
    validate_arguments(tool, args)
    builder = tool.get("build", generic_build)
    argv = [assert_safe_str(a) for a in builder(tool, args)]
    extra = args.get("extra_args") or []
    argv = argv + [assert_safe_str(a) for a in extra]
    return argv


def param_schema(spec):
    t = spec["type"]
    if t == "array":
        s = {"type": "array", "items": {"type": "string"}}
    else:
        s = {"type": t}
    if spec.get("choices"):
        s["enum"] = list(spec["choices"])
    if spec.get("desc"):
        s["description"] = spec["desc"]
    return s


def tool_input_schema(tool):
    props = {p["name"]: param_schema(p) for p in tool["params"]}
    required = [p["name"] for p in tool["params"] if p.get("required")]
    if tool.get("allow_extra_args", True):
        props["extra_args"] = {
            "type": "array",
            "items": {"type": "string"},
            "description": "Additional raw CLI arguments appended verbatim "
            "(still validated against shell metacharacters).",
        }
    if tool.get("mode") == "sync":
        props["timeout_sec"] = {
            "type": "integer",
            "description": "Override the process timeout in seconds (max %d)."
            % MAX_SYNC_TIMEOUT,
        }
    return {"type": "object", "properties": props, "required": required}


# ---------------------------------------------------------------------------
# Binary allowlist (derived from the tool table at startup -- see bottom)
# ---------------------------------------------------------------------------

ALLOWED_BINARIES = set()


def resolve_binary(name):
    if name not in ALLOWED_BINARIES:
        raise ArgValidationError("binary not in allowlist: %s" % name)
    return name


# ---------------------------------------------------------------------------
# Synchronous execution
# ---------------------------------------------------------------------------


def run_sync_tool(tool, args):
    try:
        argv = build_full_argv(tool, args)
    except ArgValidationError as e:
        return {"ok": False, "error": str(e)}

    timeout = args.get("timeout_sec") or tool.get("timeout", 60)
    timeout = max(1, min(int(timeout), MAX_SYNC_TIMEOUT))
    binary = resolve_binary(tool["binary"])
    cmd = [binary] + argv
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        return {
            "ok": True,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-MAX_STDIO_CAPTURE:],
            "stderr": proc.stderr[-MAX_STDIO_CAPTURE:],
            "argv": cmd,
        }
    except FileNotFoundError:
        return {"ok": False, "error": "binary not found on this system: %s" % binary}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timed out after %ds" % timeout, "argv": cmd}
    except Exception as e:  # noqa: BLE001 -- must never crash the server
        return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}


# ---------------------------------------------------------------------------
# Job registry (background subprocess.Popen jobs) -- decision D4
# ---------------------------------------------------------------------------


class Job:
    def __init__(self, job_id, tool_name, argv, proc, out_path, outfile):
        self.id = job_id
        self.tool_name = tool_name
        self.argv = argv
        self.proc = proc
        self.out_path = out_path
        self.outfile = outfile
        self.start_time = time.time()
        self.capped = False
        self.lock = threading.Lock()


class JobRegistry:
    def __init__(self):
        self._jobs = {}
        self._lock = threading.Lock()

    def running_count(self):
        with self._lock:
            return sum(1 for j in self._jobs.values() if j.proc.poll() is None)

    def add(self, job):
        with self._lock:
            self._jobs[job.id] = job

    def get(self, job_id):
        with self._lock:
            return self._jobs.get(job_id)

    def list(self):
        with self._lock:
            return list(self._jobs.values())


JOBS = JobRegistry()


def _watch_job(job):
    while True:
        time.sleep(2)
        rc = job.proc.poll()
        try:
            size = os.path.getsize(job.out_path)
        except OSError:
            size = 0
        if size > MAX_JOB_OUTPUT_BYTES and rc is None and not job.capped:
            job.capped = True
            try:
                job.proc.terminate()
            except Exception:
                pass
        if rc is not None:
            try:
                job.outfile.close()
            except Exception:
                pass
            break


def start_job_tool(tool, args):
    argv = build_full_argv(tool, args)  # raises ArgValidationError
    if JOBS.running_count() >= MAX_CONCURRENT_JOBS:
        raise RuntimeError(
            "maximum concurrent jobs (%d) reached" % MAX_CONCURRENT_JOBS
        )
    binary = resolve_binary(tool["binary"])
    os.makedirs(JOB_DIR, exist_ok=True)
    job_id = str(uuid.uuid4())
    out_path = os.path.join(JOB_DIR, job_id + ".log")
    outfile = open(out_path, "wb")
    cmd = [binary] + argv
    try:
        proc = subprocess.Popen(cmd, stdout=outfile, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        outfile.close()
        raise RuntimeError("binary not found on this system: %s" % binary)
    except Exception as e:  # noqa: BLE001
        outfile.close()
        raise RuntimeError("%s: %s" % (type(e).__name__, e))
    job = Job(job_id, tool["name"], cmd, proc, out_path, outfile)
    JOBS.add(job)
    threading.Thread(target=_watch_job, args=(job,), daemon=True).start()
    return job_id


def job_summary(job):
    rc = job.proc.poll()
    return {
        "job_id": job.id,
        "tool": job.tool_name,
        "argv": job.argv,
        "pid": job.proc.pid,
        "running": rc is None,
        "returncode": rc,
        "start_time": job.start_time,
        "elapsed_sec": round(time.time() - job.start_time, 1),
        "output_capped": job.capped,
    }


def tool_job_list(_tool, _args):
    return {"ok": True, "jobs": [job_summary(j) for j in JOBS.list()]}


def tool_job_status(_tool, args):
    job = JOBS.get(args.get("job_id"))
    if job is None:
        return {"ok": False, "error": "unknown job_id"}
    return {"ok": True, "job": job_summary(job)}


def tool_job_output(_tool, args):
    job = JOBS.get(args.get("job_id"))
    if job is None:
        return {"ok": False, "error": "unknown job_id"}
    max_bytes = args.get("max_bytes") or DEFAULT_JOB_OUTPUT_READ
    max_bytes = max(1, min(int(max_bytes), MAX_JOB_OUTPUT_BYTES))
    try:
        with open(job.out_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            data = f.read()
        text = data.decode("utf-8", errors="replace")
    except OSError as e:
        return {"ok": False, "error": str(e)}
    return {
        "ok": True,
        "job": job_summary(job),
        "output_tail": text,
        "truncated": size > max_bytes,
    }


def tool_job_stop(_tool, args):
    job = JOBS.get(args.get("job_id"))
    if job is None:
        return {"ok": False, "error": "unknown job_id"}
    if job.proc.poll() is not None:
        return {"ok": True, "job": job_summary(job), "note": "already exited"}
    try:
        job.proc.terminate()
        try:
            job.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            job.proc.kill()
            job.proc.wait(timeout=5)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)}
    return {"ok": True, "job": job_summary(job)}


# ---------------------------------------------------------------------------
# Info tools (AC6) -- read-only, Linux/BusyBox-specific, degrade gracefully
# ---------------------------------------------------------------------------


def _run(argv, timeout=10):
    """Best-effort command runner for info tools. Never raises."""
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        out = proc.stdout
        if proc.returncode != 0:
            out += "\n[exit code %d] %s" % (proc.returncode, proc.stderr.strip())
        return out
    except FileNotFoundError:
        return "[unavailable: %s not found on this system]" % argv[0]
    except subprocess.TimeoutExpired:
        return "[timed out: %s]" % " ".join(argv)
    except Exception as e:  # noqa: BLE001
        return "[error running %s: %s]" % (" ".join(argv), e)


def tool_get_services(_tool, _args):
    sections = {
        "ps": _run(["ps", "www"]),
        "init_scripts": _run(["ls", "-1", "/etc/init.d"]),
        "ubus_system_board": _run(["ubus", "call", "system", "board"]),
    }
    return {"ok": True, "sections": sections}


def tool_list_interfaces(_tool, _args):
    sections = {
        "ip_addr": _run(["ip", "addr", "show"]),
        "iw_dev": _run(["iw", "dev"]),
    }
    return {"ok": True, "sections": sections}


def tool_list_radios(_tool, _args):
    sections = {
        "iw_phy": _run(["iw", "phy"]),
        "iw_list": _run(["iw", "list"]),
    }
    return {"ok": True, "sections": sections}


def tool_get_resources(_tool, _args):
    def read_file(path):
        try:
            with open(path, "r") as f:
                return f.read()
        except OSError as e:
            return "[unavailable: %s]" % e

    sections = {
        "proc_stat": read_file("/proc/stat"),
        "proc_meminfo": read_file("/proc/meminfo"),
        "df": _run(["df", "-h"]),
        "uptime": _run(["uptime"]),
    }
    return {"ok": True, "sections": sections}


# ---------------------------------------------------------------------------
# Custom per-tool argv builders (where the CLI grammar needs mode dispatch)
# ---------------------------------------------------------------------------


def build_aireplay(tool, args):
    mode_flag = {
        "deauth": "-0",
        "fakeauth": "-1",
        "interactive": "-2",
        "arpreplay": "-3",
        "chopchop": "-4",
        "fragment": "-5",
        "caffe-latte": "-6",
        "cfrag": "-7",
        "migmode": "-8",
        "test": "-9",
    }
    mode = args["mode"]
    flag = mode_flag.get(mode)
    if flag is None:
        raise ArgValidationError("unknown mode: %s" % mode)
    argv = []
    if mode in ("deauth", "fakeauth"):
        argv += [flag, str(args.get("count", 0))]
    else:
        argv.append(flag)
    if "bssid" in args:
        argv += ["-a", assert_safe_str(args["bssid"])]
    if "client" in args:
        argv += ["-c", assert_safe_str(args["client"])]
    if "essid" in args:
        argv += ["-e", assert_safe_str(args["essid"])]
    if "source_mac" in args:
        argv += ["-h", assert_safe_str(args["source_mac"])]
    if "deauth_reason_code" in args:
        argv += ["--deauth-rc", str(args["deauth_reason_code"])]
    if "packets_per_sec" in args:
        argv += ["-x", str(args["packets_per_sec"])]
    if args.get("ignore_negative_one"):
        argv.append("--ignore-negative-one")
    argv.append(assert_safe_str(args["interface"]))
    return argv


def build_mdk4(tool, args):
    target_flag_by_mode = {"a": "-a", "d": "-B", "m": "-t", "e": "-t", "x": "-A"}
    interface = assert_safe_str(args["interface"])
    mode = args["mode"]
    argv = [interface, mode]
    if "target" in args:
        flag = target_flag_by_mode.get(mode)
        if flag:
            argv += [flag, assert_safe_str(args["target"])]
        else:
            raise ArgValidationError(
                "mode %r has no typed 'target' flag; use extra_args instead" % mode
            )
    if "channel" in args:
        argv += ["-c", assert_safe_str(args["channel"])]
    if "packets_per_sec" in args:
        argv += ["-s", str(args["packets_per_sec"])]
    return argv


def build_pineap(tool, args):
    command = args["command"]
    if command not in PINEAP_COMMANDS:
        raise ArgValidationError("unknown pineap command: %s" % command)
    argv = [command]
    for a in args.get("args", []):
        argv.append(assert_safe_str(a))
    return argv


def build_macchanger(tool, args):
    action_flag = {
        "show": "-s",
        "ending": "-e",
        "another": "-a",
        "any": "-A",
        "random": "-r",
        "bia": "-b",
        "permanent": "-p",
    }
    action = args["action"]
    argv = []
    if action == "mac":
        if "mac" not in args:
            raise ArgValidationError("action 'mac' requires the 'mac' parameter")
        argv += ["-m", assert_safe_str(args["mac"])]
    else:
        if action not in action_flag:
            raise ArgValidationError("unknown action: %s" % action)
        argv.append(action_flag[action])
    argv.append(assert_safe_str(args["device"]))
    return argv


def build_nmap(tool, args):
    scan_type_flag = {
        "syn": "-sS",
        "connect": "-sT",
        "udp": "-sU",
        "ack": "-sA",
        "null": "-sN",
        "fin": "-sF",
        "xmas": "-sX",
        "ping": "-sn",
        "list": "-sL",
    }
    argv = []
    if "scan_type" in args:
        st = args["scan_type"]
        if st not in scan_type_flag:
            raise ArgValidationError("unknown scan_type: %s" % st)
        argv.append(scan_type_flag[st])
    if "ports" in args:
        argv += ["-p", assert_safe_str(args["ports"])]
    if "top_ports" in args:
        argv += ["--top-ports", str(args["top_ports"])]
    if "timing" in args:
        t = int(args["timing"])
        if not 0 <= t <= 5:
            raise ArgValidationError("timing must be 0-5")
        argv.append("-T%d" % t)
    if args.get("os_detection"):
        argv.append("-O")
    if args.get("service_detection"):
        argv.append("-sV")
    if args.get("aggressive"):
        argv.append("-A")
    if args.get("no_dns"):
        argv.append("-n")
    if "host_timeout" in args:
        argv += ["--host-timeout", assert_safe_str(args["host_timeout"])]
    if "min_rate" in args:
        argv += ["--min-rate", str(args["min_rate"])]
    if "max_rate" in args:
        argv += ["--max-rate", str(args["max_rate"])]
    if "script" in args:
        argv += ["--script", ",".join(assert_safe_str(s) for s in args["script"])]
    targets = args.get("targets") or []
    if not targets:
        raise ArgValidationError("at least one target is required")
    argv += [assert_safe_str(t) for t in targets]
    return argv


def build_scapy(tool, args):
    script_path = assert_safe_str(args["script_path"])
    argv = [script_path]
    for a in args.get("script_args", []):
        argv.append(assert_safe_str(a))
    return argv


def build_iw(tool, args):
    return [assert_safe_str(a) for a in args["args"]]


# ---------------------------------------------------------------------------
# PineAP command allowlist (verified on-device, PineAP 5.0 -- docs/tools/pineap.md)
# ---------------------------------------------------------------------------

PINEAP_COMMANDS = [
    "help", "version", "get_status",
    "karma", "beacon_responses",
    "add_ssid", "add_ssid_file", "del_ssid", "del_ssid_file", "list_ssids",
    "clear_ssids", "list_probes", "capture_ssids",
    "connect_notifications", "disconnect_notifications",
    "broadcast_pool",
    "ssid_filter", "mac_filter", "auto_ssid_filter", "auto_mac_filter",
    "add_filter_ssid", "del_filter_ssid", "clear_filter_ssids",
    "add_filter_mac", "del_filter_mac", "clear_filter_macs",
    "beacon_interval", "beacon_response_interval",
    "set_source", "set_target", "set_interface",
    "logging", "clear_logs",
    "deauth", "ap_channel",
    "run_scan", "pause_scan", "unpause_scan", "stop_scan",
    "inject",
    "pause", "unpause",
    "handshake_capture_start", "handshake_capture_stop",
]

# ---------------------------------------------------------------------------
# THE TOOL TABLE -- single source of truth for tools/list AND execution.
# ---------------------------------------------------------------------------

TOOLS = []


def register_tool(d):
    TOOLS.append(d)
    return d


# --- Info tools (AC6, read-only) -------------------------------------------

register_tool({
    "name": "get_services",
    "mode": "info",
    "handler": tool_get_services,
    "params": [],
    "allow_extra_args": False,
    "description": "List running services: `ps www`, /etc/init.d contents, "
    "and `ubus call system board`. Read-only. Degrades gracefully if a "
    "command is unavailable on this build.",
})

register_tool({
    "name": "list_interfaces",
    "mode": "info",
    "handler": tool_list_interfaces,
    "params": [],
    "allow_extra_args": False,
    "description": "List network interfaces via `ip addr show` and `iw dev` "
    "(mode, SSID, channel, MAC, state). Read-only.",
})

register_tool({
    "name": "list_radios",
    "mode": "info",
    "handler": tool_list_radios,
    "params": [],
    "allow_extra_args": False,
    "description": "List wireless radios/PHYs via `iw phy` and `iw list` "
    "(bands, supported modes, interface combinations). Read-only.",
})

register_tool({
    "name": "get_resources",
    "mode": "info",
    "handler": tool_get_resources,
    "params": [],
    "allow_extra_args": False,
    "description": "Report CPU (/proc/stat), RAM (/proc/meminfo), storage "
    "(`df -h`) and uptime. Read-only.",
})

# --- Job-registry management tools -----------------------------------------

register_tool({
    "name": "job_list",
    "mode": "jobmgmt",
    "handler": tool_job_list,
    "params": [],
    "allow_extra_args": False,
    "description": "List all background jobs (running or finished) started "
    "by *_start tools.",
})

register_tool({
    "name": "job_status",
    "mode": "jobmgmt",
    "handler": tool_job_status,
    "params": [{"name": "job_id", "flag": None, "positional": True,
                "type": "string", "required": True, "desc": "Job id."}],
    "allow_extra_args": False,
    "description": "Get the status of one background job.",
})

register_tool({
    "name": "job_output",
    "mode": "jobmgmt",
    "handler": tool_job_output,
    "params": [
        {"name": "job_id", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Job id."},
        {"name": "max_bytes", "flag": None, "positional": True, "type": "integer",
         "required": False,
         "desc": "Max tail bytes to read (default 64 KiB, capped at 10 MiB)."},
    ],
    "allow_extra_args": False,
    "description": "Read the tail of a background job's captured stdout/stderr.",
})

register_tool({
    "name": "job_stop",
    "mode": "jobmgmt",
    "handler": tool_job_stop,
    "params": [{"name": "job_id", "flag": None, "positional": True,
                "type": "string", "required": True, "desc": "Job id."}],
    "allow_extra_args": False,
    "description": "Stop a background job (SIGTERM, then SIGKILL if needed).",
})

# --- Job-model pentest wrappers ---------------------------------------------

register_tool({
    "name": "airodump_start",
    "mode": "job",
    "binary": "airodump-ng",
    "params": [
        {"name": "write_prefix", "flag": "-w", "type": "string",
         "desc": "Dump file prefix (written under the job dir unless an "
         "absolute path is given)."},
        {"name": "channel", "flag": "-c", "type": "string",
         "desc": "Channel(s) to listen on, e.g. '6' or '1,6,11'."},
        {"name": "band", "flag": "-b", "type": "string", "choices": ["a", "b", "g"],
         "desc": "Band to hop (mutually exclusive with channel)."},
        {"name": "bssid", "flag": "-d", "type": "string", "desc": "Filter: only this BSSID."},
        {"name": "essid", "flag": "-N", "type": "string", "desc": "Filter: only this ESSID."},
        {"name": "output_format", "flag": "--output-format", "type": "string",
         "desc": "Comma list: pcap,ivs,csv,gps,kismet,netxml."},
        {"name": "beacons", "flag": "-e", "type": "boolean", "desc": "Record every beacon frame."},
        {"name": "wps", "flag": "-W", "type": "boolean", "desc": "Show WPS info column."},
        {"name": "update_interval", "flag": "-u", "type": "integer", "desc": "Screen refresh seconds."},
        {"name": "interface", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Monitor-mode interface, e.g. wlan1mon."},
    ],
    "description": "Start airodump-ng: passive 802.11 recon/capture on a "
    "monitor-mode interface. Runs as a background job; use job_status/"
    "job_output/job_stop to manage it.",
})

register_tool({
    "name": "hcxdumptool_start",
    "mode": "job",
    "binary": "hcxdumptool",
    "params": [
        {"name": "interface", "flag": "-i", "type": "string", "required": True,
         "desc": "Interface (hcxdumptool sets monitor mode itself)."},
        {"name": "outfile", "flag": "-o", "type": "string", "required": True,
         "desc": "Output .pcapng file path."},
        {"name": "channels", "flag": "-c", "type": "string",
         "desc": "Channel list, e.g. '1,2,3' (default 1-13)."},
        {"name": "stay_time", "flag": "-t", "type": "integer", "desc": "Seconds per channel before hopping."},
        {"name": "disable_deauthentication", "flag": "--disable_deauthentication", "type": "boolean",
         "desc": "Do NOT send deauth/disassoc frames to clients (recommended default-safe option)."},
        {"name": "disable_client_attacks", "flag": "--disable_client_attacks", "type": "boolean",
         "desc": "Disable the AP-less/client attack."},
        {"name": "disable_ap_attacks", "flag": "--disable_ap_attacks", "type": "boolean",
         "desc": "Disable connected-client/PMKID AP attacks."},
        {"name": "silent", "flag": "--silent", "type": "boolean",
         "desc": "Fully passive: no transmission at all."},
        {"name": "filterlist_ap", "flag": "--filterlist_ap", "type": "string", "desc": "AP MAC filter list file."},
        {"name": "filtermode", "flag": "--filtermode", "type": "integer",
         "desc": "0=ignore (default) 1=protect 2=target-only."},
        {"name": "do_rcascan", "flag": "--do_rcascan", "type": "boolean",
         "desc": "Reconnaissance/injection self-test mode instead of a real capture."},
    ],
    "description": "DANGEROUS by default: hcxdumptool actively associates "
    "with APs and, unless disable_deauthentication/silent is set, sends "
    "deauth/disassoc frames to force handshake recapture. Captures PMKID/"
    "EAPOL material for offline cracking. Background job.",
})

register_tool({
    "name": "aireplay_start",
    "mode": "job",
    "binary": "aireplay-ng",
    "build": build_aireplay,
    "params": [
        {"name": "interface", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Injection-capable monitor-mode interface."},
        {"name": "mode", "flag": None, "type": "string", "required": True,
         "choices": ["deauth", "fakeauth", "interactive", "arpreplay", "chopchop",
                     "fragment", "caffe-latte", "cfrag", "migmode", "test"],
         "desc": "Attack mode (maps to -0.. -9)."},
        {"name": "count", "flag": None, "type": "integer",
         "desc": "deauth: packet count (0=continuous). fakeauth: delay. Default 0."},
        {"name": "bssid", "flag": None, "type": "string", "desc": "Target AP BSSID (-a)."},
        {"name": "client", "flag": None, "type": "string", "desc": "Target client MAC (-c)."},
        {"name": "essid", "flag": None, "type": "string", "desc": "Target SSID (-e)."},
        {"name": "source_mac", "flag": None, "type": "string", "desc": "Spoofed source MAC (-h)."},
        {"name": "deauth_reason_code", "flag": None, "type": "integer", "desc": "Deauth reason code 0-255 (-Z)."},
        {"name": "packets_per_sec", "flag": None, "type": "integer", "desc": "Injection rate (-x)."},
        {"name": "ignore_negative_one", "flag": None, "type": "boolean",
         "desc": "Work around cfg80211 channel-detection quirk."},
    ],
    "description": "DANGEROUS: every mode transmits 802.11 frames and "
    "directly affects real clients/APs in range. mode=deauth with "
    "count=0 is a continuous/unlimited deauth flood. Background job -- "
    "always job_stop it when done.",
})

register_tool({
    "name": "mdk4_start",
    "mode": "job",
    "binary": "mdk4",
    "build": build_mdk4,
    "params": [
        {"name": "interface", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Monitor-mode interface."},
        {"name": "mode", "flag": None, "positional": True, "type": "string", "required": True,
         "choices": ["b", "a", "p", "d", "m", "e", "s", "w", "f", "x"],
         "desc": "Attack mode letter (b=beacon flood, a=auth DoS, p=SSID probe, "
         "d=deauth/disassoc, m=Michael shutdown, e=EAPOL flood, s=mesh, "
         "w=WIDS confusion, f=fuzzer, x=vendor PoC)."},
        {"name": "target", "flag": None, "type": "string",
         "desc": "Target BSSID/station, where the mode has a single typed "
         "target flag (a, d, m, e, x). For other modes use extra_args."},
        {"name": "channel", "flag": None, "type": "string", "desc": "Channel/hop list (-c)."},
        {"name": "packets_per_sec", "flag": None, "type": "integer", "desc": "Rate (-s)."},
    ],
    "description": "DANGEROUS: mdk4 is a transmit/attack tool; nearly every "
    "mode disrupts real devices in range (deauth floods, beacon floods, "
    "auth/EAPOL DoS, WIDS confusion, fuzzing). Runs until stopped -- use "
    "job_stop. Background job.",
})

register_tool({
    "name": "airbase_start",
    "mode": "job",
    "binary": "airbase-ng",
    "params": [
        {"name": "bssid", "flag": "-a", "type": "string", "desc": "Fake AP BSSID."},
        {"name": "channel", "flag": "-c", "type": "integer", "desc": "Channel."},
        {"name": "essid", "flag": "-e", "type": "string", "desc": "Target/advertised ESSID."},
        {"name": "hidden", "flag": "-X", "type": "boolean", "desc": "Hide SSID in beacons."},
        {"name": "respond_all_probes", "flag": "-P", "type": "boolean",
         "desc": "Respond to all probe requests (wildcard AP -- broad impact)."},
        {"name": "wildcard_seconds", "flag": "-C", "type": "integer",
         "desc": "Seconds to beacon wildcard ESSIDs (requires respond_all_probes)."},
        {"name": "caffe_latte", "flag": "-L", "type": "boolean", "desc": "Run the Caffe-Latte WEP attack."},
        {"name": "cfrag", "flag": "-N", "type": "boolean", "desc": "Run the cfrag WEP attack."},
        {"name": "write_prefix", "flag": "-F", "type": "string", "desc": "Write sent/received pcap with this prefix."},
        {"name": "wpa_cipher", "flag": "-z", "type": "integer", "desc": "WPA beacon cipher tag 1-5."},
        {"name": "wpa2_cipher", "flag": "-Z", "type": "integer", "desc": "WPA2 beacon cipher tag 1-5."},
        {"name": "interface", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Monitor-mode interface to transmit from."},
    ],
    "description": "DANGEROUS: creates a rogue/soft AP to attract and attack "
    "real clients (evil-twin, Caffe-Latte, cfrag). respond_all_probes is a "
    "broad, untargeted lure. Background job.",
})

register_tool({
    "name": "tcpdump_start",
    "mode": "job",
    "binary": "tcpdump",
    "params": [
        {"name": "interface", "flag": "-i", "type": "string", "required": True, "desc": "Capture interface."},
        {"name": "write_file", "flag": "-w", "type": "string", "desc": "Write raw packets to this pcap file."},
        {"name": "snaplen", "flag": "-s", "type": "integer", "desc": "Bytes captured per packet (0=default)."},
        {"name": "count", "flag": "-c", "type": "integer", "desc": "Exit after this many packets."},
        {"name": "no_resolve", "flag": "-n", "type": "boolean", "desc": "Don't resolve addresses to names."},
        {"name": "filter_expr", "flag": None, "positional": True, "type": "string",
         "desc": "BPF filter expression, e.g. \"port 8080\"."},
    ],
    "description": "Passive packet capture/analysis (does not transmit). "
    "Background job -- typically used with write_file + job_stop once enough "
    "is captured.",
})

register_tool({
    "name": "horst_start",
    "mode": "job",
    "binary": "horst",
    "params": [
        {"name": "interface", "flag": "-i", "type": "string", "required": True, "desc": "Interface."},
        {"name": "channel", "flag": "-C", "type": "integer", "desc": "Initial channel."},
        {"name": "headless", "flag": "-q", "type": "boolean", "desc": "No UI (use with output_file)."},
        {"name": "output_file", "flag": "-o", "type": "string",
         "desc": "Write per-packet info to this file (use with headless)."},
        {"name": "bssid_filter", "flag": "-B", "type": "string", "desc": "Only show this BSSID."},
    ],
    "description": "Passive 802.11 analyser (never transmits/injects). "
    "Best run headless (headless=true, output_file set) on this device. "
    "Background job.",
})

# --- Synchronous (timeout) pentest wrappers ---------------------------------

register_tool({
    "name": "aircrack_run",
    "mode": "sync",
    "binary": "aircrack-ng",
    "timeout": 120,
    "params": [
        {"name": "mode", "flag": "-a", "type": "string", "choices": ["wep", "wpa"],
         "value_map": {"wep": "1", "wpa": "2"}, "desc": "Force attack mode."},
        {"name": "essid", "flag": "-e", "type": "string", "desc": "Target ESSID."},
        {"name": "bssid", "flag": "-b", "type": "string", "desc": "Target AP BSSID."},
        {"name": "wordlist", "flag": "-w", "type": "string", "desc": "Wordlist path for WPA dictionary attack."},
        {"name": "key_length", "flag": "-n", "type": "integer", "desc": "WEP key length (64/128/152/256/512)."},
        {"name": "input_files", "flag": None, "positional": True, "type": "array",
         "required": True, "desc": "Capture file(s) (.cap/.pcap/.ivs/.hccapx)."},
    ],
    "description": "Offline key-recovery against a capture file (never "
    "opens a wireless interface; not disruptive). Synchronous with timeout.",
})

register_tool({
    "name": "nmap_run",
    "mode": "sync",
    "binary": "nmap",
    "timeout": 120,
    "build": build_nmap,
    "params": [
        {"name": "scan_type", "flag": None, "type": "string",
         "choices": ["syn", "connect", "udp", "ack", "null", "fin", "xmas", "ping", "list"],
         "desc": "Scan technique."},
        {"name": "ports", "flag": None, "type": "string", "desc": "Port spec, e.g. '22,80,443' or '1-1000'."},
        {"name": "top_ports", "flag": None, "type": "integer", "desc": "Scan the N most common ports."},
        {"name": "timing", "flag": None, "type": "integer", "desc": "Timing template 0 (paranoid) - 5 (insane)."},
        {"name": "os_detection", "flag": None, "type": "boolean", "desc": "Enable OS detection (-O)."},
        {"name": "service_detection", "flag": None, "type": "boolean", "desc": "Enable version detection (-sV)."},
        {"name": "aggressive", "flag": None, "type": "boolean", "desc": "-A: OS+version+default scripts+traceroute."},
        {"name": "no_dns", "flag": None, "type": "boolean", "desc": "Never do reverse DNS (-n)."},
        {"name": "host_timeout", "flag": None, "type": "string", "desc": "Give up on a slow host after this long."},
        {"name": "min_rate", "flag": None, "type": "integer", "desc": "Minimum packets/sec."},
        {"name": "max_rate", "flag": None, "type": "integer", "desc": "Maximum packets/sec."},
        {"name": "script", "flag": None, "type": "array",
         "desc": "NSE script names/categories. NOTE: this build may lack the "
         "full NSE library -- verify availability before relying on it."},
        {"name": "targets", "flag": None, "type": "array", "required": True,
         "desc": "Target host(s)/CIDR(s)."},
    ],
    "description": "Network discovery / port scanning. -O/-A/-sS and high "
    "rates are fingerprintable/intrusive; script=dos/vuln categories can "
    "destabilize targets. Synchronous with timeout.",
})

register_tool({
    "name": "arp_scan_run",
    "mode": "sync",
    "binary": "arp-scan",
    "timeout": 60,
    "params": [
        {"name": "interface", "flag": "-I", "type": "string", "desc": "Interface to use."},
        {"name": "localnet", "flag": "-l", "type": "boolean", "desc": "Scan the whole local network of the interface."},
        {"name": "plain", "flag": "--plain", "type": "boolean", "desc": "One line per responding host, no header/footer."},
        {"name": "retry", "flag": "-r", "type": "integer", "desc": "Attempts per host (default 2)."},
        {"name": "timeout_ms", "flag": "-t", "type": "integer", "desc": "Per-host initial wait, ms."},
        {"name": "bandwidth", "flag": "-B", "type": "string", "desc": "Outbound bandwidth cap, e.g. '256K'."},
        {"name": "targets", "flag": None, "positional": True, "type": "array",
         "desc": "Target host(s)/CIDR(s) (omit if localnet=true)."},
    ],
    "description": "Layer-2 ARP host discovery on the local segment. "
    "Note: this build has no vendor-OUI database, so vendor names won't "
    "resolve. Synchronous with timeout.",
})

register_tool({
    "name": "reaver_run",
    "mode": "sync",
    "binary": "reaver",
    "timeout": 180,
    "params": [
        {"name": "interface", "flag": "-i", "type": "string", "required": True, "desc": "Monitor-mode interface."},
        {"name": "bssid", "flag": "-b", "type": "string", "required": True, "desc": "Target AP BSSID."},
        {"name": "essid", "flag": "-e", "type": "string", "desc": "Target ESSID (needed if cloaked)."},
        {"name": "channel", "flag": "-c", "type": "integer", "desc": "Fix to this channel."},
        {"name": "pin", "flag": "-p", "type": "string", "desc": "Use a specific WPS PIN."},
        {"name": "max_attempts", "flag": "-g", "type": "integer", "desc": "Stop after N PIN attempts."},
        {"name": "delay", "flag": "-d", "type": "integer", "desc": "Seconds between PIN attempts."},
        {"name": "lock_delay", "flag": "-l", "type": "integer", "desc": "Wait time when AP WPS-locks."},
        {"name": "fail_wait", "flag": "-x", "type": "integer", "desc": "Sleep after repeated unexpected failures."},
        {"name": "pixie_dust", "flag": "-K", "type": "boolean", "desc": "Run the offline Pixie Dust attack."},
        {"name": "ignore_locks", "flag": "-L", "type": "boolean",
         "desc": "Keep trying even when the AP reports WPS locked (more disruptive)."},
        {"name": "eap_terminate", "flag": "-E", "type": "boolean", "desc": "Send EAP-FAIL to end each session."},
    ],
    "description": "DANGEROUS/noisy: actively associates and brute-forces "
    "the AP's WPS PIN; can lock the AP's WPS function or trigger IDS/IPS. "
    "Synchronous with a server-enforced timeout (WPS brute-force can "
    "otherwise run for hours) -- use timeout_sec / max_attempts to bound it.",
})

register_tool({
    "name": "wash_scan",
    "mode": "sync",
    "binary": "wash",
    "timeout": 60,
    "params": [
        {"name": "interface", "flag": "-i", "type": "string", "desc": "Monitor-mode interface (live survey)."},
        {"name": "input_file", "flag": "-f", "type": "string", "desc": "Read from a saved pcap instead of live."},
        {"name": "scan", "flag": "-s", "type": "boolean",
         "desc": "Active scan: sends probe requests (more intrusive than default survey)."},
        {"name": "channel", "flag": "-c", "type": "integer", "desc": "Channel to listen on."},
        {"name": "use_json", "flag": "-j", "type": "boolean", "desc": "Emit extended WPS info as JSON."},
    ],
    "description": "Survey nearby WPS-enabled APs. Default mode is passive; "
    "scan=true actively probes every candidate AP. Synchronous with timeout.",
})

register_tool({
    "name": "pixiewps_run",
    "mode": "sync",
    "binary": "pixiewps",
    "timeout": 60,
    "params": [
        {"name": "pke", "flag": "--pke", "type": "string", "required": True, "desc": "Enrollee public key."},
        {"name": "pkr", "flag": "--pkr", "type": "string", "required": True, "desc": "Registrar public key."},
        {"name": "e_hash1", "flag": "--e-hash1", "type": "string", "required": True, "desc": "Enrollee hash 1."},
        {"name": "e_hash2", "flag": "--e-hash2", "type": "string", "required": True, "desc": "Enrollee hash 2."},
        {"name": "authkey", "flag": "--authkey", "type": "string", "required": True, "desc": "Auth session key."},
        {"name": "e_nonce", "flag": "--e-nonce", "type": "string", "required": True, "desc": "Enrollee nonce."},
        {"name": "r_nonce", "flag": "--r-nonce", "type": "string", "desc": "Registrar nonce."},
        {"name": "e_bssid", "flag": "--e-bssid", "type": "string", "desc": "Enrollee (AP) BSSID."},
        {"name": "force", "flag": "--force", "type": "boolean", "desc": "Brute-force the full date range in mode 3."},
    ],
    "description": "Offline WPS Pixie Dust PIN recovery from captured "
    "handshake values (reaver -K usually supplies these). Not disruptive "
    "by itself -- pure local computation. Synchronous with timeout.",
})

register_tool({
    "name": "hcx_convert",
    "mode": "sync",
    "binary": "hcxpcapngtool",
    "timeout": 60,
    "params": [
        {"name": "output_22000", "flag": "-o", "type": "string", "desc": "Output hashcat mode-22000 hash file."},
        {"name": "essid_wordlist", "flag": "-E", "type": "string", "desc": "Output ESSID wordlist."},
        {"name": "csv", "flag": "--csv", "type": "string", "desc": "Output AP info as tab-delimited CSV."},
        {"name": "convert_all", "flag": "--all", "type": "boolean",
         "desc": "Keep all possible hashes per target, not just the best one."},
        {"name": "input_files", "flag": None, "positional": True, "type": "array",
         "required": True, "desc": "Input .pcapng/.pcap/.cap file(s) (hcxdumptool output)."},
    ],
    "description": "Convert hcxdumptool captures into hashcat/John formats "
    "(hcxpcapngtool). Pure file processing, no interface use. Synchronous "
    "with timeout.",
})

register_tool({
    "name": "macchanger_run",
    "mode": "sync",
    "binary": "macchanger",
    "timeout": 30,
    "build": build_macchanger,
    "params": [
        {"name": "device", "flag": None, "positional": True, "type": "string",
         "required": True, "desc": "Interface, e.g. wlan1."},
        {"name": "action", "flag": None, "type": "string", "required": True,
         "choices": ["show", "ending", "another", "any", "random", "bia", "permanent", "mac"],
         "desc": "show=-s, ending=-e, another=-a, any=-A, random=-r, bia=-b, "
         "permanent=-p, mac=use the 'mac' parameter with -m."},
        {"name": "mac", "flag": None, "type": "string", "desc": "Specific MAC to set (required if action=mac)."},
    ],
    "description": "View/spoof an interface's MAC address. Changing the MAC "
    "of an interface in active use by another job will disrupt that job. "
    "Synchronous with timeout.",
})

register_tool({
    "name": "iw_run",
    "mode": "sync",
    "binary": "iw",
    "timeout": 30,
    "build": build_iw,
    "allow_extra_args": False,
    "params": [
        {"name": "args", "flag": None, "type": "array", "required": True,
         "desc": "Full argument list after 'iw', e.g. [\"dev\"], "
         "[\"dev\",\"wlan1mon\",\"scan\"], or "
         "[\"phy\",\"phy0\",\"interface\",\"add\",\"wlan1mon\",\"type\",\"monitor\"]."},
    ],
    "description": "Run `iw` (nl80211 wireless config/inspection tool). "
    "'iw dev <if> scan' transmits probe requests; 'interface add/del' and "
    "'reg set' change device/regulatory state -- use carefully, can disrupt "
    "PineAP's own radio use. Synchronous with timeout.",
})

register_tool({
    "name": "scapy_run",
    "mode": "sync",
    "binary": "python3",
    "timeout": 120,
    "build": build_scapy,
    "params": [
        {"name": "script_path", "flag": None, "type": "string", "required": True,
         "desc": "Path to a prepared Python/Scapy script on the device. "
         "Executed as `python3 <script_path>` -- never arbitrary stdin."},
        {"name": "script_args", "flag": None, "type": "array",
         "desc": "Arguments passed through to the script (sys.argv)."},
    ],
    "description": "DANGEROUS depending on script contents: runs a provided "
    "Scapy Python script file, which may craft/send arbitrary 802.11 frames "
    "(forged beacons, deauth, etc.) if the script does so. Synchronous "
    "with timeout.",
})

# --- PineAP wrapper (reviewer addition -- see README) -----------------------

register_tool({
    "name": "pineap_run",
    "mode": "sync",
    "binary": "pineap",
    "timeout": 30,
    "build": build_pineap,
    "allow_extra_args": True,
    "params": [
        {"name": "command", "flag": None, "type": "string", "required": True,
         "choices": PINEAP_COMMANDS,
         "desc": "PineAP 5.0 subcommand (verified on-device via `pineap help`)."},
        {"name": "args", "flag": None, "type": "array",
         "desc": "Positional arguments for the command, e.g. deauth: "
         "[mac, bssid, channel, multiplier]; add_ssid: [ssid]; "
         "run_scan: [duration_sec, frequencies, auto_handshake_capture]."},
    ],
    "description": "Hak5 PineAP engine CLI (invoked as `pineap <command> "
    "[args]`, no config-file argument on this build). Requires pineapd "
    "running (get_status/help/version work without it). "
    "DANGEROUS commands: deauth (transmits deauth frames), karma "
    "(impersonates probed SSIDs), broadcast_pool (beacons the SSID pool), "
    "inject (raw frame injection), handshake_capture_start (targeted "
    "capture, usually paired with deauth). Synchronous with timeout.",
})


# ---------------------------------------------------------------------------
# Finalize: binary allowlist + name index
# ---------------------------------------------------------------------------

for _tool in TOOLS:
    if "binary" in _tool:
        ALLOWED_BINARIES.add(_tool["binary"])
    _tool.setdefault("params", [])
    _tool.setdefault("allow_extra_args", True)

TOOLS_BY_NAME = {t["name"]: t for t in TOOLS}

JOBMGMT_HANDLERS = {
    "job_list": tool_job_list,
    "job_status": tool_job_status,
    "job_output": tool_job_output,
    "job_stop": tool_job_stop,
}


def mcp_tools_list():
    out = []
    for t in TOOLS:
        out.append({
            "name": t["name"],
            "description": t["description"],
            "inputSchema": tool_input_schema(t),
        })
    return out


def text_result(text, is_error=False):
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def call_tool(name, arguments):
    """Execute one tool. Returns an MCP tools/call `result` object.
    Never raises -- all failures become isError:true text content."""
    tool = TOOLS_BY_NAME.get(name)
    if tool is None:
        raise ArgValidationError("unknown tool: %s" % name)

    arguments = arguments or {}
    mode = tool["mode"]
    try:
        if mode == "info" or mode == "jobmgmt":
            validate_arguments(tool, arguments)
            result = tool["handler"](tool, arguments)
            return text_result(json.dumps(result, indent=2), is_error=not result.get("ok", True))
        if mode == "sync":
            validate_arguments(tool, arguments)
            result = run_sync_tool(tool, arguments)
            return text_result(json.dumps(result, indent=2), is_error=not result.get("ok", False))
        if mode == "job":
            validate_arguments(tool, arguments)
            job_id = start_job_tool(tool, arguments)
            return text_result(json.dumps({"ok": True, "job_id": job_id}, indent=2))
        raise ArgValidationError("tool %s has unknown mode %s" % (name, mode))
    except ArgValidationError:
        raise  # propagated as a JSON-RPC protocol error (pre-execution reject)
    except RuntimeError as e:
        return text_result(str(e), is_error=True)
    except Exception as e:  # noqa: BLE001 -- the server must never crash
        return text_result("internal error: %s: %s" % (type(e).__name__, e), is_error=True)


# ---------------------------------------------------------------------------
# JSON-RPC 2.0 dispatch
# ---------------------------------------------------------------------------


def jsonrpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def jsonrpc_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def handle_jsonrpc(body):
    """Returns (response_dict_or_None, http_status). None body => 202 (notification)."""
    try:
        req = json.loads(body)
    except (ValueError, TypeError):
        return jsonrpc_error(None, -32700, "parse error"), 400

    if not isinstance(req, dict):
        return jsonrpc_error(None, -32600, "invalid request"), 400

    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    is_notification = "id" not in req

    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "capabilities": {"tools": {}},
        }
        return (None, 202) if is_notification else (jsonrpc_result(req_id, result), 200)

    if method == "notifications/initialized":
        return None, 202

    if is_notification:
        # Unknown notification: per JSON-RPC, notifications get no response.
        return None, 202

    if method == "tools/list":
        return jsonrpc_result(req_id, {"tools": mcp_tools_list()}), 200

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments")
        if not isinstance(name, str):
            return jsonrpc_error(req_id, -32602, "invalid params: 'name' required"), 200
        try:
            result = call_tool(name, arguments)
            return jsonrpc_result(req_id, result), 200
        except ArgValidationError as e:
            return jsonrpc_error(req_id, -32602, "invalid params: %s" % e), 200
        except Exception as e:  # noqa: BLE001
            return jsonrpc_error(req_id, -32603, "internal error: %s" % e), 200

    return jsonrpc_error(req_id, -32601, "method not found: %s" % method), 200


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

TOKEN_BYTES = b""


def load_token(token_file):
    with open(token_file, "r") as f:
        return f.read().strip().encode("utf-8")


class MCPHandler(BaseHTTPRequestHandler):
    server_version = "mcpd/" + SERVER_VERSION
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # quieter default logging
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, status, obj):
        body = b"" if obj is None else json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _check_auth(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return False
        presented = auth[len("Bearer "):].strip().encode("utf-8")
        return hmac.compare_digest(presented, TOKEN_BYTES)

    def do_GET(self):
        self._send_json(405, {"error": "method not allowed; use POST /mcp"})

    def do_POST(self):
        if self.path != "/mcp":
            self._send_json(404, {"error": "not found"})
            return

        # D1: auth is checked BEFORE the request body is even read, so an
        # unauthenticated caller cannot make us buffer an arbitrary body into
        # RAM (this device has ~148MB free and no swap). Auth needs only the
        # headers. We close the connection on reject so a leftover unread body
        # can't desync the next keep-alive request.
        if not self._check_auth():
            self.close_connection = True
            self._send_json(401, {"error": "unauthorized"})
            return

        length = int(self.headers.get("Content-Length", 0) or 0)
        if length < 0 or length > MAX_REQUEST_BODY:
            self.close_connection = True
            self._send_json(413, {"error": "request body too large"})
            return
        body = self.rfile.read(length) if length else b""

        response, status = handle_jsonrpc(body)
        self._send_json(status, response)


def build_server(bind, port, use_tls, certfile, keyfile):
    httpd = ThreadingHTTPServer((bind, port), MCPHandler)
    if use_tls:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=certfile, keyfile=keyfile)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    return httpd


def main(argv=None):
    global TOKEN_BYTES, JOB_DIR

    parser = argparse.ArgumentParser(description="WiFi Pineapple MCP server (stdlib only)")
    parser.add_argument("--no-tls", action="store_true",
                         help="Serve plain HTTP instead of HTTPS. ONLY for local "
                              "smoke testing -- the device always runs TLS.")
    parser.add_argument("--bind", default=os.environ.get("MCPD_BIND", DEFAULT_BIND))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCPD_PORT", DEFAULT_PORT)))
    parser.add_argument("--token-file", default=os.environ.get("MCPD_TOKEN_FILE", DEFAULT_TOKEN_FILE))
    parser.add_argument("--cert", default=os.environ.get("MCPD_CERT", DEFAULT_CERT))
    parser.add_argument("--key", default=os.environ.get("MCPD_KEY", DEFAULT_KEY))
    parser.add_argument("--job-dir", default=os.environ.get("MCPD_JOB_DIR", DEFAULT_JOB_DIR))
    args = parser.parse_args(argv)

    JOB_DIR = args.job_dir
    os.makedirs(JOB_DIR, exist_ok=True)

    try:
        TOKEN_BYTES = load_token(args.token_file)
    except OSError as e:
        sys.stderr.write("FATAL: cannot read token file %s: %s\n" % (args.token_file, e))
        return 1
    if not TOKEN_BYTES:
        sys.stderr.write("FATAL: token file %s is empty\n" % args.token_file)
        return 1

    try:
        httpd = build_server(args.bind, args.port, not args.no_tls, args.cert, args.key)
    except (OSError, ssl.SSLError) as e:
        sys.stderr.write("FATAL: cannot start server: %s\n" % e)
        return 1

    scheme = "http" if args.no_tls else "https"
    sys.stderr.write(
        "mcpd listening on %s://%s:%d/mcp (tls=%s, jobs=%s)\n"
        % (scheme, args.bind, args.port, not args.no_tls, JOB_DIR)
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


JOB_DIR = DEFAULT_JOB_DIR

if __name__ == "__main__":
    sys.exit(main())
