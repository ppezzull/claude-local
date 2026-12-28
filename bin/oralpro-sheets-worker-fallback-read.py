#!/usr/bin/env python3
"""Fallback di sola lettura per il bridge oralpro-sheets-worker.

uso: oralpro-sheets-worker-fallback-read.py PROMPT STREAM.jsonl

Il modello su crafthost a volte scrive il comando in un blocco ```bash come testo
invece di chiamare il tool Bash; lo stop hook lo rimanda indietro, ma dopo 5 rifiuti
il giro finisce senza comandi (exit 4, "could not finish"). Giri del 25 dic 02:37 e
04:32 CET su ORAL-7 (Diodati).

Se il giro e' finito senza nessun comando foglio riuscito e il blocco Comando attuale
chiede sola lettura, il bridge esegue lui i comandi di lettura chiesti
(oralpro-fix-report ID / oralpro-crm-unique ID / sheets-fmt ID ...), mai con --write
o sheets-set, e aggiunge allo stream le righe tool_use/tool_result come se fossero
state chiamate dal modello, cosi' check-run e roma-ensure-post pubblicano l'output
vero. Non esegue mai oralpro-roma-risultati e non tocca il body.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

SID_RE = re.compile(r"[A-Za-z0-9_-]{40,50}")
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
HEADING_RE = re.compile(r"(?:\\n|\n)## ")
READ_ONLY_RE = re.compile(
    r"non\s+scrivere|senza\s+`{0,2}--write|sol[ao]\s+lettura|nessuna\s+scrittura"
    r"|non\s+modificare\s+i\s+fogli|\bread[- ]?only\b|\bNO\s+`{0,2}--write",
    re.I,
)
NEGATED_WRITE_RE = re.compile(
    r"(?:senza|non|no|niente|mai|vietat\w*)\s+(?:usare\s+|usare\s+`{0,2})?`{0,2}(?:--write|sheets-set)`{0,2}",
    re.I,
)
ALLOWED_READ = ("oralpro-fix-report", "oralpro-crm-unique", "sheets-fmt")
SAFE_FLAGS = {"--escludi-test", "--title", "--tabs", "--formula", "--compact"}
LITERAL_RE = re.compile(
    r"\b(sheets-fmt|oralpro-crm-unique|oralpro-fix-report|sheets-set)\s+`?([A-Za-z0-9_-]{40,50})`?([^\n`]*)"
)


def is_sid(x: str) -> bool:
    return bool(
        SID_RE.fullmatch(x)
        and not UUID_RE.fullmatch(x)
        and any(c.isdigit() for c in x)
        and any(c.isupper() for c in x)
    )


def comando_section(prompt: str) -> str:
    start = prompt.find("## Comando attuale")
    if start < 0:
        return ""
    rest = prompt[start + len("## Comando attuale"):]
    nxt = HEADING_RE.search(rest)
    return rest[: nxt.start() if nxt else len(rest)]


def stream_has_success(path: str) -> bool:
    try:
        lines = open(path, errors="replace").read().splitlines()
    except OSError:
        return False
    uses: dict[str, str] = {}
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        msg = row.get("message") if isinstance(row.get("message"), dict) else row
        content = msg.get("content") if isinstance(msg, dict) else None
        parts = content if isinstance(content, list) else []
        for part in parts:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and part.get("name") == "Bash":
                cmd = str((part.get("input") or {}).get("command") or "").strip()
                tok = cmd.split()[0].rsplit("/", 1)[-1] if cmd.split() else ""
                if tok in ALLOWED_READ + ("sheets-set",) and part.get("id"):
                    uses[str(part["id"])] = cmd
            if part.get("type") == "tool_result" and str(part.get("tool_use_id") or "") in uses:
                if not part.get("is_error"):
                    return True
    return False


def planned_commands(section: str) -> list[list[str]]:
    """Comandi di lettura da eseguire, uno per ID, dal blocco Comando attuale."""
    out: list[list[str]] = []
    seen: set[str] = set()
    # 1) righe in forma letterale aggiunte dal bridge
    lit = section.find("Comandi da eseguire (forma letterale):")
    sources = []
    if lit >= 0:
        sources.append(section[lit:])
    sources.append(section[:lit] if lit >= 0 else section)
    for src in sources:
        for m in LITERAL_RE.finditer(src):
            name, sid, tail = m.group(1).lower(), m.group(2), m.group(3)
            if name == "sheets-set" or not is_sid(sid) or sid in seen:
                continue
            try:
                extra = shlex.split(tail.replace("--", " --").replace("  --", " --"))
            except ValueError:
                extra = tail.split()
            if "--write" in extra:
                continue
            args = [name, sid]
            if name == "sheets-fmt":
                rest = [a for a in extra if a in SAFE_FLAGS or "!" in a]
                if not rest:
                    continue
                args += rest
            elif "--escludi-test" in extra:
                args.append("--escludi-test")
            # Diagnosi di sola lettura: sempre compact come fa la guardia (26 dic 2026).
            # Solo oralpro-fix-report: crm-unique non prende questo flag.
            if name == "oralpro-fix-report":
                args.append("--compact")
            out.append(args)
            seen.add(sid)
    if out:
        return out
    # 2) richiesta in linguaggio naturale: scegli il tool nominato nel blocco
    tools = {t.lower() for t in re.findall(r"\b(sheets-fmt|oralpro-crm-unique|oralpro-fix-report)\b", section)}
    tool = "oralpro-fix-report" if "oralpro-fix-report" in tools or not tools else sorted(tools)[0]
    if tool == "sheets-fmt":
        return []
    for sid in SID_RE.findall(section):
        if is_sid(sid) and sid not in seen:
            out.append([tool, sid])
            seen.add(sid)
    return out


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    prompt_path, stream_path = sys.argv[1:3]
    try:
        prompt = open(prompt_path, encoding="utf-8").read()
    except OSError as exc:
        print(f"fallback-read: {exc}", file=sys.stderr)
        return 1
    if stream_has_success(stream_path):
        return 0
    section = comando_section(prompt)
    if not section:
        print("fallback-read: Comando attuale assente, nessun fallback", file=sys.stderr)
        return 0
    if not READ_ONLY_RE.search(section):
        print("fallback-read: il comando non e' di sola lettura, nessun fallback", file=sys.stderr)
        return 0
    if re.search(r"--write|\bsheets-set\b", NEGATED_WRITE_RE.sub(" ", section), re.I):
        print("fallback-read: scrittura chiesta nel comando, nessun fallback", file=sys.stderr)
        return 0
    cmds = planned_commands(section)
    if not cmds:
        print("fallback-read: nessun comando di lettura riconosciuto", file=sys.stderr)
        return 0
    env = dict(os.environ)
    env["PATH"] = os.path.expanduser("~/.local/bin") + ":/opt/homebrew/bin:" + env.get("PATH", "")
    rows = []
    ran = 0
    for i, args in enumerate(cmds, 1):
        assert "--write" not in args and args[0] in ALLOWED_READ
        cmd = " ".join(shlex.quote(a) for a in args)
        print(f"fallback-read: eseguo in sola lettura: {cmd}", file=sys.stderr)
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=240, env=env)
            text = p.stdout if p.returncode == 0 else f"Exit code {p.returncode}\n{p.stdout}{p.stderr}"
            err = p.returncode != 0
        except (OSError, subprocess.TimeoutExpired) as exc:
            text, err = f"Exit code 1\n{exc}", True
        tid = f"fallback_read_{i}"
        rows.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": cmd}}]},
            "fallback_read": True})
        rows.append({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "content": text, "is_error": err}]},
            "fallback_read": True})
        if not err:
            ran += 1
    with open(stream_path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"fallback-read: comandi di lettura riusciti {ran}/{len(cmds)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
