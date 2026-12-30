---
name: safecxx
description: Write, port or fix code in the Safe C++ dialect (files with '#feature on safety', borrows T^, lifetimes /a, rel/cpy/drp, choice/match, std2). Use when editing such a file, when the user asks for safe or memory-safe C++, when porting C++ or Rust code to Safe C++, or when fixing borrow-checker or safe-context errors from the Safe C++ compiler.
---

# Writing Safe C++

Safe C++ is a memory-safe dialect of C++ implemented in a fork of Clang. It
borrows Rust's ownership model: destructive moves, borrows checked by a
borrow checker, lifetimes, and an `unsafe` escape hatch. Almost nothing about
it is in your training data, and it differs from Circle's Safe C++ in places,
so do not guess syntax: use the references below and the compiler.

## The loop

1. Write the code using the rules below and `references/language.md`.
2. Check it. After each edit, a hook compiles any file with a
   `#feature on safety` line and returns the errors to you. To check by hand:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check.py FILE...`
3. Fix the **first** error first. Read its notes: a borrow error names where
   the conflicting borrow was created and where it is used later.
   `references/errors.md` lists each error with the usual fix.
4. Expect a second round. The borrow checker skips a function that has
   errors of its own, so its borrow errors appear after its type errors are
   gone.

Never silence an error with an `unsafe` block unless the operation is truly
unsafe (raw pointers, legacy `std` calls, FFI) and you can state why it is
sound. Never add `unsafe` to get past a borrow error: borrow errors are not
lifted by `unsafe`, and they point at a real aliasing problem.

## Rules you will get wrong from C++ habits

- **The feature is per file.** `#feature on safety` goes at the top of each
  file that uses the dialect, before `#include <std2.h>`. Includes don't
  inherit it. `<std2.h>` ships with the compiler; no include path needed.
- **Mutation is marked at the use.** Calling a non-const member function, or
  binding a mutable reference, needs `mut` before the expression:
  `mut v.push_back(1);`, `mut m.insert(k, v);`, `*mut b = 8;`.
  Without `mut` the const overload is chosen, or it is an error.
- **Copies are explicit for class types.** `T y = x;` from an lvalue of a
  class type is an error: write `cpy x` to copy or `rel x` to move.
  Scalars and trivially copyable types copy implicitly.
- **Moves are destructive.** After `rel x`, `x` cannot be used until it is
  assigned again. `drp x` destroys it now. A by-value class parameter is
  destroyed by the callee.
- **Borrows, not references.** `T^` is `&mut T`, `const T^` is `&T`.
  `^x` borrows mutably, `^const x` shares. A borrow converts implicitly when
  passing an lvalue to a `const T^` parameter. Copying a `T^` reborrows it.
  Don't use `T&` or `T*` in safe signatures.
- **One mutable borrow or many shared ones**, as in Rust. You can't push to a
  vector while holding a borrow of one of its elements; take the value, end
  the borrow, then mutate.
- **`safe` functions call only `safe` functions.** The C and `std` libraries
  are not safe. Use std2 instead of std. `printf` and other legacy calls go in
  `unsafe { ... }`; `std2::println` doesn't need it.
- **Member functions take `self` explicitly**: `int get(const self^) safe`,
  `void set(self^, int v) safe`, `T into(self) safe`. Use `self->x` inside.
  Call with `obj.get()` / `mut obj.set(1)`.
- **No exceptions in safe code.** Return `std2::expected<T, E>` or
  `std2::optional<T>`; panics abort.
- **Every `unsafe` has a `// SAFETY:` comment immediately above it** that
  says why the operation is valid there: `// SAFETY: i < n was checked`.
  Keep the block to the smallest statement. Don't use `unsafe` to get past
  a borrow error; it doesn't lift them.
- **Don't drop a result.** `expected`, a guard from `lock()` or `borrow()`,
  and anything from a `try_` or `checked_` function are `[[nodiscard]]`. A
  panicking call (`v[i]`, `push_back` out of memory) has a form that reports
  instead (`v.get(i)`, `try_push_back`); `references/std2.md` has the table.
- **A class that holds a borrow declares a lifetime parameter**:
  `struct view/(a) { const int^/a p; };`.
- **`choice` replaces tagged unions; `match` must be exhaustive.**
  `choice shape { circle(double), square(double), default empty };`
  Construct with `shape::circle(1.0)` or `.circle(1.0)` where the type is
  known. Match arms end with `;` and so does the match statement. Several
  payload types form a tuple, matched as `.rect([w, h])`.
- **Arrays and slices**: `[int; 4]` is an array, `[int; dyn]` a slice;
  `s[i]` panics out of bounds; `(*s)~length` is the length.

## Before writing new std2 code

std2 is not std. Names and signatures differ (`push_back` but
`insert(k, v)` on map returns the old value, `iter()` for ranges, `size()`).
Look the signature up instead of guessing:

```
grep -n "push_back\|class vector" "$(CLANG++ -print-resource-dir)/include/std2/core.h"
```

where CLANG++ is the Safe C++ compiler: `clang++` in the `bin` directory of
an unpacked release, or of a build of the fork. `references/std2.md` lists
the types and their Rust equivalents.

## References

- `references/language.md`: syntax of every construct, with examples.
- `references/errors.md`: the compiler's Safe C++ errors and how to fix each.
- `references/std2.md`: the std2 library, with Rust equivalents.
- In the compiler's repository, <https://github.com/safecpp/llvm-project>:
  `clang/docs/SafeCxx.md`, the user manual.
- Where the project's own checkout is at hand: `RUST_MAPPING.md`
  (construct-by-construct mapping to Rust) and `test/` (hundreds of small,
  verified examples; grep it for a construct before using it for the first
  time).

## Porting from Rust or C++

The dialect maps to Rust almost one to one; think in Rust, then write the
Safe C++ spelling (`references/language.md` has both columns). From C++:
mark functions `safe` from the leaves upward, turn `T&` parameters into
`const T^` / `T^`, `std::` types into `std2::`, exceptions into `expected`,
inheritance into interfaces, and move every remaining raw-pointer operation
into a small `unsafe` block with a `// SAFETY:` comment immediately above
it that says why it is sound.
