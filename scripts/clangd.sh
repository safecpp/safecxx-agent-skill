#!/bin/sh
# Starts clangd from the Safe C++ fork, which reports the safe-context and
# borrow-checker errors. A stock clangd parses the dialect as errors.
#
# The binary is found in this order:
#   1. $SAFECXX_BIN/clangd
#   2. build/llvm-clang/bin/clangd under $CLAUDE_PROJECT_DIR or under any
#      directory above the current one
#   3. clangd on PATH
# Arguments are passed through.

if [ -n "$SAFECXX_BIN" ] && [ -x "$SAFECXX_BIN/clangd" ]; then
  exec "$SAFECXX_BIN/clangd" "$@"
fi

for start in "$CLAUDE_PROJECT_DIR" "$PWD"; do
  [ -n "$start" ] || continue
  dir=$start
  while :; do
    if [ -x "$dir/build/llvm-clang/bin/clangd" ]; then
      exec "$dir/build/llvm-clang/bin/clangd" "$@"
    fi
    [ "$dir" = "/" ] && break
    dir=$(dirname "$dir")
  done
done

exec clangd "$@"
