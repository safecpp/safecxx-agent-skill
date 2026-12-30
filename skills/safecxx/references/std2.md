# std2

`#include <std2.h>` gives all of it. For faster builds include the parts:
`<std2/core.h>` (strings, optional, expected, box, rc, containers,
algorithms, interfaces, views, time, files), `<std2/sync.h>` (atomic, arc,
mutex, condition_variable, thread), `<std2/format.h>` (format, and print
with a format string), `<std2/generator.h>` (coroutine generators),
`<std2/interop.h>` (conversions to and from `std`). One header is not part
of `<std2.h>`, because it is slow to compile: `<std2/filesystem.h>`.
`import std2;` also gives all of it, and is the
fastest to compile, once the build makes the module from
`$(clang++ -print-resource-dir)/include/std2/std2.cppm` (the commands are at
the top of that file). In one file, `#include` of a std2 header goes before
the import.

Always confirm a signature in the header before using it; std2 is not std
and is not in your training data. The headers are in the compiler's
resource directory: `$(clang++ -print-resource-dir)/include/std2/`.

| std2 | Rust | Notes |
|---|---|---|
| `string` | `String` | `s.push(U'x')` appends UTF-8 |
| `string_view` / `str`, `str/a` | `&str`, `&'a str` | |
| `string_constant` | `&'static str` | |
| `vector<T>` | `Vec<T>` | `mut v.push_back(x)`, `pop_back`, `insert(i, x)`, `remove(i)`, `clear`, `size`, `v[i]` panics out of bounds; `v.get(i)`, `get_mut(i)`, `first()`, `last()` return an `optional` borrow instead |
| `map<K, V>` | `BTreeMap<K, V>` | `mut m.insert(k, v)` returns the old value; `get`, `get_mut`, `remove`, `contains_key`; iteration yields `map_entry` (`.key`, `.value`) |
| `set`, `unordered_map`, `unordered_set`, `deque` | `BTreeSet`, `HashMap`, `HashSet`, `VecDeque` | |
| `flat_map`, `flat_set` | a sorted `Vec` | the interface of `map` and `set` |
| `stack`, `queue`, `priority_queue` | `Vec`, `VecDeque`, `BinaryHeap` | `push`, `pop` (an `optional`), `peek()` |
| `generator<T>/static f() safe { co_yield x; }` | none in stable Rust | an iterator written as a coroutine; goes through once, can't be copied; `/static` when it borrows nothing |
| `optional<T>` | `Option<T>` | choice: `.some(x)` / `.none`; `(rel o).map(f)`, `and_then`, `unwrap_or`, `(rel o).or_panic()` (Rust's `unwrap`; propagate with `return? o`) |
| `expected<T, E>` | `Result<T, E>` | choice: `.ok(v)` / `.err(e)`; `(rel r).or_panic()`, `(rel r).err_or_panic()`; `return? r` is Rust's `r?` |
| `box<T>` | `Box<T>` | `*b` reads, `*mut b = x` writes |
| `unique_ptr<T>` | `Option<Box<T>>` | |
| `rc<T>`, `arc<T>` | `Rc<T>`, `Arc<T>` | |
| `cell<T>`, `ref_cell<T>`, `unsafe_cell<T>` | `Cell`, `RefCell`, `UnsafeCell` | |
| `mutex<T>`, `lock_guard` | `Mutex<T>`, `MutexGuard` | |
| `shared_mutex<T>` | `RwLock<T>` | |
| `atomic<T>` | `AtomicI32` and the like | |
| `thread t(f, args...)`, `(rel t).join()` | `thread::spawn`, `JoinHandle<()>` | |
| `auto h = thread::spawn(f, args...)`, `(rel h).join()` | `JoinHandle<T>` | `join` gives the value, not a `Result` |
| `channel<T>()`, `channel<T>(capacity)` | `mpsc::channel`, `sync_channel` | gives a tuple: `rel ch.0` sends, `rel ch.1` receives |
| `semaphore`, `latch`, `barrier`, `once_lock<T>`, `lazy_lock<T>` | none, none, `Barrier`, `OnceLock`, `LazyLock` | a `static const` one can be named by safe code |
| `thread_local const local_key<cell<int>> k([]() safe { return cell<int>(0); });`, `k.with(f)` | `thread_local!`, `LocalKey::with` | |
| `random_engine rng{};`, `mut rng.uniform(1, 6)`, `shuffle((mut v).slice(), ^rng)` | the `rand` crate | both ends included for integers; `random_engine rng(seed)` repeats |
| `manually_drop<T>`, `forget(x)` | `ManuallyDrop`, `mem::forget` | |
| `swap(a, b)`, `replace(a, v)` | `mem::swap`, `mem::replace` | |
| `to_string(n)` | `n.to_string()` | |
| `parse<T>(s)` | `s.parse::<T>()` | returns `expected<T, parse_error>` |
| `parse<T>(s, 16)` | `T::from_str_radix(s, 16)` | |
| `s.split_once("=")`, `strip_prefix`, `strip_suffix`, `split_whitespace()`, `replace_all(a, b)` | same, `replace` | on `string_view`; from a `string` through `s.str()` |
| `join(v.iter(), ", ")` | `v.join(", ")` | |
| `sort((mut v).slice())`, `sort(s, less)`, `sort_by_key(s, key)`, `stable_sort`, `stable_sort_by_key` | `sort_unstable`, `sort_unstable_by`, ..., `sort`, `sort_by_key` | `less` and `key` take `const T^` and must be `safe` |
| `lower_bound(s, x)`, `partition_point(s, pred)`, `is_sorted(s)`, `nth_element(s, n)`, `min_by_key(it, key)` | `partition_point`, `is_sorted`, `select_nth_unstable`, `min_by_key` | |
| `is_ascii_digit(c)`, `to_ascii_uppercase(c)`, `to_digit(c, 16)` | `c.is_ascii_digit()`, ... | |
| `views::iota(0, n)`, `repeat(v, n)`, `single(v)`, `chunk(it, n)`, `slide(it, n)` | `0..n`, `iter::repeat_n`, `iter::once`, `chunks`, `windows` | |
| `args()`, `env_var(name)`, `exit(n)` | `env::args()`, `env::var(name)`, `process::exit(n)` | `argv` itself needs `unsafe` |
| `println(x)`, `print(x)` | `println!` | with a format string: `println("{} {:>6.2f}", a, b)`, checked at compile time |
| `format(...)` | `format!` | `std::format` syntax |

`cpy v` of a vector, map or box clones it (needs `is_clone_v<T>`).

## Forms that report instead of panicking

A panic is memory-safe but ends the program. Where the caller should decide
instead (a server, a library), use the form that returns the failure. The
object is left as it was.

| Panics | Reports | Returns |
|---|---|---|
| `v[i]`, `front()`, `back()` | `v.get(i)`, `get_mut(i)`, `first()`, `last()`, `first_mut()`, `last_mut()` | `optional` of a borrow |
| `v.remove(i)`, `swap_remove(i)`, `split_off(i)` | `try_remove(i)`, `try_swap_remove(i)`, `try_split_off(i)` | `optional` |
| `v.erase(a, b)`, `v.swap(i, j)` | `try_erase(a, b)`, `try_swap(i, j)` | `bool` |
| `subslice(s, b, e)`, `split_at(s, mid)` | `checked_subslice`, `checked_split_at` | `optional` |
| `rotate`, `partial_sort`, `nth_element`, `swap_ranges`, `copy` on slices | the same name with `try_` | `bool` |
| `sv.substr(pos, n)` | `sv.checked_substr(pos, n)` | `optional` |
| `sum(it)`, `product(it)` on integers | `checked_sum(it)`, `checked_product(it)` | `optional` |
| `d1 + d2`, `-`, `*`, `/` on `duration` | `checked_add`, `checked_sub`, `checked_mul`, `checked_div` | `optional` |
| `channel<T>(capacity)` | `try_channel<T>(capacity)` | `optional` of the tuple |

Running out of memory panics too. The members that allocate have a `try_`
form for it:

| Type | Forms | Returns |
|---|---|---|
| `box`, `rc`, `arc` | `try_new(t)`; `try_clone()` on `box`; `try_make_mut()` on `rc`, `arc` | `expected<box, T>` (`.err(t)` gives `t` back); `optional` |
| `vector`, `deque` | `try_reserve`, `try_resize`, `try_shrink_to_fit` | `bool` |
| | `try_push_back(t)`, `try_insert(i, t)`, `try_push_front(t)` on `deque` | `expected<(), T>`, `.err(t)` gives `t` back |
| | `try_clone()`; on `vector` also `try_with_capacity(n)`, `try_append(other)`, `try_extend(it)`, `try_insert_range`, `try_append_range` | `optional`, `expected` or `bool` |
| `string` | `try_reserve`, `try_append`, `try_assign`, `try_insert`, `try_replace`, `try_push`, `try_push_back`, `try_resize`, `try_shrink_to_fit` | `bool` |
| | `try_clone()`, `try_to_upper()`, `try_to_lower()` | `optional<string>` |
| `stack`, `queue`, `priority_queue` | `try_push(t)`; `try_clone()` on `stack`, `queue` | `expected<(), T>`; `optional` |
| the maps | `try_insert(k, v)`, `try_get_or_insert(k, v)`, `try_clone()` | `expected<..., map_entry<K, V>>`; `optional` |
| the sets | `try_insert(k)`, `try_clone()` | `expected<bool, K>`; `optional` |
| `unordered_map`, `unordered_set` | `try_reserve(n)` | `bool` |
| text | `try_format(...)`, `try_to_string(n)`, `try_display_string(x)` | `optional<string>` |

`display` has `try_fmt(self, out) -> bool` beside `fmt`. It has a default
that calls `fmt`, so it reports nothing unless the type overrides it and
writes with `try_append` and `try_push`.

No such form exists, and these panic: `cpy` and constructors, functions
that return a new container or string (`to_vector`, `replace_all`,
`operator+`), `function`, `generator`, and starting a thread.

The functions that read a file or a directory return an `expected` whose
error is an `errno` value, and running out of memory is `ENOMEM` there.

## Results that must be used

These are `[[nodiscard]]`, and the compiler warns when a call drops the
result:

- the type `expected`, whatever function returns it;
- every function whose name begins with `try_` or `checked_`, and `empty()`;
- the functions that return a guard, which would release at once: `lock`,
  `lock_shared`, `borrow`, `borrow_mut`;
- `file::flush`;
- the string functions that return new text and leave the string as it is:
  `to_upper`, `to_lower`, `trim`, `trim_start`, `trim_end`, `substr`,
  `replace_all`.

`optional` is not: dropping what `pop_back` or a map's `insert` returns is
ordinary. Discard a result that really isn't wanted with `(void)`.

## Files and directories

`#include <std2/filesystem.h>`, then `namespace fs = std2::filesystem;`. A
path is UTF-8 text, a `string_view`; there is no path type. Functions that
can fail return `expected<T, int>` with an `errno` value (`ENOENT`, ...),
which `io_error` turns into text. It is Rust's `std::fs` with the text
functions of `Path`: `fs::join(dir, name)`, `fs::extension`, `fs::stem`,
`fs::exists`, `fs::create_directory`, `fs::create_directories` and the rest.
Don't ask `exists` before opening a file; open it and handle the error.

## Conversions to and from `std`

`<std2/interop.h>`, part of `<std2.h>`, for where safe code meets code that
isn't. `from_std(s)` and `to_std(s)` convert strings, vectors and slices.
They copy the text or move the elements, except the ones that give a
`std::string_view` or a `std::span`, which only point at the original:
using those is unsafe. An object of a `std` type can only be used inside an
`unsafe` block, because its functions and destructor aren't `safe`. There
are no conversions for `std::unique_ptr`, `std::optional`, `std::map` and
the other containers: move their contents across one at a time.

## Interfaces

`cloneable`, `equal`, `ordered`, `hashable`, `display`, `default_value`,
`error`, `iterator`, `make_iter`, `send`, `sync`. Built-in and std2 types
implement them; a class implements one with `impl T : std2::ordered { ... };`.

```c++
template<std2::ordered T>
bool before(const T^ a, const T^ b) safe {
  return impl<T, std2::ordered>::lt(a, b);
}
```

## Calling std from safe code

Most `std` functions aren't `safe`. The compiler allows the ones that take
and return numbers and are defined for every argument (most of `<cmath>` and
`<bit>`, `std::numeric_limits`), and `assert`, `std::abort` and
`std::terminate`. For an integer's absolute value use `std2::abs`.
`-fsafecxx-apinotes=<file>` loads your own list (API notes format with
`SafeCxxSafe: true`). Anything else goes in an `unsafe` block.
