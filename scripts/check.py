#!/usr/bin/env python3
"""Compile Safe C++ files with -fsyntax-only and report the diagnostics.

Two modes:

  check.py FILE...   Check the files and print the diagnostics. The exit
                     status is 0 when every file compiles cleanly, 1 when
                     one has errors, and 3 when the compiler crashed.

  check.py --hook    Claude Code PostToolUse hook. Reads the hook's JSON on
                     standard input, checks the edited file, and exits 2 with
                     the diagnostics on standard error when it has errors,
                     so they are returned to the model. Exits 0 otherwise.

Only files that contain a '#feature on safety' line are checked; any other
file is skipped silently.

The compiler is found in this order:
  1. $SAFECXX_BIN/clang++
  2. build/llvm-clang/bin/clang++ under $CLAUDE_PROJECT_DIR, the file's
     directory or the current directory, or under any directory above them
  3. clang++ on PATH, if it defines __SAFE_CXX__

Flags come from the file's entry in a compile_commands.json found in the
file's directory or a directory above it (also under build/ there). A file
with no entry gets -std=c++20 and -I for its own directory. $SAFECXX_FLAGS
is appended in both cases.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys

SOURCE_EXTS = {".cpp", ".cc", ".cxx", ".c++", ".ixx", ".cppm"}
HEADER_EXTS = {".h", ".hh", ".hpp", ".hxx", ".inl"}
FEATURE_RE = re.compile(r"^[ \t]*#[ \t]*feature[ \t]+on[ \t]+safety\b", re.M)
MAX_REPORT = 9000
TIMEOUT = 75
CRASH_MARKERS = ("PLEASE submit a bug report", "Stack dump:", "Assertion `",
                 "UNREACHABLE executed", "LLVM ERROR:")


def walk_up(path):
    path = os.path.abspath(path)
    while True:
        yield path
        parent = os.path.dirname(path)
        if parent == path:
            return
        path = parent


def find_compiler(file_dir):
    env_bin = os.environ.get("SAFECXX_BIN")
    if env_bin and os.access(os.path.join(env_bin, "clang++"), os.X_OK):
        return os.path.join(env_bin, "clang++")
    starts = [d for d in (os.environ.get("CLAUDE_PROJECT_DIR"), file_dir,
                          os.getcwd()) if d]
    for start in starts:
        for d in walk_up(start):
            cand = os.path.join(d, "build", "llvm-clang", "bin", "clang++")
            if os.access(cand, os.X_OK):
                return cand
    cand = shutil.which("clang++")
    if cand:
        try:
            out = subprocess.run([cand, "-x", "c++", "-dM", "-E", "-"],
                                 input="", capture_output=True, text=True,
                                 timeout=20).stdout
        except (OSError, subprocess.TimeoutExpired):
            out = ""
        if "__SAFE_CXX__" in out:
            return cand
    return None


def compile_db_flags(path):
    """The compile command's flags for path, minus the output and the input."""
    for d in walk_up(os.path.dirname(path)):
        for db in (os.path.join(d, "compile_commands.json"),
                   os.path.join(d, "build", "compile_commands.json")):
            if not os.path.isfile(db):
                continue
            try:
                entries = json.load(open(db))
            except (OSError, ValueError):
                continue
            for e in entries:
                f = os.path.normpath(os.path.join(e.get("directory", ""),
                                                  e.get("file", "")))
                if f != path:
                    continue
                args = e.get("arguments") or shlex.split(e.get("command", ""))
                flags, skip = [], False
                for a in args[1:]:
                    if skip:
                        skip = False
                        continue
                    if a in ("-c", "-S", "-E"):
                        continue
                    if a in ("-o", "-MF", "-MT", "-MQ"):
                        skip = True
                        continue
                    if a.startswith("-o") or a in ("-MD", "-MMD"):
                        continue
                    if os.path.normpath(os.path.join(e.get("directory", ""), a)) == path:
                        continue
                    flags.append(a)
                return e.get("directory") or os.path.dirname(path), flags
    return None


def check_file(path):
    """Returns (status, report). status: 'skip', 'ok', 'error', 'crash', 'nocompiler'."""
    path = os.path.abspath(path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in SOURCE_EXTS | HEADER_EXTS or not os.path.isfile(path):
        return "skip", ""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return "skip", ""
    if not FEATURE_RE.search(text):
        return "skip", ""

    file_dir = os.path.dirname(path)
    compiler = find_compiler(file_dir)
    if not compiler:
        return "nocompiler", ("No Safe C++ compiler found for %s. Set SAFECXX_BIN "
                              "to the fork's bin directory." % path)

    db = compile_db_flags(path)
    if db:
        cwd, flags = db
    else:
        cwd, flags = file_dir, ["-std=c++20", "-I", file_dir]
    flags += shlex.split(os.environ.get("SAFECXX_FLAGS", ""))
    cmd = [compiler, "-fsyntax-only", "-fno-color-diagnostics",
           "-fdiagnostics-show-option", "-ferror-limit=20",
           "-fno-crash-diagnostics", "-Wno-pragma-once-outside-header"]
    cmd += flags
    cmd += ["-x", "c++", path]
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return "crash", "The compiler took over %ds on %s." % (TIMEOUT, path)
    out = r.stderr + r.stdout
    if r.returncode < 0 or any(m in out for m in CRASH_MARKERS):
        head = out[:3000]
        return "crash", ("The Safe C++ compiler crashed on %s. This is a compiler "
                         "bug, not necessarily an error in the code; report it with "
                         "the file. Command: %s\n%s" % (path, shlex.join(cmd), head))
    if r.returncode == 0:
        return "ok", out
    return "error", out


def summarize(path, out):
    errors = len(re.findall(r": error: ", out))
    if len(out) > MAX_REPORT:
        out = out[:MAX_REPORT] + "\n[... output truncated ...]\n"
    lines = ["Safe C++ check of %s: %d error%s." % (path, errors, "" if errors == 1 else "s"),
             out.rstrip()]
    if not re.search(r"borrow|lifetime|goes out of scope|uninitialized|"
                     r"after (it|part of it) (was|may have been)", out):
        lines.append("Note: the borrow checker skips a function that has errors of "
                     "its own, so borrow errors in it may appear once these are "
                     "fixed.")
    return "\n".join(lines)


def hook_main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or (data.get("tool_response") or {}).get("filePath")
    if not path:
        return 0
    if not os.path.isabs(path):
        path = os.path.join(data.get("cwd") or os.getcwd(), path)
    status, out = check_file(path)
    if status in ("skip", "ok"):
        return 0
    if status == "error":
        sys.stderr.write(summarize(path, out) + "\n")
    else:
        sys.stderr.write(out + "\n")
    return 2


def cli_main(paths):
    worst = 0
    for p in paths:
        status, out = check_file(p)
        if status == "skip":
            print("%s: skipped (no '#feature on safety' line, or not a C++ file)" % p)
        elif status == "ok":
            print("%s: OK" % p)
            if out.strip():
                print(out.rstrip())
        elif status == "error":
            print(summarize(os.path.abspath(p), out))
            worst = max(worst, 1)
        else:
            print(out)
            worst = 3
    return worst


def main():
    args = sys.argv[1:]
    if args == ["--hook"]:
        return hook_main()
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    return cli_main(args)


if __name__ == "__main__":
    sys.exit(main())
