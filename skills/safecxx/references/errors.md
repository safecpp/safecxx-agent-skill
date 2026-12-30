# Safe C++ errors and their fixes

Fix the first error first. Errors come in two rounds: type and safe-context
errors from Sema, then borrow-checker errors. The borrow checker skips a
function that has Sema errors of its own, so more borrow errors can appear in
it once those are fixed.

## Missing `mut`

```
error: calling non-const member function 'push_back' requires the object in
the mutable context; write 'mut' before the expression
```

A member function taking `self^` (or a non-const one) was called without
`mut`. Write `mut v.push_back(1);`. The same applies to `*mut b = x;` for a
box, `mut f(args)` for a mutable closure, and binding a mutable reference
("binding a mutable reference of type ... requires 'mut' or '&'").

If the error says the const overload was chosen ("the const overload of 'f'
is called because its object is not in the mutable context"), it is the same
fix.

## Implicit copy

```
error: implicit copy from an lvalue of type 'std2::string' is not allowed;
write 'cpy' to copy it or 'rel' to relocate it
```

Write `cpy x` when both values are needed, `rel x` when `x` is finished
with. Prefer passing `const T^` to a function that only reads.

## Calling something unsafe

```
error: calling 'printf', which is not 'safe', is unsafe in a safe context
note: wrap the statement in an 'unsafe' block
```

First look for a std2 replacement (`std2::println`, std2 containers and
strings). If there is none, wrap the smallest statement in
`unsafe { ... }` and write a `// SAFETY:` comment immediately above it
saying why it is sound. Other operations
in the same family: pointer dereference or arithmetic, union member access,
mutable globals, `delete`, `throw`, `try`. For a raw pointer held in a class,
`unsafe` on the member (`unsafe int* p;`) is an alternative to repeated
blocks.

## Naming a static variable

```
error: naming 'text' is unsafe in a safe context: its initializer isn't a constant expression, so it could be used before it is initialized
```

Don't reach for `unsafe`. By the reason the message gives:

- not a constant, or no initializer: `std2::lazy_lock`, or a `static const`
  variable inside a function; declare an `extern` one `constinit`;
- not `sync`: `std2::mutex` or `std2::atomic` in place of `cell`;
- destroyed when its thread ends: `std2::local_key`;
- destroyed when the program exits: declare it `const` where the feature is on.

## Use after a move

```
error: cannot use 'a' of type 'std2::string' after it was relocated
note: 'a' relocated here
```

The notes point at every `rel` or `drp` that reaches the use ("it may have
been" when only some paths move it, "part of it was" after `rel a.field`).
Fix by copying instead (`cpy a`), borrowing (`^const a`), assigning `a`
again before the use, or reordering so the move comes last.

```
error: cannot use uninitialized object 'a' of type 'int'
note: 'a' declared here; initialize it in its declaration
```

The variable is never initialized on some path to the use; initialize it in
its declaration. Notes about moves may follow when other paths relocate it.

## Arrays filled in a loop

```
error: cannot use uninitialized object 'a' of type '[int; 4]'
note: 'a' declared here
```

Assigning `a[i]` with an index that isn't a constant needs the whole array to
have a value already, since the checker can't tell which elements have one.
Start from `[int; 4] a = {};`.

The same error on `v.n = 1;` means that `v` is an object of a class whose
default constructor isn't trivial, declared without a value. Assign the whole
object first (`v = T(1);`), not its members. After `drp v` or `rel v`, the
"after it was dropped" error on `v.n = 1;` has the same fix.

## Members left without a value

```
error: constructor does not initialize member 'n'
error: cannot use 'this' before every member is initialized
error: default-initializing 'T' leaves member 'n' without a value;
value-initialize it with '{}'
```

A constructor must give every member a value: in the member initializer
list, with a default member initializer (`int n = 0;`), or by assignment in
the body before any member function is called. A class with an implicit
default constructor is written `T t{}` rather than `T t;` when some member
has no default member initializer.

## Borrow conflict

```
error: cannot mutably borrow 'v' while it is borrowed
note: shared borrow of 'v' created here
note: borrow later used here, through 'first'
```

The three locations are the whole story: the borrow is created at the first
note and still needed at the second, and the error is something in between
that conflicts. Fixes, in order of preference:

1. End the borrow before the conflict: copy the value out
   (`int f = v[0];` instead of `const int^ first = v[0];`) or move the later
   use up.
2. Shorten the borrow's scope with a block.
3. Restructure: use an index instead of a borrow, or split the data so the
   two borrows touch different objects.

`unsafe` does not lift borrow errors. The variants ("cannot read / write to
/ relocate / drop 'x' while it is mutably borrowed") have the same fixes.

```
error: cannot write to 'x': it is reached through a shared borrow
```

A `T^` inside something reached through `const T^` can't be used to write.
Take the outer object as `T^`, or return the new value instead.

## Dangling borrow

```
error: 'local' goes out of scope while it is still borrowed
note: shared borrow of 'local' created here
```

A borrow of a local is returned or stored somewhere that outlives it.
Return the value (`int`, `std2::string`, `std2::box<T>`) instead of a borrow,
or borrow from a parameter instead.

## Lifetimes

```
error: cannot infer the lifetime of the return type: the function has no
lifetime parameters; give the return type a lifetime argument
note: consider introducing a named lifetime parameter 'a'
```

A returned borrow must come from a parameter. Name the lifetimes:
`auto f/(a)(const T^/a x, ...) safe -> const U^/a`. If nothing should be
borrowed, return by value.

```
error: lifetime may not live long enough: /b must outlive /a
note: declare it with the outlives-constraint 'b : a' in the function's
lifetime parameters
```

Either add the constraint (`/(a, b where b : a)`) or return the borrow that
actually has lifetime `/a`. Adding the constraint pushes the requirement to
callers; check that it is true.

## Relocation

```
error: cannot relocate an object of type 'X': the class is defined without
the safety feature and is not trivially copyable, so it may point into
itself; move it with 'std::move'
```

A legacy class (a `std::` type, or one from a header without the feature)
can't be moved with `rel`. Use the std2 equivalent, or `std::move` in
`unsafe` code, or qualify the member `unsafe` if its bytes really can move.

```
error: rel operand does not refer to an owned place
```

`rel` and `drp` take a local, a parameter, or a field of one, not something
reached through a borrow or a subscript. To take a value out of a container
or through a borrow, use the container's API (`pop_back`, `remove`,
`std2::replace`, `std2::swap`, `optional::take` if present).

```
error: cannot relocate a subobject of 'S', which has a user-provided
destructor
```

Partial moves out of a type with a destructor aren't allowed (as in Rust).
Add a member function that consumes `self` and returns the field.

## choice and match

- `match is not exhaustive: pattern 'X' is not covered`: add the arm, or
  `_ => ...;`. Guarded arms don't count.
- `match arm has type 'A', but an earlier arm has type 'B'`: write the result
  type, `match(x) -> T { ... }`, or give statement arms type void with a
  block, `=> { stmts; }`, whose last statement isn't an expression.
- `choice alternative 'a' must be called to construct 'C'`: write `C::a()`,
  not `C::a`.
- `a pattern that is not a literal must be parenthesized`: `(k) => ...;`.
- `naming an alternative of a choice object ... is unsafe`: read a payload
  with `match`, not `x.alt`.

## Interfaces

- `'f' implements 'I::f' and must be marked 'override'`: add `override`.
- `'T' does not implement 'f'`: the `impl` lacks a function, or its
  signature differs (check `self` form and `safe`).
- `'T' does not implement interface 'I'`: add `impl T : I { ... };` or
  change the constraint.

## Warnings worth fixing

```
warning: ignoring return value of type 'expected<...>' declared with 'nodiscard' attribute
warning: ignoring return value of function declared with 'nodiscard' attribute
```

The call's result says whether it worked, and the code after it would go on
as if it had. Handle it: `match`, `return? r`, `(rel r).or_panic()`, or test
the `bool` of a `try_` function. This also fires for a dropped guard
(`m.lock();` releases at once: name it, `auto g = m.lock();`) and for a
string function that returns new text (`s.trim();` changes nothing: use the
result). Write `(void)` before the call only when the result really isn't
wanted. `references/std2.md` lists what is `[[nodiscard]]`.

```
warning: unnecessary 'unsafe' block: it contains no unsafe operation
```

`-Wunused-unsafe`. Remove the `unsafe`. If it was there for a call, the
callee has become `safe`, or should be declared so: the note on the callee
has a fix-it for that.

## clang-tidy: calls that panic

`clang-tidy -checks=safecxx-panicking-call` reports each std2 call that can
panic and names the form that returns the failure instead:

```
warning: 'vector::operator[]' panics if the position is out of bounds;
'get' or 'get_mut' reports it instead [safecxx-panicking-call]
```

Use it for code that must not end the program, such as a server or a
library, not for all code: `v[i]` with an index known to be good is the
right thing to write. The table of those forms is in `references/std2.md`.

## Compiler crashes

A message with "PLEASE submit a bug report" or "Stack dump" is a compiler
bug, not an error in the code. Report the file to the user; meanwhile try a
different spelling of the construct near the reported location.
