# Safe C++ language reference

Each section shows the Safe C++ form and, where it helps, the Rust form it
corresponds to. Everything here needs `#feature on safety` in the file.
Under the feature, `safe`, `unsafe`, `choice`, `match`, `mut`, `cpy`, `rel`,
`drp`, `interface` and `impl` are keywords where the grammar expects them.

## A complete program

```c++
#feature on safety
#include <std2.h>

int main() safe {
  std2::vector<int> v{};
  mut v.push_back(1);
  mut v.push_back(2);
  std2::println(v[0]);
}
```

## Safe and unsafe

| Safe C++ | Rust |
|---|---|
| `void f() safe { ... }` | `fn f() { ... }` |
| a function without `safe` | `unsafe fn` |
| `unsafe { ... }` | `unsafe { ... }` |
| `safe(expr)` | (constant: could `expr` appear in a safe function) |

In a safe function these are errors outside an `unsafe` block: dereferencing
or doing arithmetic on a raw pointer, calling a function not declared `safe`,
reading a union member, naming a mutable global, `delete`, `throw`, `try`,
inline assembly. Borrow checking applies inside `unsafe` blocks too.

Every `unsafe` says why it is sound, in a comment that starts with
`SAFETY:` on the lines immediately above it, as in Rust:

```cpp
// SAFETY: p comes from v.data(), and i < v.size() was checked above.
unsafe { x = p[i]; }
```

The comment states what makes the operation valid here, not what it does. A
reviewer reads these comments to check the code the compiler can't.

A `const` variable at namespace scope follows Rust's rules for `static`: safe
code can name it if its initializer is a constant expression and its type is
`sync`, and it is never destroyed. `static const string s("text")` is not a
constant: use `static const lazy_lock<string> s([]() safe { return string("text"); });`,
a `static const string` inside a function, or a `string_view`. A static lock
of a container is `static const mutex<vector<int>> m{};`. A `thread_local`
value with a destructor goes in a `local_key`.

The `unsafe` type qualifier exempts an object's uses, for code that handles
raw pointers member by member: `unsafe int* p;`.

`<safecxx_compat.h>` defines `SAFECXX_SAFE` / `SAFECXX_UNSAFE` for code that
must also build with other compilers; it covers only `safe` and `unsafe`.

## Ownership: rel, cpy, drp

| Safe C++ | Rust | Meaning |
|---|---|---|
| `T y = rel x;` | `let y = x;` | Move. `x` is unusable until assigned again. |
| `T y = cpy x;` | `let y = x.clone();` | Copy. Needed for class types from lvalues. |
| `drp x;` | `drop(x);` | Destroy now. A use of `x`, also when `x` is a borrow. |
| `T x;` ... `x = f();` | `let x;` ... `x = f();` | Only for a class without a default constructor. No use before it has a value. |
| `x = rel y;` | `x = y;` | Drops the old `x`, moves `y` in. |
| `return x;` | `x` | A local or by-value parameter is moved out. |
| `rel s.field` | partial move | Drop flags per field. |

Relocation is a bitwise move. `rel` of a class defined *without* the feature
(a `std::string`, say) is an error unless it is trivially copyable: move it
with `std::move` in an `unsafe` context instead.

A class with a destructor is dropped at the end of its scope unless moved
out. `~T() = trivial;` declares a destructor that does nothing.
`operator rel(T) = delete;` pins a type (it can't be relocated).

## Borrows

| Safe C++ | Rust |
|---|---|
| `const T^` | `&T` |
| `T^` | `&mut T` |
| `^const x` | `&x` |
| `^x` | `&mut x` |
| `*p`, `p->f` | `*p`, `p.f` |
| `mut expr` | (mutation marked at the use) |

```c++
void bump(int^ p) safe { *p += 1; }
int read(const int^ p) safe { return *p; }

void use() safe {
  int x = 1;
  bump(^x);       // mutable borrow, explicit
  int r = read(x); // an lvalue binds to const T^ implicitly
}
```

`mut` puts an expression in the mutable context, which picks non-const
member functions and allows mutable borrows of its operands:
`mut v.push_back(1);`, `*mut b = 8;` (for a `box b`), `mut f(args)` for a
closure that changes its captures. Without `mut`, only const member
functions are callable.

Copying a `T^` reborrows it, as Rust's implicit reborrow does. A mutable
borrow reached through a shared borrow can't be used to write (as `&&mut T`
in Rust).

## Lifetimes

| Safe C++ | Rust |
|---|---|
| `int^/a` | `&'a mut i32` |
| `const int^/a` | `&'a i32` |
| `/static` | `'static` |
| `/_` | `'_` |
| `auto f/(a, b)(const int^/a x, const int^/b y) safe -> const int^/a` | `fn f<'a, 'b>(x: &'a i32, y: &'b i32) -> &'a i32` |
| `/(a, b where b : a)` | `<'a, 'b: 'a>` |
| `where T : a` | `T: 'a` |
| `struct view/(a) { const int^/a p; };` | `struct View<'a> { p: &'a i32 }` |
| `view/a`, `view/static` | `View<'a>`, `View<'static>` |

A function's own lifetimes appear in its result only through a trailing
return type. Elision follows Rust's rules: the result takes `self`'s lifetime
or the only input lifetime. Member functions of `view/(a)` can use `/a`; an
out-of-class definition names it in a trailing return type.

```c++
auto longer/(a)(const std2::string^/a x, const std2::string^/a y) safe
  -> const std2::string^/a {
  if (x.size() >= y.size()) return x;
  return y;
}
```

Qualifiers may follow the lifetime: `int^/a const^/b`. Call a static member
function with explicit lifetimes as `view/a::make(x)`. After a template
argument list this needs an alias for the class first.

`&view::get` is unsafe when the function's signature uses the lifetimes of its
class, because a function pointer doesn't keep track of them. Use a lambda:
`[](const view^ v) safe -> int { return *v->get(); }`.

### Static lifetimes

```c++
const int limit = 10;

auto limit_ref() safe -> const int^/static { return ^const limit; }
auto name() safe -> std2::str/static { return "options"; }

struct options {
  std2::str/static label;    // &'static str
  const int^/static max;     // &'static i32
};

options defaults() safe { return options{"default", ^const limit}; }
```

A class whose borrow members are all `/static` needs no lifetime parameter.

## Classes and member functions

```c++
struct counter {
  int n;
  int get(const self^) safe { return self->n; }     // &self
  void add(self^, int k) safe { self->n += k; }     // &mut self
  int into(self) safe { return self.n; }             // self
  auto first/(a)(self^/a) safe -> int^/a { return ^self->n; }
};

void use(counter c) safe {
  mut c.add(1);
  int n = c.get();
}
```

On a borrow `p` of a class, `p.f()` and `p->f()` both work. Constructors
and static member functions are as in C++. A class holding a mutable borrow
has no implicit copy; relocate it with `rel`.

## choice and match

```c++
choice shape {
  default empty,
  circle(double),
  rect(double, double)
};

double area(const shape^ s) safe {
  return match(*s) -> double {
    .empty => 0.0;
    .circle(r) => 3.14159 * r * r;
    .rect([w, h]) => w * h;
  };
}

shape make() safe { return .circle(2.0); }   // or shape::circle(2.0)
```

- An alternative with several payload types (`rect(double, double)`) holds
  a tuple; match it with an aggregate pattern `.rect([w, h])`.
- Arms end with `;`, and the `match` statement ends with `;`.
- `match` must be exhaustive; `_ => e;` covers the rest. Guards:
  `.circle(r) if r > 1.0 => e;` (a guarded arm doesn't count towards
  exhaustiveness).
- Integer patterns: literals, `lo..hi`, `lo..=hi`, `lo..`, `..=hi`. A
  pattern that is not a literal must be parenthesized.
- Bindings: `x` names the payload in place; `^const x` / `^x` borrow it;
  `cpy x` copies; `rel x` moves.
- Arms of different types need a result type: `match(x) -> T { ... }`.
- `{T}(p)` matches the alternatives whose payload is of type `T`.
- An arm may be a block: `.ok(v) => { int w = v * 2; w + 1; }`. Its value
  is its last expression statement, which keeps its `;` (as in `({ ... })`);
  `=> { }` is a void arm.
- An arm, or the last statement of a block arm, may be `return [e]`, `break`
  or `continue`; such an arm gives no value, so it doesn't need to match the
  other arms' type.
- `unsafe` before an arm's body allows unsafe operations in that body only:
  `_ => unsafe *p;`, `_ => unsafe { int x = *p; x + 1; }`,
  `_ => unsafe return f(p);`.
- Rust's `r?` is `return? r`: the payload of `ok` / `some`, or else return
  `.err(e)` / `.none` from the function. `break? o` and `continue? o` leave
  or continue the loop instead. The operand is relocated, so it must be an
  owned place (a local, not `*borrow`) or a value.
- `std2::optional` and `std2::expected` are choices: `.some(x)` / `.none`,
  `.ok(v)` / `.err(e)`. Take the payload with `(rel o).or_panic()` (Rust's
  `unwrap()`, which remains as a deprecated name).

## Tuples, arrays and slices

| Safe C++ | Rust |
|---|---|
| `(int, double)`, `(int,)`, `()` | same |
| `t.0`, `t.1` | same |
| `[int; 4] a {1, 2, 3, 4};` | `let a: [i32; 4] = [1, 2, 3, 4];` |
| `[int; dyn]` (slice), `const [int; dyn]^` | `[i32]`, `&[i32]` |
| `^a` of an array | `&mut a[..]` |
| `s[i]` | `s[i]` (panics out of bounds) |
| `s[i; unsafe]` | `get_unchecked(i)` |
| `(*s)~length` | `s.len()` |

Prefer `[T; N]` to C arrays. Writing an element of an uninitialized array is
an error.

## Interfaces (traits)

```c++
interface shape_like {
  double area(const self^) safe;
  double twice(const self^) safe { return 2 * self.area(); } // default method
};

impl circle : shape_like {
  double area(const self^) safe override { return 3.14 * self->r * self->r; }
};

template<class T> requires impl<T, shape_like>
double total(const T^ x) safe { return x.shape_like::area(); }
```

- `typename item;` in an interface is an associated type; an `impl` gives it
  with `using item = int;`.
- Each implementing function is marked `override`.
- Call through the interface with `x.I::f()` or `impl<T, I>::f(x)`.
- std2's interfaces: `cloneable`, `equal`, `ordered`, `hashable`, `display`,
  `default_value`, `error`, `iterator`, `make_iter`, `send`, `sync`.
- No dynamic dispatch through interfaces yet; no `template<...> interface`.

## Loops

`for (T x : range)` works over a type that implements `std2::make_iter`;
the loop keeps the range borrowed. Containers expose `iter()`:

```c++
for (const std2::map_entry<int, int>^ e : m.iter()) { ... }
for (const int^ k : s.iter()) { ... }
```

Mutating the range inside the loop body is a borrow error.

## Closures

Lambdas are closures. A closure that changes something through a capture
is declared `mutable` and called with `mut f(args)`. A closure that borrows
a local can't outlive it. The parameters have lifetimes of their own, so an
argument can't be stored in a capture.

## Arithmetic

Signed overflow wraps around, a shift count is taken modulo the width, and a
floating-point number converted to an integer type saturates (0 for a NaN).
With `-fsafecxx-overflow-panic`, signed overflow and an out-of-range shift
count panic. Division by zero always panics. Use `std2::checked_add` and the
like where overflow has to be handled: `add`, `sub`, `mul`, `neg`, `abs` and
`pow` each have a `checked_` form that returns an `optional` and an
`overflowing_` form that returns `(value, bool)`. There are `wrapping_`
forms of all but `abs`, and `saturating_` forms of `add`, `sub`, `mul` and
`pow`. `std2::pow(base, exp)` is the power of an integer and panics if it
doesn't fit; `std2::signum` is the sign.

## Constant expressions

`constexpr` works as in C++, and is Rust's `const fn`. A `constexpr` safe
function can use borrows, slices (`s[i]`, `(*s)~length`), tuples, `choice`
and `match`, including arms that `return`, `break` or `continue` and
`return? r`. An index outside a slice, which panics when the program runs,
is a compile error in a constant expression.

```c++
constexpr int sum(const [int; dyn]^ s) safe {
  int t = 0;
  for (std::size_t i = 0; i < (*s)~length; ++i) t += s[i];
  return t;
}
constexpr [int; 3] values{1, 2, 3};
static_assert(sum(^const values) == 6);
constexpr std2::string_view name = "options";      // a constant view
constexpr const [int; dyn]^ all = ^const values;   // a constant slice
```

In std2 the types that don't allocate are usable: `string_view`, `optional`,
`expected`, slices and the algorithms on them (`sort`, `subslice`), checked
arithmetic, `parse<T>` for integers, tuples. `vector`, `string`, `box` and
the other containers are not, as in Rust. `rel` of an object with a
destructor is not a constant expression.

## Not available

- `throw` / `try` in safe code (use `std2::expected`).
- A user-defined `operator rel` with a body is not supported in code
  generation.
- `template for` (expansion statements) where the feature is on.
- Dynamic dispatch through interfaces, interface templates.
- Constructs the borrow checker doesn't follow (pointer to member access,
  coroutines, statement expressions carrying a lifetime) need `unsafe`.
