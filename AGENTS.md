# Safe C++ for AI coding agents

This repository teaches a coding agent to write and fix code in the Safe C++
dialect: C++ files that have a `#feature on safety` line, with borrows
(`T^`), lifetimes (`/a`), `rel`/`cpy`, `choice`/`match` and the `std2`
library. The dialect is not in your training data. Read the skill before
writing any of it.

## What to read

| File | Read it |
|---|---|
| `skills/safecxx/SKILL.md` | First: the rules that C++ habits get wrong, and where the rest is |
| `skills/safecxx/references/language.md` | For the syntax of a construct, with its Rust equivalent |
| `skills/safecxx/references/errors.md` | When the compiler reports an error: each one with its fix |
| `skills/safecxx/references/std2.md` | Before using a std2 type or function |

`skills/safecxx/` is an Agent Skill. An agent that loads skills can be given
that folder as it is.

## Check every edit

After changing a file that has `#feature on safety`, compile it and fix what
is reported before going on:

```
python3 scripts/check.py path/to/file.cpp
```

It compiles with `-fsyntax-only` and prints the errors. Exit status: 0 clean,
1 errors, 3 compiler crash or no compiler. It finds the compiler through
`$SAFECXX_BIN`, the `bin` directory of an unpacked Safe C++ release or of a
build of the fork, and takes the file's flags from `compile_commands.json`
when there is one. A stock `clang++` can't compile the dialect.

`scripts/clangd.sh` starts the fork's clangd the same way, for an agent or
an editor that speaks the Language Server Protocol.

## Claude Code

The same content is packaged as a Claude Code plugin, which runs the check
after every edit by itself. See `README.md`.
