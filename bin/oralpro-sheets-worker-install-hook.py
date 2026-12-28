#!/usr/bin/env python3
"""Reinserisce il PreToolUse del worker dopo che il launcher ricopia settings.json."""
from __future__ import annotations

import json
import os
import sys

CMD = "python3 /Users/ppezz/claude-local/bin/oralpro-sheets-worker-guard.py"
STOP = "python3 /Users/ppezz/claude-local/bin/oralpro-sheets-worker-stop.py"
ENTRY = {"matcher": "Bash|Read|Grep|Glob", "hooks": [{"type": "command", "command": CMD}]}
STOP_ENTRY = {"matcher": "", "hooks": [{"type": "command", "command": STOP}]}


def install(path: str) -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    hooks = data.setdefault("hooks", {})
    pre = hooks.setdefault("PreToolUse", [])
    pre = [h for h in pre if CMD not in json.dumps(h)]
    pre.append(ENTRY)
    hooks["PreToolUse"] = pre
    stop = hooks.setdefault("Stop", [])
    stop = [h for h in stop if STOP not in json.dumps(h)]
    stop.append(STOP_ENTRY)
    hooks["Stop"] = stop
    perms = data.setdefault("permissions", {})
    perms["defaultMode"] = "dontAsk"
    allow = perms.setdefault("allow", [])
    for rule in (
        "Bash(sheets-fmt:*)",
        "Bash(oralpro-crm-unique:*)",
        "Bash(sheets-set:*)",
        "Bash(oralpro-fix-report:*)",
        "Bash(/Users/ppezz/.local/bin/sheets-fmt:*)",
        "Bash(/Users/ppezz/.local/bin/oralpro-crm-unique:*)",
        "Bash(/Users/ppezz/.local/bin/sheets-set:*)",
        "Bash(/Users/ppezz/.local/bin/oralpro-fix-report:*)",
        "mcp__roma-agent__*",
    ):
        if rule not in allow:
            allow.append(rule)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.chmod(tmp, os.stat(path).st_mode & 0o777)
    os.replace(tmp, path)


def main() -> None:
    for path in sys.argv[1:]:
        install(path)


if __name__ == "__main__":
    main()
