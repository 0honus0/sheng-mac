"""Preserve the upstream macOS menu and optionally enable SSH on normal boots."""
from pathlib import Path
import re
import sys
import tomllib


def enable_ssh(block):
    # UniXNU-sheng #120 regenerates disabled.plist at each boot. A change
    # made in Sharing settings alone is lost on the next boot.
    entry = tomllib.loads(block)
    if (entry.get("id"), entry.get("type")) != ("xnu", "xnu"):
        raise ValueError("Expected the normal macOS entry")
    args = entry["args"]
    if not args.isascii() or "data-reset" in args:
        raise ValueError("Unexpected boot arguments")
    job = "com.openssh.sshd"
    tokens = args.split()
    if any(job in t[13:].split(",") for t in tokens if t.startswith("disable-jobs=")):
        raise ValueError("SSH is explicitly disabled")
    matches = [t for t in tokens if t.startswith("enable-jobs=")]
    if len(matches) > 1:
        raise ValueError("Ambiguous launch policy")
    jobs = matches[0].split("=", 1)[1].split(",") if matches else []
    if job not in jobs:
        jobs.append(job)
    value = ",".join(jobs)
    if len(value) >= 200 or not re.fullmatch(r"[a-zA-Z0-9.-]+(,[a-zA-Z0-9.-]+)*", value):
        raise ValueError("Invalid launch policy")
    flag = "enable-jobs=" + value
    updated = args.replace(matches[0], flag) if matches else args.rstrip() + " " + flag
    if len(updated) > 995:
        raise ValueError("Review boot argument length")
    result = block.replace('"' + args + '"', '"' + updated + '"', 1)
    if tomllib.loads(result) != dict(entry, args=updated):
        raise ValueError("Unexpected TOML format")
    return result


def configure_menu(text, remote_login):
    original = tomllib.loads(text)
    entries = original["entry"]
    if original["boot"]["default"] != "xnu" or [e["id"] for e in entries] != [
        "xnu", "install", "reset", "shutdown"
    ]:
        raise ValueError("Review upstream macOS menu changes")
    daily, install, restart, shutdown = entries
    if daily["type"] != "xnu" or "data-reset" in daily["args"] or "confirm_args" in daily:
        raise ValueError("Unsafe default boot entry")
    if not (install.get("confirm", "").strip() and install.get("confirm_titles")
            and len(install["confirm_titles"]) == len(install["confirm_args"])
            and "data-reset" not in install["args"]
            and (restart.get("action"), shutdown.get("action")) == ("reset", "shutdown")):
        raise ValueError("Review upstream Data confirmation and power actions")
    if not remote_login:
        return text
    # Keep upstream titles, timeout, confirmation and all other entries byte-for-byte.
    blocks = text.split("[[entry]]", 2)
    blocks[1] = enable_ssh(blocks[1])
    result = "[[entry]]".join(blocks)
    daily["args"] = tomllib.loads(blocks[1])["args"]
    if tomllib.loads(result) != original:
        raise ValueError("Unexpected change outside the daily boot arguments")
    return result


if __name__ == "__main__":
    path, flag = sys.argv[1:]
    if flag not in ("true", "false"):
        raise SystemExit("Expected true or false for remote_login")
    menu = Path(path)
    text = menu.read_bytes().decode("utf-8")
    result = configure_menu(text, flag == "true")
    if result != text:
        menu.write_bytes(result.encode("utf-8"))
    print("Verified upstream macOS menu, timeout", tomllib.loads(result)["boot"]["timeout"])
