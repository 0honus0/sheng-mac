"""Opt in to sheng's launchd override on the normal macOS entry only."""
import re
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
