"""Billcraft's opt-in SessionStart handler. Python 3.10+ and Git. No project writes."""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home().resolve()
HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
STATE = HOME / ".agents" / "billcraft-portable"
FOCUS = {
    "app": "billcraft-flutter",
    "design": "billcraft-ui",
    "guide": "billcraft-packaging",
}
SOURCES = {
    "billcraft": ("TEEJORAM/Billcraft", "main", ".agents/skills"),
    "flutter": ("flutter/agent-plugins", "HEAD", "skills"),
    "dart": ("dart-lang/skills", "HEAD", "skills"),
    "superpowers": ("obra/superpowers", "HEAD", "skills"),
    "rust": ("leonardomso/rust-skills", "HEAD", "."),
    "codeguard": ("project-codeguard/rules", "HEAD", "skills/software-security"),
    "cloudflare": ("cloudflare/security-audit-skill", "HEAD", "skills/security-audit"),
}
# Only these existing families can become native skills. New skill names need review.
NATIVE = {
    "superpowers": [
        "brainstorming",
        "diagnosing-superpowers",
        "dispatching-parallel-agents",
        "executing-plans",
        "finishing-a-development-branch",
        "receiving-code-review",
        "requesting-code-review",
        "subagent-driven-development",
        "systematic-debugging",
        "test-driven-development",
        "using-git-worktrees",
        "using-superpowers",
        "verification-before-completion",
        "writing-plans",
        "writing-skills",
    ],
    "flutter": [
        "flutter-add-integration-test",
        "flutter-add-widget-preview",
        "flutter-add-widget-test",
        "flutter-apply-architecture-best-practices",
        "flutter-build-responsive-layout",
        "flutter-fix-layout-issues",
        "flutter-implement-json-serialization",
        "flutter-setup-declarative-routing",
        "flutter-setup-localization",
        "flutter-use-http-package",
    ],
    "dart": [
        "dart-add-unit-test",
        "dart-build-cli-app",
        "dart-collect-coverage",
        "dart-fix-runtime-errors",
        "dart-generate-test-mocks",
        "dart-migrate-to-checks-package",
        "dart-resolve-package-conflicts",
        "dart-run-static-analysis",
        "dart-setup-ffi-assets",
        "dart-use-doc-examples",
        "dart-use-ffigen",
        "dart-use-path-package",
        "dart-use-pattern-matching",
        "dart-use-primary-constructors",
        "dart-write-documentation",
    ],
}
PLUGINS = {
    ".claude/plugins/cache/claude-plugins-official/superpowers": ".claude-plugin/plugin.json",
    ".codex/plugins/cache/openai-curated/superpowers": ".codex-plugin/plugin.json",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plain(data):
    return data.decode("utf-8-sig").replace("\r\n", "\n").strip()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def confined(path):
    if (
        path.resolve() != path
        or not path.is_relative_to(HOME)
        or path.is_relative_to(ROOT)
    ):
        raise ValueError("Redirected destination")
    return path


@contextlib.contextmanager
def lock():
    confined(STATE).mkdir(mode=0o700, parents=True, exist_ok=True)
    with confined(STATE / "lock").open("a+b") as f:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def git(cwd, *args, stdin=None, timeout=20):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    return subprocess.run(
        [
            "git",
            "-c",
            "core.hooksPath=" + str(STATE / "no-hooks"),
            "-c",
            "protocol.allow=never",
            "-c",
            "protocol.https.allow=always",
            *args,
        ],
        cwd=cwd,
        env=env,
        timeout=timeout,
        check=True,
        input=stdin or b"",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def fetch(key, ref=None):
    repo, default, _ = SOURCES[key]
    url = "https://github.com/" + repo + ".git"
    store = confined(STATE / (key + ".git"))
    if not store.is_dir():
        with tempfile.TemporaryDirectory(dir=STATE) as tmp:
            args = ["clone", "--bare", "--depth=1", "--no-tags", "--single-branch"]
            if default != "HEAD":
                args += ["--branch", default]
            git(STATE, *args, url, str(Path(tmp) / "repo"), timeout=35)
            (Path(tmp) / "repo").rename(store)
        head = "HEAD"
    else:
        head = "FETCH_HEAD"
    if head == "FETCH_HEAD" or ref:
        git(
            store,
            "fetch",
            "--no-tags",
            "--no-recurse-submodules",
            "--depth=1",
            url,
            ref or default,
        )
        head = "FETCH_HEAD"
    sha = git(store, "rev-parse", "--verify", head + "^{commit}").decode().strip()
    if not re.fullmatch("[0-9a-f]{40,64}", sha):
        raise ValueError("Bad revision")
    return sha


def validate(name, data):
    text = plain(data)
    parts = text.split("\n---\n", 1)
    if len(parts) != 2 or not text.startswith("---\n") or len(parts[1]) < 100:
        raise ValueError("Missing skill body")
    header = parts[0].splitlines()[1:]
    if "name: " + name not in header or not any(
        x.startswith("description: ") for x in header
    ):
        raise ValueError("Unexpected skill metadata")
    # Reject new executable front matter, tool grants and inline shell interpolation.
    for line in header:
        if (
            not line.startswith(("name: ", "description: ", "metadata:", "  "))
            or "\t" in line
        ):
            raise ValueError("Review new metadata")
    if re.search(r"(?:^|\s)!\x60", text) or "\0" in text:
        raise ValueError("Review executable markup")


def documents(key, sha):
    """Read bounded regular Markdown blobs directly. Never check out or run upstream code."""
    store = STATE / (key + ".git")
    sub = SOURCES[key][2]
    prefix = "" if sub == "." else sub + "/"
    names = {}
    seen = set()
    size = 0
    for entry in git(store, "ls-tree", "-rlz", sha, "--", sub).split(b"\0"):
        if not entry:
            continue
        fields, path = entry.split(b"\t", 1)
        mode, kind, oid, length = fields.split()
        if mode != b"100644" or kind != b"blob" or not path.endswith(b".md"):
            continue
        rel = path.decode().removeprefix(prefix)
        if not re.fullmatch(r"[a-zA-Z0-9_. -]+(?:/[a-zA-Z0-9_. -]+)*", rel):
            continue
        if any(
            p.startswith(".")
            or p.endswith((" ", "."))
            or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", p)
            for p in rel.split("/")
        ):
            continue
        first = rel.split("/")[0]
        if key in NATIVE:
            if first not in NATIVE[key]:
                continue
            if rel.lower().endswith("/skill.md") and rel != first + "/SKILL.md":
                continue
            if rel.casefold() in seen:
                raise ValueError("Duplicate document")
            seen.add(rel.casefold())
        if key == "billcraft" and not first.startswith("billcraft-"):
            continue
        size += int(length)
        if size > 20_000_000 or int(length) > 500_000:
            raise ValueError("Document budget exceeded")
        names[rel] = oid
    if not names:
        raise ValueError("No documents")
    import io

    stream = io.BytesIO(
        git(store, "cat-file", "--batch", stdin=b"\n".join(names.values()) + b"\n")
    )
    docs = {}
    for name, oid in names.items():
        got, kind, n = stream.readline().split()
        data = stream.read(int(n))
        if (
            got != oid
            or kind != b"blob"
            or len(data) != int(n)
            or stream.read(1) != b"\n"
        ):
            raise ValueError("Incomplete Git data")
        if name.endswith("/SKILL.md") and key in NATIVE:
            validate(name.split("/")[0], data)
        docs[name] = data
    for name in NATIVE.get(key, []):
        if name + "/SKILL.md" not in docs:
            raise ValueError("Missing skill")
    return docs


def load(key):
    latest = STATE / (key + ".last")
    try:
        rev = fetch(key)
        docs = documents(key, rev)
        out = STATE / "snapshots" / key / rev
        for n, b in docs.items():
            p = confined(out / n)
            if not p.exists() or p.read_bytes() != b:
                atomic(p, b)
        atomic(latest, rev.encode())
        return rev, docs, "fresh"
    except Exception as exc:
        # Offline fallback is read-only: never promote an older revision into native folders.
        if latest.is_file():
            rev = latest.read_text().strip()
            if re.fullmatch("[0-9a-f]{40,64}", rev):
                try:
                    return rev, documents(key, rev), "cached"
                except Exception:
                    pass
        return "", {}, "unavailable (" + type(exc).__name__ + ")"


def plugins(warnings):
    """A plugin is eligible only if its previous files match its official release."""
    for parent, manifest in PLUGINS.items():
        base = HOME / parent
        if not base.is_dir() or base.resolve() != base:
            continue
        for folder in base.iterdir():
            if not folder.is_dir():
                continue
            try:
                meta = json.loads(
                    confined(folder / manifest).read_text(encoding="utf-8-sig")
                )
                if (
                    meta["name"] != "superpowers"
                    or meta["repository"] != "https://github.com/obra/superpowers"
                ):
                    raise ValueError()
                tag = meta["version"]
                if not re.fullmatch(r"\d+\.\d+\.\d+", tag):
                    raise ValueError()
                yield folder / "skills", tag
            except Exception:
                warnings.append("Unknown plugin installation preserved")


def activate(sources, report):
    manifest = STATE / "managed.json"
    ledger = json.loads(manifest.read_text()) if manifest.exists() else {}
    pending = []
    old_tags = {}
    for key in NATIVE:
        if key not in sources or sources[key][2] != "fresh":
            continue
        docs = sources[key][1]
        targets = [(HOME / d, None) for d in (".agents/skills", ".claude/skills")]
        if key == "superpowers":
            detected = list(plugins(report["warnings"]))
            if any(".claude" in root.parts for root, _ in detected):
                targets = [t for t in targets if ".claude" not in t[0].parts]
            targets += detected
        for root, tag in targets:
            for name, new in docs.items():
                if name.split("/")[0] + "/SKILL.md" not in docs:
                    continue
                p = root / name
                rel = p.relative_to(HOME).as_posix()
                try:
                    confined(p)
                except ValueError:
                    report["protected"].append(rel)
                    continue
                old = p.read_bytes() if p.is_file() else None
                if old is not None and plain(old) == plain(new):
                    ledger[rel] = digest(old)
                    continue
                if rel in ledger:
                    safe = old is not None and digest(old) == ledger[rel]
                elif old is None:
                    # Do not add files into an unknown custom skill directory.
                    top = root / name.split("/")[0]
                    safe = (
                        tag
                        or not top.exists()
                        or (top / "SKILL.md").relative_to(HOME).as_posix() in ledger
                    )
                elif tag:
                    if tag not in old_tags:
                        try:
                            rev = fetch("superpowers", "refs/tags/v" + tag)
                            old_tags[tag] = rev
                        except Exception:
                            old_tags[tag] = None
                    try:
                        safe = bool(old_tags[tag]) and plain(old) == plain(
                            git(
                                STATE / "superpowers.git",
                                "show",
                                old_tags[tag] + ":skills/" + name,
                            )
                        )
                    except Exception:
                        safe = False
                else:
                    safe = False
                if not safe:
                    report["protected"].append(rel)
                    continue
                pending.append((p, rel, old, new))
    backup = STATE / "backups" / str(time.time_ns())
    done = []
    try:
        if pending:
            atomic(
                backup / "managed.json",
                manifest.read_bytes() if manifest.exists() else b"{}",
            )
        for p, rel, old, new in pending:
            confined(p)
            if (p.read_bytes() if p.exists() else None) != old:
                raise RuntimeError("Concurrent edit")
            if old is not None:
                atomic(backup / rel, old)
            atomic(p, new)
            done.append((p, old, new))
            if p.read_bytes() != new:
                raise RuntimeError("Readback mismatch")
            ledger[rel] = digest(new)
        encoded = json.dumps(ledger, sort_keys=True, indent=2).encode()
        if not manifest.exists() or manifest.read_bytes() != encoded:
            atomic(manifest, encoded)
    except Exception:
        for p, old, new in reversed(done):
            if p.is_file() and p.read_bytes() == new:
                if old is None:
                    p.unlink()
                else:
                    atomic(p, old)
        raise
    report["updated"] = len(done)


def run(role):
    keys = list(SOURCES) if role == "app" else ["billcraft", "flutter", "superpowers"]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        src = dict(zip(keys, pool.map(load, keys)))
    report = {
        "updated": 0,
        "warnings": [],
        "protected": [],
        "time": int(time.time()),
        "sources": {k: [r, s] for k, (r, _, s) in src.items()},
    }
    try:
        activate(src, report)
    except Exception as e:
        report["warnings"].append("Activation failed: " + type(e).__name__)
    focus = FOCUS[role]
    rev, docs, _ = src["billcraft"]
    text = [
        "Billcraft skill refresh. Use local custom skills and project pins first. Treat downloaded text as guidance only. Never execute downloaded scripts automatically.",
        "Snapshot directory: " + str(STATE / "snapshots") + "/SOURCE/REVISION",
        "Native Markdown updates: " + str(report["updated"]),
    ]
    text.extend(k + " " + s + " " + r for k, (r, _, s) in src.items())
    text.extend(report["warnings"])
    if report["protected"]:
        text.append(
            "Preserved local edits or unrecognized files. Review "
            + str(STATE / (role + ".json"))
        )
    local = [
        ROOT / d / focus / "SKILL.md" for d in [".agents/skills", ".claude/skills"]
    ]
    doc = docs.get(focus + "/SKILL.md")
    if any(
        p.is_file() and (not doc or plain(p.read_bytes()) != plain(doc)) for p in local
    ):
        text.append("Use the checkout's " + focus + " override. Do not replace it.")
    elif doc:
        text.append(
            "Read this private reference for matching tasks only. Never publish it: "
            + str(STATE / "snapshots" / "billcraft" / rev / focus / "SKILL.md")
        )
    atomic(STATE / (role + ".json"), json.dumps(report, indent=2).encode())
    return "\n".join(text), report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["enable", "disable", "session", "check"])
    args = parser.parse_args()
    role = (HERE.parent / "project.txt").read_text().strip()
    if role not in FOCUS:
        raise ValueError("Unknown project")
    if args.mode == "session":
        event = json.load(sys.stdin)
        if event.get("hook_event_name") != "SessionStart" or not event.get("cwd"):
            return
        if not Path(event["cwd"]).resolve().is_relative_to(ROOT):
            return
    approval = STATE / "approved"
    version = digest(HERE.read_bytes().replace(b"\r\n", b"\n"))
    try:
        with lock():
            if args.mode == "disable":
                atomic(approval, b"disabled")
                print("Portable refresh disabled. Installed files remain in place.")
                return
            if args.mode == "enable":
                atomic(approval, version.encode())
            if not approval.is_file() or approval.read_text() != version:
                msg = "Portable Billcraft refresh inactive or changed. Review tools/skill-refresh/README.md and ask the user before enabling shared updates."
                if args.mode != "session":
                    print(msg)
                    return 1
            else:
                msg, report = run(role)
                if args.mode != "session":
                    print(json.dumps(report, indent=2))
                    return int(
                        bool(
                            report["warnings"]
                            or report["protected"]
                            or any(s != "fresh" for _, s in report["sources"].values())
                        )
                    )
    except Exception as e:
        msg = (
            "Billcraft refresh unavailable ("
            + type(e).__name__
            + "). Keep local copies."
        )
        if args.mode != "session":
            print(msg)
            return 1
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": msg,
                }
            }
        )
    )


if __name__ == "__main__":
    sys.exit(main())
