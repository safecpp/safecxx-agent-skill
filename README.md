# Safe C++ for AI coding agents

Helps an AI coding agent write and fix code in the Safe C++ dialect, which
no model has in its training data.

| Path | What it is | Who can use it |
|---|---|---|
| `skills/safecxx/` | An Agent Skill: the language rules that C++ habits get wrong, a syntax reference with Rust equivalents, the compiler's errors with their fixes, and the std2 library | Any agent that loads skills or reads Markdown |
| `AGENTS.md` | Tells an agent what to read and how to check its edits | Agents that read `AGENTS.md` |
| `scripts/check.py` | Compiles a file with `-fsyntax-only` and prints the errors | Any agent, an editor, or you |
| `scripts/clangd.sh` | Starts clangd from the fork | Anything that speaks the Language Server Protocol |
| `.claude-plugin/`, `hooks/`, `.lsp.json` | The same, packaged as a Claude Code plugin | Claude Code |

All of it needs the Safe C++ compiler. A stock Clang can't compile the
dialect.

## Finding the compiler

`check.py` and `clangd.sh` use, in order:

1. `$SAFECXX_BIN`: the `bin` directory of an unpacked Safe C++ release, or
   of a build of the fork. Set this unless you work inside the project.
2. `build/llvm-clang/bin` under the project, the file's directory or the
   current directory, or a directory above them.
3. `clang++` / `clangd` on PATH. `check.py` uses a clang++ from PATH only if
   it defines `__SAFE_CXX__`.

Flags come from `compile_commands.json` when the file has an entry there;
otherwise `-std=c++20 -I <file's directory>`. `$SAFECXX_FLAGS` is appended.

## Checking by hand

```
python3 scripts/check.py file.cpp...
```

Exit status: 0 clean, 1 errors, 3 compiler crash or no compiler.

## Other agents

Point the agent at this repository, or copy `skills/safecxx/` to where it
keeps its skills. `AGENTS.md` has the instructions to give it: read the skill
first, and run `scripts/check.py` on a file after changing it.

## Claude Code

The plugin adds two things to the skill:

- **Hook**: after every Edit or Write of a C++ file that has a
  `#feature on safety` line, `scripts/check.py` compiles it and returns the
  errors to Claude.
- **LSP**: clangd from the fork, for diagnostics and navigation in C++ files.

Install it:

```
claude plugin marketplace add safecpp/safecxx-agent-skill
claude plugin install safecxx@safecxx
```

or from a checkout, `claude plugin marketplace add /path/to/the/checkout`;
for one session, `claude --plugin-dir /path/to/the/checkout`.

The LSP entry handles every C++ extension. Another plugin that claims the
same extensions, such as `clangd-lsp@claude-plugins-official`, which runs a
stock clangd that can't parse the dialect, competes with it for those files:
disable that plugin in the projects that use Safe C++, for example in
`.claude/settings.local.json`:

```json
{ "enabledPlugins": { "clangd-lsp@claude-plugins-official": false } }
```

The fork's clangd handles ordinary C++ as well.

clangd compiles a file with no `compile_commands.json` entry using a
fallback command that defaults to C++17 and doesn't read the fork's
`clang++.cfg`, so std2's headers fail to parse. Give such a project a
`.clangd` at its root that names the fork's compiler, whose configuration
file then applies, and C++20:

```yaml
CompileFlags:
  Compiler: /path/to/bin/clang++
  Add: [-std=c++20]
```

## Licence

Apache License v2.0 with LLVM Exceptions, the licence of the compiler. See
`LICENSE`.
