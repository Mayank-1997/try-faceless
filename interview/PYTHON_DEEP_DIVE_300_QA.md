# Python Deep Dive: 300 Questions and Answers

> A beginner-friendly path from basic Python knowledge to a deeper understanding of objects, memory, data structures, functions, iteration, and CPython internals.

## How to Study

Every section now has three layers:

1. **Visual model** — an ASCII diagram showing what happens internally.
2. **Code lab** — small runnable examples with expected output.
3. **Questions and answers** — the interview explanation and important trade-offs.

Use the guide actively:

- Read the visual model before starting the questions.
- Hide the expected output and predict it yourself.
- Type the examples instead of only reading them.
- Change one value and predict the new result before running the code.
- Draw the references on paper for memory and mutability examples.
- Explain each answer aloud in your own words.
- Remember: some details are specific to **CPython**, the most common Python implementation. Do not mistake every CPython optimization for a rule guaranteed by the Python language.

### Diagram legend

```text
name ──────► object       The name refers to the object
object ────► child        A container stores a reference to a child
[name: obj]               A namespace binding
(old) ✕                   A reference was removed, not necessarily the object
```

### Running the examples

Save an example as `experiment.py` and run:

```powershell
python experiment.py
```

The comments beginning with `#` show the expected result or explain the important line.

---

## 1. Python Execution and the Object Model (Q1–Q20)

### Visual model: source code, names, and objects

```text
source.py
   │ compile
   ▼
CPython bytecode
   │ execute
   ▼
Python virtual machine

Namespace                         Heap objects
┌──────────────┐                 ┌───────────────┐
│ a ───────────┼────────────────►│ list [1, 2]   │
│ b ───────────┼────────────────►│ same list     │
└──────────────┘                 └──────┬────────┘
                                       ├──► int 1
                                       └──► int 2
```

The namespace stores bindings. The list stores references to its elements. `b = a` adds another reference; it does not copy the list.

### Code lab: inspect execution and identity

```python
import dis


def add_one(value):
    return value + 1


dis.dis(add_one)  # Shows CPython bytecode instructions.

a = [1, 2]
b = a
c = [1, 2]

print(a == c)  # True: equal values
print(a is c)  # False: different list objects
print(a is b)  # True: same list object

b.append(3)
print(a)       # [1, 2, 3]: mutation is visible through a

b = [99]
print(a)       # [1, 2, 3]: rebinding b did not change a
print(b)       # [99]
```

**Questions demonstrated:** Q1–Q12 explain compilation, objects, references, identity, and namespaces. Q13–Q20 explain dynamic typing, mutability, rebinding, and type-dependent `+=` behavior.

### Q1. Does Python execute source code directly, one line at a time?

**Answer:** Not exactly. CPython first compiles source code into a lower-level instruction format called **bytecode**. The CPython virtual machine then executes that bytecode. This compilation normally happens automatically, so Python still feels like an interpreted language.

### Q2. What is bytecode?

**Answer:** Bytecode is a set of instructions for the Python virtual machine, not instructions for the physical CPU. Instructions represent operations such as loading a name, calling a function, or returning a value. The `dis` module can show the bytecode of a function.

### Q3. What is CPython?

**Answer:** CPython is the standard and most widely used implementation of Python. It is written mainly in C. Other implementations, such as PyPy, can run the same Python language but may manage memory or optimize execution differently.

### Q4. What really happens when Python runs `x = 10`?

**Answer:** Python obtains an integer object representing `10` and binds the name `x` to that object in the current namespace. `x` is not a box that stores raw integer bytes. It is a name that refers to an object.

### Q5. What information does every Python object have?

**Answer:** Every object has an **identity**, a **type**, and a **value**. Identity distinguishes the object from all other live objects. Type controls its supported behavior, and value is the data it represents.

### Q6. Is everything in Python an object?

**Answer:** Values such as integers, strings, lists, functions, classes, modules, and exceptions are objects. Because functions and classes are objects, they can be stored in lists, passed to functions, and returned from functions.

### Q7. What is a reference?

**Answer:** A reference is a connection to an object. A variable name, list element, dictionary value, or object attribute can hold a reference. Several references can point to the same object.

### Q8. What happens in `a = [1, 2]` followed by `b = a`?

**Answer:** Python creates one list and binds both `a` and `b` to it. It does not copy the list. Therefore, `b.append(3)` is visible through `a` as well.

### Q9. How can I check whether two names refer to the same object?

**Answer:** Use `a is b`. It compares identity. Use `a == b` when you want to compare values.

### Q10. Why should `is` not be used to compare strings or numbers?

**Answer:** Python may reuse some small integers or strings as an optimization, making identity tests appear to work. That reuse is not the value-comparison rule. Use `==` for values and reserve `is` mainly for singletons such as `None` or a custom sentinel.

### Q11. What does `id(obj)` return?

**Answer:** It returns an integer that uniquely identifies the object during that object's lifetime. In CPython it is commonly related to the memory address, but the language does not require that. An ID may be reused after the old object is destroyed.

### Q12. What is a namespace?

**Answer:** A namespace maps names to objects. Modules, functions, classes, and instances have namespaces of different kinds. Name lookup searches the appropriate namespaces rather than scanning all objects in memory.

### Q13. Does a Python variable have a fixed type?

**Answer:** The name does not have a fixed type; the object has a type. The same name can be rebound from an integer to a string. Type hints can describe intended use, but normal Python does not enforce them automatically at runtime.

### Q14. What does dynamic typing mean?

**Answer:** Types are checked while the program runs, and names can refer to objects of different types at different times. It does not mean objects have no type. Each object always has a specific type.

### Q15. What does strong typing mean in Python?

**Answer:** Python usually does not silently mix unrelated types. For example, `"3" + 4` raises `TypeError` rather than guessing whether to produce `7` or `"34"`. You must request the conversion explicitly.

### Q16. What happens when a name is reassigned?

**Answer:** Reassignment changes which object that name refers to. It does not modify the old object. If no references to the old object remain, that object may become eligible for cleanup.

### Q17. What is mutability?

**Answer:** A mutable object can change while keeping the same identity. Lists, dictionaries, sets, and bytearrays are mutable. Integers, strings, bytes, and tuples are immutable.

### Q18. Does immutable mean the object is stored in read-only memory?

**Answer:** No. Immutability is a behavior promised by the object's type: its visible value cannot be changed after creation. An operation that seems to change it creates a new object instead.

### Q19. Why does `x += 1` usually create a new integer?

**Answer:** Integers are immutable. Python cannot change the integer object into another value, so it computes a new integer and rebinds `x`. Any other name that referred to the old integer still refers to the old value.

### Q20. Why may `items += more` modify a list instead of replacing it?

**Answer:** Lists implement an in-place addition operation that can extend the existing list. Therefore, aliases may observe the change. This shows why `+=` behavior depends on the object's type.

---

## 2. Memory, References, and Garbage Collection (Q21–Q40)

### Visual model: reachability and cycles

```text
Live namespace                    Reachable objects
[root] ─────────────────────────► A ─────────────► B
                                   ▲               │
                                   └───────────────┘

After `del root`:

(no live root)       A ──────────► B
                     ▲             │
                     └─────────────┘

A and B keep each other's reference counts above zero, but the cycle
collector can see that no live root reaches them.
```

### Code lab: references, sizes, and cyclic collection

```python
import gc
import sys
import weakref

items = []
alias = items
print(sys.getrefcount(items))  # Includes temporary references made by this call.

del alias
print(items)                   # []: the object is still reachable through items.

child = [1, 2, 3]
outer = [child]
print(sys.getsizeof(outer))    # Size of outer, not the full child graph.

class Node:
    pass

left = Node()
right = Node()
left.other = right
right.other = left
watch = weakref.ref(left)

del left, right
gc.collect()
print(watch())                 # None: the unreachable cycle was collected.
```

```text
`sys.getsizeof(outer)`
        │
        └── counts outer list storage
              └── does NOT recursively add child and integer sizes
```

**Questions demonstrated:** Q21–Q31 cover allocation, object overhead, references, and measured size. Q32–Q40 cover retention, weak references, cyclic GC, cleanup, and memory debugging.

### Q21. Where are Python objects stored?

**Answer:** In CPython, normal Python objects are allocated in process memory managed by Python's memory allocator. Names and containers hold references to those objects. Exact placement is an implementation detail and should not control application logic.

### Q22. What is inside a typical CPython object?

**Answer:** A CPython object normally has a reference count and a pointer to its type, followed by data specific to that type. This metadata is one reason a Python integer takes more memory than a basic machine integer in C.

### Q23. What is reference counting?

**Answer:** CPython tracks how many references point to an object. Adding a reference usually increases the count, and removing one decreases it. When the count reaches zero, CPython can usually reclaim the object immediately.

### Q24. Is reference counting part of the Python language specification?

**Answer:** No. It is a CPython memory-management technique. Other Python implementations may use different garbage collectors, so portable programs must not depend on immediate destruction.

### Q25. What is garbage collection?

**Answer:** Garbage collection finds objects that the running program can no longer reach and makes their memory reusable. In CPython, reference counting does most cleanup, while a cyclic garbage collector handles certain reference cycles.

### Q26. What is a reference cycle?

**Answer:** A cycle exists when objects refer to one another in a loop. For example, list `a` contains list `b`, and `b` contains `a`. Their reference counts may remain above zero even when the program can no longer reach either list.

### Q27. How does CPython handle cycles?

**Answer:** CPython has a cyclic garbage collector that periodically examines tracked container objects. It can identify groups that reference one another but are unreachable from the live program, then collect them.

### Q28. Does `del x` delete the object immediately?

**Answer:** `del x` removes the binding named `x`. The object survives if another reference still points to it. Only when it becomes unreachable can it be reclaimed.

### Q29. Why can process memory stay high after objects are deleted?

**Answer:** Python's allocator often keeps released memory for future Python objects instead of returning it immediately to the operating system. Fragmentation and native libraries can also affect reported memory. High resident memory alone does not prove objects are still reachable.

### Q30. What does `sys.getsizeof()` measure?

**Answer:** It reports the immediate size of one object in bytes according to the implementation. For a list, it includes the list's own storage but not the full sizes of every referenced object. A complete object graph needs recursive measurement or profiling tools.

### Q31. Why does a list of one million integers use much more memory than expected?

**Answer:** The list stores one million references, and the integer objects have their own metadata and payload. Some integers may be reused, but large sets of distinct integers still require separate objects. The list's pointer array is only one part of the cost.

### Q32. What is a memory leak in Python?

**Answer:** In everyday use, it means memory keeps growing when it should be reusable. Often the cause is still-reachable objects held by caches, globals, callbacks, or queues—not a failure of the garbage collector. Native extensions can also leak memory outside Python's tracking.

### Q33. How can a global list cause memory growth?

**Answer:** If every request appends data and nothing removes it, the global list keeps references alive. Garbage collection cannot free reachable objects. The program needs a retention limit or a different storage design.

### Q34. How can a closure keep a large object alive?

**Answer:** A nested function can capture a variable from an outer function. As long as the nested function remains reachable, its closure cell can keep the captured object and everything reachable from it alive.

### Q35. What is a weak reference?

**Answer:** A weak reference points to an object without keeping it alive. It is useful for some caches or registries. The referenced object may disappear, so code must handle the weak reference returning no object.

### Q36. Why should files be closed with `with` instead of relying on garbage collection?

**Answer:** `with` closes the file at a clear and predictable point, even if an exception occurs. Garbage-collection timing differs between implementations and may be delayed. External resources need deterministic cleanup.

### Q37. What is `tracemalloc` used for?

**Answer:** It records many Python-level memory allocations and can compare snapshots. This helps find which lines are allocating growing amounts of memory. It may not see every allocation made directly by native code.

### Q38. Does calling `gc.collect()` fix all memory problems?

**Answer:** No. It can collect unreachable cycles, but it cannot free objects that are still reachable. Calling it frequently can also add pauses without fixing the real ownership problem.

### Q39. Why is `__del__` difficult to use safely?

**Answer:** Finalization timing is not a reliable resource-management contract, cycles make reasoning harder, and finalizers can even make objects reachable again. Prefer context managers and explicit lifecycle methods.

### Q40. What is the safest mental model for Python memory?

**Answer:** Think of an object graph. Names and containers create arrows to objects. Objects are reclaimable only when no live path reaches them; CPython's reference counts and cycle collector are mechanisms used to discover that condition.

---

## 3. Lists Internally (Q41–Q65)

### Visual model: a dynamic array of references

```text
List object
length = 3, capacity = 5

index       0          1          2          unused     unused
        ┌────────┬────────┬────────┬──────────┬──────────┐
array   │   ref  │   ref  │   ref  │          │          │
        └────┬───┴────┬───┴────┬───┴──────────┴──────────┘
             ▼        ▼        ▼
           obj A    obj B    obj C

append(D): use an unused slot             usually O(1)
insert(0,D): shift A, B, and C right       O(n)
resize: allocate larger pointer array      occasional O(n)
```

### Code lab: growth, shallow copies, and aliasing

```python
import sys

items = []
previous_size = sys.getsizeof(items)
for number in range(20):
    items.append(number)
    current_size = sys.getsizeof(items)
    if current_size != previous_size:
        print(f"length={len(items):2}, bytes={current_size}")
        previous_size = current_size
# Size grows in jumps because CPython reserves capacity.

original = [[1], [2]]
shallow = original.copy()
shallow.append([3])
shallow[0].append(99)

print(original)  # [[1, 99], [2]]
print(shallow)   # [[1, 99], [2], [3]]
```

```python
wrong = [[0] * 3] * 4
wrong[0][1] = 7
print(wrong)  # Every row changes because all rows are one shared list.

right = [[0] * 3 for _ in range(4)]
right[0][1] = 7
print(right)  # Only the first row changes.

numbers = [1, 2, 3, 4, 5]
numbers = [n for n in numbers if n % 2]  # Safe filtering
print(numbers)  # [1, 3, 5]
```

**Questions demonstrated:** Q41–Q48 explain dynamic arrays and complexity. Q49–Q56 show slicing, copying, repeated references, iteration, and alias-preserving mutation. Q57–Q65 cover sorting and choosing the right collection.

### Q41. How is a CPython list stored internally?

**Answer:** A list is similar to a dynamic array of references. Its main storage contains pointers to Python objects, not the full objects themselves. This gives fast indexing but makes insertions near the front expensive.

### Q42. Why is list indexing O(1)?

**Answer:** The list knows the address of its pointer array and each pointer has a fixed size. It can calculate where index `i` is stored directly. It does not need to walk through earlier elements.

### Q43. Why is list membership usually O(n)?

**Answer:** For `value in items`, Python normally checks elements from left to right until equality succeeds or the list ends. With no hash index, a missing value requires checking all elements.

### Q44. Why is `append()` called amortized O(1)?

**Answer:** Most appends place a reference into already reserved capacity and are O(1). Occasionally the list must allocate a larger array and copy references, which is O(n). Spread over many appends, the average cost per append remains constant.

### Q45. Why does a list reserve extra capacity?

**Answer:** If it allocated exactly one new position for every append, building a long list would repeatedly allocate and copy. Over-allocation reduces how often resizing happens.

### Q46. Does resizing a list copy every element object?

**Answer:** It copies references into a new internal pointer array. The element objects are not deep-copied. Aliases to those elements still point to the same objects.

### Q47. Why is `insert(0, value)` O(n)?

**Answer:** Existing references must shift one position to make room at the beginning. The amount of movement grows with list length. A `deque` is usually better for frequent operations at both ends.

### Q48. Why is `pop()` usually faster than `pop(0)`?

**Answer:** `pop()` removes the final reference, so no later elements must shift. `pop(0)` removes the first reference and shifts all remaining references left.

### Q49. What happens when a list slice is created?

**Answer:** A normal slice such as `items[2:8]` creates a new list and copies references for that range. It is a shallow copy of those positions, not a deep copy of the element objects.

### Q50. Why can a large list slice cause a memory spike?

**Answer:** The new list needs its own array of references. Both the old and new lists exist at the same time. The elements are shared, but millions of copied references still consume meaningful memory.

### Q51. What is a shallow list copy?

**Answer:** `items.copy()`, `list(items)`, and `items[:]` normally create a new outer list containing references to the same elements. Changing the new list's structure is independent, but mutating a shared nested element affects both views.

### Q52. Why does `[[0] * 3] * 4` create a common bug?

**Answer:** The inner list is created once, and the outer multiplication repeats its reference four times. All rows refer to one list. Use `[[0] * 3 for _ in range(4)]` to create separate rows.

### Q53. Does list multiplication always cause aliasing problems?

**Answer:** Repeating immutable values such as `None` or integers is normally safe because those values cannot be mutated. The danger appears when the repeated element is mutable and you expected independent objects.

### Q54. Why is changing a list while iterating risky?

**Answer:** Removing or inserting elements changes indices while the iterator is advancing. Some elements can be skipped or processed unexpectedly. Build a new list or iterate over a copy when structural changes are required.

### Q55. What is the complexity of `remove(value)`?

**Answer:** Python first searches from the beginning, which is O(n), and then shifts later references, also up to O(n). It removes only the first equal element and raises `ValueError` if no match exists.

### Q56. What does `clear()` do to aliases?

**Answer:** It removes all references from the existing list object. Every name pointing to that same list sees it become empty. Rebinding one name to `[]` would leave other aliases pointing to the old list.

### Q57. Why does `list.sort()` return `None`?

**Answer:** It changes the existing list in place. Returning `None` clearly signals mutation and prevents confusion with operations that create a new value. `sorted(iterable)` returns a new list instead.

### Q58. What sorting algorithm does CPython use for lists?

**Answer:** CPython uses Timsort, a stable algorithm that combines ideas from merge sort and insertion sort. It can take advantage of runs that are already ordered, making it efficient on many real datasets.

### Q59. What does stable sorting mean?

**Answer:** Items that have equal sort keys keep their original relative order. This allows safe multi-stage sorting and preserves earlier ordering among ties.

### Q60. How often is a `key` function called during sorting?

**Answer:** CPython's sorting design computes the key once for each element and stores it temporarily. Comparisons then use those keys. This is important when the key calculation is expensive.

### Q61. Why can a list be used as a stack?

**Answer:** `append()` and `pop()` at the end are efficient and match last-in, first-out behavior. Using index zero for a stack would cause unnecessary shifts.

### Q62. Why is a list not always a good queue?

**Answer:** Removing from the front with `pop(0)` is O(n). `collections.deque` supports efficient append and removal from both ends and is a better general queue.

### Q63. When is a list better than a set?

**Answer:** Use a list when order, duplicates, indexing, or compact iteration matters. A set is better for frequent membership tests and uniqueness, but usually uses more memory and provides no indexing.

### Q64. What is the difference between `del items[i]` and `items[i] = None`?

**Answer:** `del` removes the position and shifts later elements. Assigning `None` keeps the list length and position but replaces its reference. The correct choice depends on whether the slot should continue to exist.

### Q65. What should I remember about list performance?

**Answer:** Indexing and end operations are fast; searching and middle/front structural changes are linear. A list stores references and uses extra capacity. Choose it for ordered, indexable sequences rather than for every collection problem.

---

## 4. Tuples Internally (Q66–Q80)

### Visual model: fixed outer structure, possibly mutable children

```text
point tuple (fixed positions)
┌───────────┬───────────┬───────────┐
│ ref       │ ref       │ ref       │  positions cannot be replaced
└─────┬─────┴─────┬─────┴─────┬─────┘
      ▼           ▼           ▼
    int 10      int 20      list [30]
                                │
                                └── list content CAN change
```

### Code lab: packing, unpacking, and shallow immutability

```python
single_number = (5)
single_tuple = (5,)
print(type(single_number))  # <class 'int'>
print(type(single_tuple))   # <class 'tuple'>

record = ("Ada", 36, ["python"])
record[2].append("math")
print(record)  # ('Ada', 36, ['python', 'math'])

# record[0] = "Grace"  # TypeError: tuple positions are fixed.
# hash(record)          # TypeError: the contained list is unhashable.

first, *middle, last = (10, 20, 30, 40)
print(first)        # 10
print(middle)       # [20, 30] -- starred target becomes a list
print(last)         # 40
```

```python
# Avoid repeated immutable concatenation:
result = ()
for n in range(4):
    result += (n,)  # Creates a new tuple every time.

# Prefer building once:
buffer = [n for n in range(4)]
result = tuple(buffer)
```

**Questions demonstrated:** Q66–Q70 explain storage, shallow immutability, and hashability. Q71–Q80 cover packing, unpacking, return values, complexity, concatenation, and use cases.

### Q66. How is a tuple stored internally?

**Answer:** A tuple is a fixed-size sequence of references. Unlike a list, it does not need extra capacity for future growth. This often makes it somewhat smaller than an equivalent list.

### Q67. Why is a tuple immutable?

**Answer:** After creation, its positions cannot be added, removed, or rebound to different objects. The fixed structure makes tuples useful for records and hash keys. Immutability describes the tuple's positions, not every reachable child.

### Q68. Can a tuple contain a mutable list?

**Answer:** Yes. The tuple will always refer to the same list at that position, but the list's own contents can change. Therefore, tuple immutability is shallow rather than automatic deep immutability.

### Q69. Can every tuple be used as a dictionary key?

**Answer:** No. Every element must also be hashable. A tuple containing a list is unhashable because the list can change.

### Q70. Why does `(5)` not create a tuple?

**Answer:** Parentheses only group the expression, so `(5)` is the integer `5`. The comma creates a tuple: `(5,)` is a one-element tuple.

### Q71. What is tuple packing?

**Answer:** Writing `point = 10, 20` packs the two object references into a tuple. Parentheses are often added for readability but are not the important part.

### Q72. What is tuple unpacking?

**Answer:** `x, y = point` takes values from an iterable and binds them to names. Python checks that the number of values matches unless a starred target is used.

### Q73. What does a starred unpacking target create?

**Answer:** In `first, *middle, last = values`, `middle` becomes a new list containing the extra values. This happens even if the input is a tuple.

### Q74. Why can returning multiple values work in Python?

**Answer:** A statement such as `return x, y` creates and returns one tuple. The caller may unpack that tuple into multiple names.

### Q75. Is tuple indexing O(1)?

**Answer:** Yes for normal CPython tuples. Like a list, a tuple stores references in an indexed array, so it can calculate a position directly.

### Q76. Is searching a tuple O(1)?

**Answer:** No. Membership normally scans elements and is O(n), just like a list. Immutability does not create a search index.

### Q77. Why is repeated tuple concatenation inefficient?

**Answer:** Tuples cannot grow in place. Each concatenation creates a new tuple and copies references. Build values in a list and convert to a tuple once when construction is complete.

### Q78. When should I use a tuple instead of a list?

**Answer:** Use it for a fixed collection whose structure should not change, such as a coordinate or composite key. If positions have business meanings, a named tuple or dataclass may be easier to understand.

### Q79. Does tuple immutability make code automatically thread-safe?

**Answer:** No. A tuple can refer to mutable, non-thread-safe objects. Thread safety depends on the full reachable state and the operations being performed.

### Q80. Why can `tuple(existing_tuple)` return the same object?

**Answer:** Because the input is already an immutable tuple, making another identical outer object may be unnecessary. Code must care about value and documented behavior, not assume a copy has a new identity.

---

## 5. Dictionaries Internally — Foundations (Q81–Q100)

### Visual model: hash, probe, and equality

```text
lookup `table[key]`
       │
       ▼
  hash(key) = H
       │
       ▼
choose initial table slot ── occupied by another key? ──► probe another slot
       │                                                       │
       ▼                                                       ▼
compare candidate key == requested key ◄───────────────────────┘
       │
       ├── equal ──► return associated value
       └── empty ──► key is missing
```

A collision means two keys compete for a location; it does **not** mean one value is lost.

### Code lab: collisions, equality, and key stability

```python
class CollidingKey:
    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return 42  # Deliberately force collisions for this experiment.

    def __eq__(self, other):
        return isinstance(other, CollidingKey) and self.value == other.value


first = CollidingKey("first")
second = CollidingKey("second")
data = {first: 1, second: 2}

print(data[first])   # 1: equality distinguishes colliding keys
print(data[second])  # 2
```

```python
person = {"name": "Ada", "skills": ["python"]}
copy_of_person = person.copy()
copy_of_person["skills"].append("sql")

print(person)  # Nested skills list is shared by the shallow copy.

scores = {"Ada": 90, "Lin": 80}
view = scores.keys()
scores["Grace"] = 95
print(list(view))  # The dynamic view includes Grace.
```

**Questions demonstrated:** Q81–Q89 explain hash tables, collisions, hashability, and invariants. Q90–Q100 explain insertion order, growth, memory use, views, mutation, and shallow copying.

### Q81. How is a CPython dictionary implemented?

**Answer:** It is a compact hash table. It uses a key's hash to find likely storage positions quickly, then uses equality to confirm a match. Values are associated with the matching keys.

### Q82. What is a hash value?

**Answer:** A hash is an integer produced from an object by `hash(obj)`. Dictionaries use it to choose where to search in the table. Different objects can legally have the same hash.

### Q83. Why are dictionary lookups usually O(1)?

**Answer:** A good hash spreads keys across the table, allowing Python to inspect only a small number of positions. This is an average-case guarantee, not an absolute promise for every possible collision pattern.

### Q84. What is a hash collision?

**Answer:** It happens when different keys produce the same hash or lead to competing table positions. Python probes other positions and uses equality checks to find the correct key. A collision does not normally lose data.

### Q85. Why must dictionary keys be hashable?

**Answer:** The dictionary needs a stable hash to find the same table location later. The key must also have stable equality behavior while stored. Most mutable containers are therefore unhashable.

### Q86. Why can a string be a key but a list cannot?

**Answer:** A string is immutable, so its value and hash remain stable. A list can change after insertion, which could make its old table location incorrect. Python prevents that problem by making lists unhashable.

### Q87. Can a tuple be a dictionary key?

**Answer:** Yes, but only if every element in the tuple is hashable. A tuple containing only strings and integers works; a tuple containing a list does not.

### Q88. What rule connects equality and hashing?

**Answer:** If `a == b` is true, `hash(a)` and `hash(b)` must be equal. Equal hashes do not require equal values because collisions are allowed.

### Q89. Why is changing a custom key after insertion dangerous?

**Answer:** If fields used by `__hash__` or `__eq__` change, the dictionary may search in a different place and fail to find the key. Hash keys should act as immutable values while stored.

### Q90. Does a dictionary preserve order?

**Answer:** Modern Python guarantees insertion order. Iteration returns keys in the order they were inserted. This does not mean keys are automatically sorted.

### Q91. What happens to order when an existing key is updated?

**Answer:** Updating its value normally keeps the key in its existing insertion position. Deleting the key and inserting it again places it at the end.

### Q92. How does a dictionary grow?

**Answer:** It keeps free table space so lookups remain fast. As entries increase, CPython occasionally allocates a larger table and reorganizes indexing information. Individual growth steps are expensive, but they happen infrequently.

### Q93. Why does a dictionary use more memory than a list of values?

**Answer:** It stores keys, values, hashes or indexing information, and unused table capacity needed for fast probing. That extra structure buys quick key lookup.

### Q94. What does `key in mapping` check?

**Answer:** It checks whether the key exists. It does not search the values. Searching `value in mapping.values()` generally requires a linear scan.

### Q95. What is the difference between `d[key]` and `d.get(key)`?

**Answer:** `d[key]` raises `KeyError` when the key is missing. `d.get(key)` returns `None` or a supplied default. Use the form that matches whether absence is exceptional.

### Q96. Why can `get(key)` be unclear when `None` is a valid value?

**Answer:** Both a missing key and a stored `None` produce `None`. Use `key in d`, handle `KeyError`, or provide a unique sentinel object to distinguish the cases.

### Q97. Are `d.keys()`, `d.values()`, and `d.items()` lists?

**Answer:** No. They are dynamic view objects connected to the dictionary. If the dictionary changes, the views reflect the change.

### Q98. Why is changing dictionary size during iteration unsafe?

**Answer:** Insertion or deletion changes the table while the iterator is tracking its progress. Python normally raises `RuntimeError`. Iterate over `list(d)` or build changes separately when necessary.

### Q99. Is `dict.copy()` a deep copy?

**Answer:** No. It creates a new dictionary structure but reuses references to the same keys and values. Mutating a nested value can still affect both dictionaries.

### Q100. What is the key mental model for a dictionary?

**Answer:** It is an insertion-ordered mapping backed by a hash table. Fast behavior depends on stable, well-designed hashes and equality. Its operations normally copy or store references rather than recursively copying objects.

## 6. Dictionaries Internally — Practical Behavior (Q101–Q120)

### Visual model: one logical key, defaults, and merge order

```text
True == 1 and hash(True) == hash(1)

insert True ──► one dictionary entry
insert 1    ──► updates that same logical key

left | right:
left values loaded first ──► repeated keys overwritten by right
```

### Code lab: equal keys, eager defaults, and shared defaults

```python
mapping = {True: "boolean"}
mapping[1] = "integer"
print(mapping)       # {True: 'integer'}
print(len(mapping))  # 1


def expensive_default():
    print("default was built")
    return []

existing = {"items": [1]}
value = existing.get("items", expensive_default())
# Prints "default was built" even though the key exists.
```

```python
wrong = dict.fromkeys(["a", "b"], [])
wrong["a"].append(1)
print(wrong)  # {'a': [1], 'b': [1]} -- one shared list

right = {key: [] for key in ["a", "b"]}
right["a"].append(1)
print(right)  # {'a': [1], 'b': []}

left = {"theme": "light", "timeout": 10}
right = {"timeout": 30, "debug": True}
print(left | right)  # right-hand timeout wins
```

**Questions demonstrated:** Q101–Q110 cover equality, defaults, merging, and duplicate keys. Q111–Q120 cover mutable values, persistent hashes, custom equality, views, and data-model choices.

### Q101. What happens if two keys are equal?

**Answer:** A dictionary treats them as the same key because equal keys must also have equal hashes. Assigning through the second equal key updates the existing entry's value rather than creating a separate logical key.

### Q102. Why can `True` and `1` behave as the same dictionary key?

**Answer:** `bool` is a subclass of `int`, `True == 1`, and their hashes are equal. A dictionary therefore treats them as one key. Avoid mixing booleans and numbers when they have different domain meanings.

### Q103. What does `setdefault()` do?

**Answer:** It returns the existing value when the key exists. Otherwise it stores and returns the supplied default. The default expression is evaluated before the method call, even if it is not used.

### Q104. What is `defaultdict`?

**Answer:** It calls a factory to create a value when a missing key is accessed with square brackets. It is useful for grouping or counting. Unlike `get()`, the access can insert a new entry.

### Q105. Why is `dict.fromkeys(keys, [])` usually a bug?

**Answer:** The empty list is created once, and every key stores a reference to that same list. Appending through one value appears under all keys. Use a comprehension to create one list per key.

### Q106. What does `dict.update()` do with nested dictionaries?

**Answer:** It performs a shallow update. If a top-level key matches, the new value replaces the old value; nested dictionaries are not automatically merged. Deep-merge behavior needs an explicit policy.

### Q107. How does the dictionary merge operator work?

**Answer:** `a | b` creates a new dictionary, with values from `b` winning for repeated keys. `a |= b` updates `a` in place. Both are shallow operations.

### Q108. Why is `d.get(key, expensive())` sometimes wasteful?

**Answer:** Function arguments are evaluated before the call, so `expensive()` runs even when the key exists. Use an explicit membership check, `try/except`, or another lazy design.

### Q109. When is catching `KeyError` better than checking membership first?

**Answer:** When the key is normally present, direct lookup avoids performing two searches. Catch only the lookup you expect to fail so that an unrelated `KeyError` is not accidentally hidden.

### Q110. What does a dictionary comprehension do with duplicate generated keys?

**Answer:** Later values overwrite earlier values for the same key. The key's original insertion position remains unless it was deleted. If duplicates are errors, detect them explicitly rather than relying on overwriting.

### Q111. Can dictionary values be mutable?

**Answer:** Yes. Only keys need hash stability. Values may be lists, dictionaries, sets, or any other objects.

### Q112. Why should built-in `hash()` values not be stored in a database?

**Answer:** Hashes for types such as strings are intentionally randomized across processes for security. They are also implementation-dependent and collision-prone. Use a stable content digest when you need a persistent fingerprint.

### Q113. What happens when a dictionary key has a very poor hash function?

**Answer:** Many keys collide, causing more probes and equality checks. Average O(1) behavior can move toward O(n). A custom hash should distribute realistic values well and remain consistent with equality.

### Q114. Can an object's equality method run during dictionary lookup?

**Answer:** Yes. Hashing chooses candidate positions, and equality confirms the key. Slow, stateful, or exception-raising equality methods can therefore make dictionary operations surprising.

### Q115. Why should `__eq__` return `NotImplemented` for unsupported types?

**Answer:** It gives the other operand a chance to handle the comparison and lets Python apply normal fallback behavior. Returning `False` immediately can prevent a valid reflected comparison.

### Q116. What happens when a class defines equality but not a safe hash?

**Answer:** Python often makes instances unhashable by setting `__hash__` to `None`. This prevents mutable value-based objects from silently breaking dictionaries and sets.

### Q117. What is a dictionary view set operation?

**Answer:** Key views, and item views when entries are hashable, support set-like operations such as intersection. This can compare dictionary keys without first creating explicit sets, although the resulting operation may still allocate a result.

### Q118. When might a list of key-value pairs be better than a dictionary?

**Answer:** It can preserve duplicate keys, represent a very small ordered sequence, or match a protocol where repeated fields matter. A dictionary is better when keys are unique and fast lookup is needed.

### Q119. How can I create a safe composite dictionary key?

**Answer:** Use an immutable value such as a tuple of normalized, hashable fields or a frozen value object. Make sure equality and hashing use the same stable fields.

### Q120. How should I choose between a dictionary and a class?

**Answer:** A dictionary is flexible for dynamic keys and serialized data. A class or dataclass is clearer when fields and behavior form a stable domain model. Type checking and editor support are usually better with a defined model.

---

## 7. Sets and Frozensets (Q121–Q140)

### Visual model: a hash table containing keys only

```text
set = {A, B, C}

hash(A) ──► slot 5 ──► A
hash(B) ──► slot 1 ──► B       no separate values
hash(C) ──► slot 8 ──► C       unused slots keep probing fast

List membership:  A? B? C? ...       O(n)
Set membership:   hash ─► few slots   average O(1)
```

### Code lab: uniqueness, order preservation, and set algebra

```python
values = [3, 1, 3, 2, 1]
print(set(values))                 # Unique, but do not depend on display order.
print(list(dict.fromkeys(values))) # [3, 1, 2]: unique, first-seen order

requested = {"read", "write"}
allowed = {"read", "write", "delete"}
print(requested <= allowed)        # True: every request is allowed

current = {1, 2, 3}
incoming = {3, 4}
print(current | incoming)  # {1, 2, 3, 4}: union
print(current & incoming)  # {3}: intersection
print(current - incoming)  # {1, 2}: difference
print(current ^ incoming)  # {1, 2, 4}: symmetric difference
```

```python
roles = frozenset({"admin", "editor"})
cache = {roles: "compiled permissions"}  # frozenset can be a key
print(cache[roles])

items = {1, 2}
items.discard(9)  # No error.
# items.remove(9) # KeyError.
```

**Questions demonstrated:** Q121–Q129 explain set storage, membership, hashability, order, and frozenset. Q130–Q140 cover algebra, complexity, mutation safety, and collection choice.

### Q121. How is a set implemented?

**Answer:** A CPython set is a hash table that stores unique elements without separate values. Membership uses hashing and equality, similar to dictionary-key lookup.

### Q122. Why is set membership usually O(1)?

**Answer:** The element's hash points the search toward a small number of table positions. Good hash distribution keeps the average number of probes low.

### Q123. Why must set elements be hashable?

**Answer:** The set must find the element again using the same hash and equality behavior. If an element changed its hash while stored, membership and removal could fail.

### Q124. Why is a set not simply a list without duplicates?

**Answer:** It uses a different internal structure optimized for membership and uniqueness. It does not support indexing and normally uses more memory than a list because the hash table needs empty slots.

### Q125. Does a set preserve insertion order?

**Answer:** Python does not guarantee set insertion order as a language contract. Its observed order can be influenced by hashes, resizing, and process hash randomization. Do not expose or test set order without sorting it.

### Q126. How can I remove duplicates while preserving order?

**Answer:** For hashable elements, `list(dict.fromkeys(items))` preserves the first occurrence order. An explicit loop using a `seen` set is more flexible when a custom key is needed.

### Q127. What is the difference between `remove()` and `discard()`?

**Answer:** Both remove an element, but `remove()` raises `KeyError` if it is absent. `discard()` does nothing when absent, which is useful for idempotent cleanup.

### Q128. What is `frozenset`?

**Answer:** It is an immutable set. Because it cannot change, it is hashable when its elements are hashable and can be used as a dictionary key or as an element of another set.

### Q129. Why can `{}` not create an empty set?

**Answer:** That syntax was already assigned to an empty dictionary. Use `set()` for an empty set. A nonempty set literal uses braces, such as `{1, 2}`.

### Q130. What is union?

**Answer:** `a | b` returns elements that appear in either set. `a.update(b)` changes `a` in place. The non-mutating operator allocates a new result.

### Q131. What is intersection?

**Answer:** `a & b` returns elements present in both sets. It is useful for shared permissions, common IDs, or overlap detection.

### Q132. What is set difference?

**Answer:** `a - b` contains elements in `a` that are not in `b`. Direction matters: `a - b` and `b - a` answer different questions.

### Q133. What is symmetric difference?

**Answer:** `a ^ b` contains elements in exactly one of the sets, but not both. It can identify mismatches between two collections.

### Q134. What do subset and superset mean?

**Answer:** `a <= b` means every element of `a` is in `b`. `a >= b` means `a` contains every element of `b`. These operations express permission and requirement checks clearly.

### Q135. What does `isdisjoint()` do?

**Answer:** It reports whether two collections share no elements. It can stop as soon as an overlap is found and communicates intent better than constructing an intersection only to test emptiness.

### Q136. Why can converting a list to a set be slower for one tiny lookup?

**Answer:** Building the set is O(n) and allocates a hash table. For a tiny list and one search, a linear scan may be cheaper. A set helps when it is reused for many membership checks.

### Q137. Why can set elements appear to disappear after mutation?

**Answer:** This occurs with a badly designed custom object whose hash-relevant state changes while stored. The set searches using the new hash but the object sits according to its old hash. Elements should remain hash-stable.

### Q138. Can a set contain a tuple?

**Answer:** Yes, if every item in the tuple is hashable. A tuple containing a list cannot be a set element.

### Q139. When is a list better than a set?

**Answer:** Use a list when you need duplicates, stable sequence order, indexing, or lower overhead for a small collection. Use a set when uniqueness and repeated membership checks dominate.

### Q140. What is the most important set invariant?

**Answer:** Equal elements must have equal, stable hashes while inside the set. Without that invariant, uniqueness and membership cannot work reliably.

---

## 8. Strings, Unicode, Bytes, and Bytearray (Q141–Q165)

### Visual model: text crosses a byte boundary

```text
Python application                         File / network
Unicode str                                raw bytes
"café"                                    b'caf\xc3\xa9'
    │                                           ▲
    └──── encode('utf-8') ──────────────────────┘
    ◄─── decode('utf-8') ───────────────────────┘

One visible symbol ≠ always one code point ≠ always one byte
```

### Code lab: encoding, normalization, and immutability

```python
import unicodedata

text = "café"
payload = text.encode("utf-8")
print(payload)                  # b'caf\xc3\xa9'
print(len(text), len(payload))  # 4 code points, 5 UTF-8 bytes
print(payload.decode("utf-8")) # café
print(payload[3])               # 195: bytes indexing returns an integer
```

```python
composed = "é"
decomposed = "e\u0301"
print(composed == decomposed)  # False: different code-point sequences

left = unicodedata.normalize("NFC", composed)
right = unicodedata.normalize("NFC", decomposed)
print(left == right)           # True after agreed normalization

parts = ["Python", " ", "internals"]
message = "".join(parts)
print(message)                 # Python internals
```

```python
buffer = bytearray(b"cat")
buffer[0] = ord("b")
print(buffer)  # bytearray(b'bat'): mutable bytes

print("https://site".removeprefix("https://"))  # site
print("abba".strip("ab"))                       # '' -- removes characters
```

**Questions demonstrated:** Q141–Q151 cover Unicode, encoding, code points, normalization, and immutable strings. Q152–Q165 cover bytes, bytearray, file boundaries, case folding, interning, parsing, and signatures.

### Q141. How does Python represent text?

**Answer:** Python `str` objects represent Unicode text. They are sequences of Unicode code points at the language level, not raw UTF-8 bytes.

### Q142. What is Unicode?

**Answer:** Unicode assigns numbers called code points to characters and text symbols from many writing systems. Encodings such as UTF-8 define how those code points are stored as bytes.

### Q143. What is encoding?

**Answer:** Encoding converts a string into bytes according to rules such as UTF-8. For example, `text.encode("utf-8")` prepares text for a file or network protocol that expects UTF-8 bytes.

### Q144. What is decoding?

**Answer:** Decoding converts bytes into a string using an encoding. The sender and receiver must agree on that encoding. Using the wrong one can raise an error or produce incorrect text.

### Q145. Why can `len(text)` differ from the number of visible characters?

**Answer:** `len()` counts Unicode code points, while a visible user-perceived character can use multiple code points, such as a letter plus a combining mark. Emoji sequences can also contain several code points.

### Q146. Why can two visually identical strings compare unequal?

**Answer:** Unicode can represent some text using different code-point sequences. Normalization with `unicodedata.normalize()` can convert text to a consistent form when the domain requires it.

### Q147. Why are strings immutable?

**Answer:** Their content cannot be changed after creation. This allows safe sharing and hashability. Operations such as replacement or concatenation return new strings.

### Q148. Does `text += piece` mutate the original string?

**Answer:** No. It creates or obtains a new string and rebinds the name. CPython may optimize some cases, but code should still reason about strings as immutable.

### Q149. Why is `''.join(parts)` recommended for many pieces?

**Answer:** It clearly describes one final assembly and can allocate the result efficiently after considering all parts. Repeated concatenation may create many intermediate strings and copy content repeatedly.

### Q150. How are strings indexed?

**Answer:** Indexing returns a one-character string representing one code point. It does not return a byte. The byte length depends on the encoding chosen later.

### Q151. Why is slicing UTF-8 bytes dangerous?

**Answer:** UTF-8 characters can occupy multiple bytes. A byte slice may cut through a character, producing invalid UTF-8 that cannot be decoded normally.

### Q152. What is the difference between `str` and `bytes`?

**Answer:** `str` is Unicode text. `bytes` is an immutable sequence of values from 0 to 255 used for encoded text or arbitrary binary data. Crossing an I/O boundary often requires explicit encoding or decoding.

### Q153. Why does `b"ABC"[0]` return an integer?

**Answer:** A bytes object is a sequence of byte values, so indexing returns the numeric value `65`. Slicing returns another bytes object because it represents a sequence of bytes.

### Q154. What is `bytearray`?

**Answer:** It is a mutable sequence of bytes. It is useful when a binary buffer must be modified in place. It cannot be used as a dictionary key because it is mutable and unhashable.

### Q155. Why should source text, file text, and network bytes be distinguished?

**Answer:** Text logic should work with `str`, while protocols and storage work with bytes under an encoding contract. Mixing them causes type errors, corrupted text, or platform-dependent behavior.

### Q156. Why should file encoding be specified explicitly?

**Answer:** The operating system's default encoding can differ across computers. `open(path, encoding="utf-8")` makes behavior predictable when UTF-8 is the data contract.

### Q157. What do encoding error policies do?

**Answer:** Policies such as `strict`, `replace`, and `ignore` decide what happens to invalid data. `ignore` can silently lose information, so strict handling is safer unless the application explicitly accepts loss.

### Q158. Why is `casefold()` sometimes better than `lower()`?

**Answer:** `casefold()` performs a stronger Unicode-aware transformation intended for case-insensitive comparison. The correct normalization still depends on domain and locale rules.

### Q159. What is string interning?

**Answer:** Python may reuse one object for equal strings, especially identifier-like strings, to save memory and speed some operations. It is an optimization, not a reason to compare string identity with `is`.

### Q160. What is the difference between `strip()` and `removeprefix()`?

**Answer:** `strip(chars)` removes any of the listed characters repeatedly from both ends. `removeprefix(prefix)` removes one exact prefix. Using `strip("http://")` does not mean “remove this exact URL prefix.”

### Q161. Why can secrets in strings be hard to erase from memory?

**Answer:** Strings are immutable, so creating a replacement does not overwrite every old copy. Internals, temporary values, logs, and allocator behavior may retain data. Avoid keeping secrets longer than needed and use specialized designs for strict memory-erasure requirements.

### Q162. What happens when a string is sliced?

**Answer:** In ordinary modern Python behavior, a new string value is produced for a nontrivial slice. A huge source string is not normally kept alive only as backing storage for a tiny slice, but slicing still copies the selected content.

### Q163. Why is string search not always simple O(n)?

**Answer:** Implementations can use optimized substring-search algorithms, and cost depends on both the text and pattern. For high-level reasoning, it is enough to know search cost grows with input and should not be repeated carelessly in nested loops.

### Q164. Why must text be normalized before signing or hashing in some systems?

**Answer:** Visually identical text can have different byte encodings if its code-point sequence differs. A signature is calculated from exact bytes. Both sides need the same normalization and encoding rules.

### Q165. What is the safe rule for text boundaries?

**Answer:** Keep human text as `str` inside application logic. Encode to bytes when writing to a byte-based boundary and decode bytes when reading. Make encoding, normalization, and error behavior explicit.

---

## 9. Integers, Floats, Booleans, and Truth (Q166–Q180)

### Visual model: exact integers and approximate binary floats

```text
Python int
small value ──► a few internal digits
huge value  ──► more internal digits ──► more memory and CPU

Decimal 0.1                         Binary floating point
1 / 10                              nearest representable binary fraction
exact in base 10                    usually an approximation
```

### Code lab: precision, truthiness, and numeric edge cases

```python
import math
from decimal import Decimal
from fractions import Fraction

print(0.1 + 0.2)                    # 0.30000000000000004
print(0.1 + 0.2 == 0.3)             # False
print(math.isclose(0.1 + 0.2, 0.3)) # True

print(Decimal("0.1") + Decimal("0.2"))  # Decimal('0.3')
print(Fraction(1, 10) + Fraction(2, 10)) # 3/10
```

```python
value = 0
print(bool(value))  # False, but zero may still be valid business data.

missing = None
if missing is None:
    print("No value was provided")

print(True == 1)             # True
print({True: "yes", 1: "one"})  # One logical key
print(-3 // 2)               # -2: floor toward negative infinity

nan = float("nan")
print(nan == nan)            # False
```

**Questions demonstrated:** Q166–Q171 cover arbitrary-precision integers and numeric representations. Q172–Q180 cover booleans, truth protocols, missing values, NaN, floor division, safety, and choosing a numeric type.

### Q166. Are Python integers fixed to 32 or 64 bits?

**Answer:** No. Python integers use arbitrary precision and grow to hold larger values, limited mainly by available memory and safety limits. Larger integers require more memory and more CPU work.

### Q167. Is integer arithmetic always O(1)?

**Answer:** No. It looks constant-time for machine-sized everyday values, but operations on integers with millions of digits take longer. Complexity depends on the number of digits.

### Q168. Why is `0.1` not exact as a normal float?

**Answer:** Most Python floats use binary IEEE-754 representation. Just as one third repeats in decimal, many decimal fractions repeat in binary and must be rounded.

### Q169. Why can `0.1 + 0.2 == 0.3` be false?

**Answer:** Each value is represented by a nearby binary fraction, and the rounding errors do not produce exactly the same stored value. Use `math.isclose()` for approximate scientific comparisons.

### Q170. When should `Decimal` be used?

**Answer:** Use it when decimal rules must be represented explicitly, such as financial calculations with defined rounding. Construct it from strings like `Decimal("0.1")`, not from an already-inexact float.

### Q171. When is `Fraction` useful?

**Answer:** It represents rational numbers exactly as a numerator and denominator. It is useful for exact ratios, though values and calculation cost can grow.

### Q172. Why is `bool` related to `int`?

**Answer:** In Python, `bool` is a subclass of `int`; `True` behaves like `1` and `False` like `0` in many numeric contexts. This is historically convenient but can cause surprising key collisions or unclear domain models.

### Q173. How does Python decide truthiness?

**Answer:** It first calls `__bool__()` when available. Otherwise it may use `__len__()`, where zero means false. Most objects are true by default.

### Q174. Which common values are false?

**Answer:** `None`, `False`, numeric zero values, and empty containers or strings are false. This does not mean they have the same business meaning.

### Q175. Why can `if value:` be wrong?

**Answer:** It groups all false values together. If zero is valid and only `None` means missing, use `if value is None:`. Conditions should match domain meaning, not just convenience.

### Q176. What is NaN?

**Answer:** NaN is a floating-point “not a number” value used for undefined or missing numeric results. It has unusual semantics: a NaN is not equal to itself.

### Q177. Why can NaN cause collection surprises?

**Answer:** Equality-based deduplication and validation may not behave as expected because NaN values compare unequal. Systems should define whether NaN and infinity are accepted and normalize or reject them when needed.

### Q178. What is integer floor division?

**Answer:** `a // b` rounds the mathematical quotient downward toward negative infinity. Therefore, `-3 // 2` is `-2`, not `-1`. This matters for negative buckets and indices.

### Q179. Why should huge numeric input be limited?

**Answer:** Arbitrary-precision parsing and arithmetic consume CPU and memory based on digit count. Very large untrusted values can become a denial-of-service risk. Modern Python also applies limits to some integer string conversions.

### Q180. What numeric type should I choose?

**Answer:** Use `int` for whole numbers, `float` for approximate scientific values, `Decimal` for controlled decimal arithmetic, and `Fraction` for exact rational values. Choose according to domain rules, not only syntax.

---

## 10. Copying, Aliasing, and Nested Objects (Q181–Q200)

### Visual model: assignment, shallow copy, and deep copy

```text
Assignment:                 Shallow copy:
a ──► outer                 a ──► outer A ──► child
b ──────▲                   b ──► outer B ──────▲

same outer object           new outer, shared child

Deep copy:
a ──► outer A ──► child A
b ──► outer B ──► child B

new graph, subject to each object's copy rules
```

### Code lab: observe all three behaviors

```python
from copy import copy, deepcopy

original = {"users": [{"name": "Ada"}]}
alias = original
shallow = copy(original)
deep = deepcopy(original)

alias["active"] = True
shallow["users"][0]["name"] = "Grace"
deep["users"][0]["name"] = "Lin"

print(original)
# {'users': [{'name': 'Grace'}], 'active': True}

print(shallow)
# {'users': [{'name': 'Grace'}]}

print(deep)
# {'users': [{'name': 'Lin'}]}
```

```text
original ─► dict ─► users list ─► user dict ◄─ shallow
alias ───────▲

deep ─────► new dict ─► new list ─► new user dict
```

```python
class Service:
    def __deepcopy__(self, memo):
        raise TypeError("A live service connection must not be copied")
```

**Questions demonstrated:** Q181–Q188 explain aliasing, shallow/deep copy, memoization, and serialization limits. Q189–Q200 cover ownership, defensive copying, custom copy rules, debugging, and object-graph reasoning.

### Q181. What is aliasing?

**Answer:** Aliasing means two or more references point to the same object. A mutation through one reference is visible through the others. It is useful when intentional and a common source of bugs when accidental.

### Q182. Does assignment copy an object?

**Answer:** Normally no. Assignment binds a name or container position to an existing object. Explicit construction or a copying operation is needed when a separate object is required.

### Q183. What is a shallow copy?

**Answer:** It creates a new outer container and copies references to its elements. Nested mutable objects remain shared. Examples include `list.copy()` and `dict.copy()`.

### Q184. What is a deep copy?

**Answer:** `copy.deepcopy()` recursively copies much of an object graph. It uses a memo table to avoid repeatedly copying the same object and to handle cycles. It does not guarantee that copying every resource is meaningful.

### Q185. Why can deep copy be dangerous?

**Answer:** It may be slow, use large amounts of memory, or duplicate objects that should keep one identity. Files, locks, sockets, database sessions, and caches need explicit lifecycle rules rather than blind copying.

### Q186. How does deep copy handle shared children?

**Answer:** Its memoization normally preserves sharing inside the copied graph. If two original fields point to one child, the copied fields generally point to one copied child rather than two unrelated copies.

### Q187. How does deep copy handle cycles?

**Answer:** It records objects it has already started copying. When the cycle reaches the same object again, it uses the recorded copy instead of recursing forever.

### Q188. Is serialization a safe replacement for deep copy?

**Answer:** Not generally. JSON loses custom types, tuple identity, non-string keys, shared references, cycles, and possibly numeric precision. Serialization is for crossing a format boundary, not a universal copy operation.

### Q189. How can an API protect internal mutable state?

**Answer:** It can return an immutable view, a shallow copy, an iterator, or a carefully designed read-only interface. The choice depends on whether nested objects also need protection and on copying cost.

### Q190. Is a read-only outer container deeply immutable?

**Answer:** No. A tuple or read-only mapping can still refer to mutable values. Deep immutability requires every reachable part that matters to be immutable or safely encapsulated.

### Q191. Why is defensive copying useful?

**Answer:** It prevents callers and implementations from accidentally sharing mutable ownership. However, copying large structures on every call can be expensive, so APIs should document ownership and mutation rules clearly.

### Q192. What is ownership in Python if memory is managed automatically?

**Answer:** It means deciding who is allowed to mutate an object and who controls its lifecycle or external resources. Garbage collection does not replace architectural ownership rules.

### Q193. Why does a copied list still show changes to a nested dictionary?

**Answer:** The list copy duplicated only the outer reference array. Both lists still point to the same dictionary. Copy the nested data or redesign mutation ownership if independence is required.

### Q194. What does `copy.copy()` do?

**Answer:** It requests a shallow copy using Python's copy protocol. Built-in and custom objects can define how that copy is produced. It is not always identical to calling a type constructor, though results often resemble one another.

### Q195. Can custom classes control copying?

**Answer:** Yes. They can implement `__copy__` and `__deepcopy__`. This is useful for excluding caches, preserving shared resources, or forbidding unsafe duplication.

### Q196. Why is explicit reconstruction sometimes better than deep copy?

**Answer:** Reconstructing the desired fields makes business intent visible. It can preserve identity-bearing services while copying only actual value data. Generic deep copy cannot know those domain rules.

### Q197. What is copy-on-write?

**Answer:** Data is initially shared and copied only when a writer needs to change it. This can save memory but requires careful design to prevent accidental mutation and is not a general automatic behavior of Python containers.

### Q198. How can object IDs help debug aliasing?

**Answer:** Printing `id()` values can show that two paths lead to the same live object. Use this only for diagnosis; object IDs are not stable business identifiers.

### Q199. What question should I ask before copying?

**Answer:** Ask which parts need independent identity and which should remain shared. Also ask who may mutate them, how large the graph is, and whether it contains external resources.

### Q200. What is the safest copying mental model?

**Answer:** Draw the object graph. Assignment adds another arrow; shallow copy creates one new outer node with old child arrows; deep copy attempts to build a corresponding graph according to copy rules.

## 11. Functions and Argument Passing (Q201–Q225)

### Visual model: call by sharing

```text
Caller namespace                 Function frame
items ───────────────┐           parameter ───────┐
                     └───────────────┬────────────┘
                                     ▼
                                same list object

parameter.append(x)  ──► mutates shared object
parameter = [...]    ──► only rebinds local parameter
```

### Code lab: mutation, rebinding, defaults, and sentinels

```python
def change(values):
    values.append("shared mutation")
    values = ["local replacement"]
    print("inside:", values)


outside = []
change(outside)
print("outside:", outside)  # ['shared mutation']
```

```python
# Wrong: one list is created when def executes.
def remember_wrong(value, history=[]):
    history.append(value)
    return history

print(remember_wrong(1))  # [1]
print(remember_wrong(2))  # [1, 2]

_MISSING = object()

def remember(value, history=_MISSING):
    if history is _MISSING:
        history = []
    history.append(value)
    return history

print(remember(1))  # [1]
print(remember(2))  # [2]
```

```python
def connect(host, /, *, timeout=10, verify_tls=True):
    print(host, timeout, verify_tls)

connect("example.com", timeout=5, verify_tls=False)
# `host` is positional-only; the options are keyword-only.
```

**Questions demonstrated:** Q201–Q214 cover function objects, call-by-sharing, argument evaluation, defaults, and parameter kinds. Q215–Q225 cover higher-order functions, frames, side effects, partial application, wrappers, and the complete call model.

### Q201. Are functions objects in Python?

**Answer:** Yes. A function object contains executable code plus information such as defaults, annotations, globals, and closure cells. It can be assigned to a name, placed in a collection, passed as an argument, or returned.

### Q202. How are arguments passed to a function?

**Answer:** Python uses **call by sharing**. Parameters become local names referring to the same objects supplied by the caller. This explains why mutation can be visible but rebinding a parameter is not.

### Q203. Why does appending to a list parameter affect the caller?

**Answer:** The parameter and caller's name refer to the same list. `append()` mutates that object. No new list is created by the function call.

### Q204. Why does assigning a new list to the parameter not affect the caller's name?

**Answer:** Rebinding changes only the function's local name. The caller's name still refers to its original list. Returning the new value lets the caller choose to rebind its own name.

### Q205. When are function arguments evaluated?

**Answer:** Argument expressions are evaluated before the function body starts. Their resulting objects are then matched to parameters. Side effects in arguments therefore occur even if the function immediately returns.

### Q206. When are default arguments evaluated?

**Answer:** They are evaluated once when the `def` statement executes, usually during module import. They are not recreated for every call. This allows efficient constants but makes mutable defaults risky.

### Q207. Why is a mutable default argument dangerous?

**Answer:** All calls that omit the argument reuse the same mutable object. Data can unexpectedly accumulate across calls. Use `None` or a unique sentinel and create a new object inside the function.

### Q208. Can a mutable default ever be intentional?

**Answer:** Yes, it can deliberately hold a cache or shared state, but that intention should be very clear. A named cache object or caching decorator is usually easier to understand, test, and control.

### Q209. Why might `None` not be a suitable default sentinel?

**Answer:** `None` may itself be a valid argument with a different meaning. A unique object such as `_MISSING = object()` lets the function distinguish “not provided” from “provided as None.”

### Q210. What does `*args` contain?

**Answer:** It is a tuple of additional positional arguments. The tuple is a new local container, but its elements are references to the original argument objects.

### Q211. What does `**kwargs` contain?

**Answer:** It is a dictionary of additional keyword arguments. The dictionary structure is local to the call, but mutable values inside it can still be shared with the caller.

### Q212. What are positional-only parameters?

**Answer:** Parameters before `/` in a signature must be supplied by position. They let library authors change internal parameter names without breaking keyword calls and can avoid name collisions with `**kwargs`.

### Q213. What are keyword-only parameters?

**Answer:** Parameters after `*` must be named by the caller. They make calls clearer, especially for optional settings or multiple booleans, and make some API evolution safer.

### Q214. What happens if argument binding is invalid?

**Answer:** Python raises `TypeError` before entering the function body. Examples include missing required arguments, duplicate values for one parameter, and unexpected keywords.

### Q215. What is a first-class function?

**Answer:** It means functions can be treated like other values. Higher-order functions accept functions or return them, enabling callbacks, decorators, and strategy injection.

### Q216. What is a lambda?

**Answer:** It creates a small anonymous function from one expression. It follows the same argument and closure rules as a normal function. Use `def` when logic, documentation, or debugging would be clearer with a name and statements.

### Q217. What is recursion?

**Answer:** It is a function calling itself directly or indirectly. Each call creates a new frame until a base case stops recursion. Python has a recursion limit and does not optimize tail calls, so iteration is often better for deep inputs.

### Q218. What is a call frame?

**Answer:** A frame represents an active execution context, including instruction position, local bindings, and links needed for tracing and exceptions. Function calls create frames, which is one reason calls have overhead.

### Q219. What are function annotations?

**Answer:** They attach metadata commonly used for type hints. Python generally does not enforce them itself. Type checkers, frameworks, and introspection tools may interpret them.

### Q220. What is a pure function?

**Answer:** A pure function's result depends only on its inputs and it has no observable side effects. Pure functions are easier to test, cache, and reason about, though real applications also need controlled side effects.

### Q221. Why should a function have a clear side-effect contract?

**Answer:** Callers need to know whether it mutates inputs, performs I/O, updates global state, or only computes a value. Hidden side effects create coupling and make tests unreliable.

### Q222. What is `functools.partial`?

**Answer:** It creates a callable with some arguments already bound. Bound mutable objects remain shared, so later mutation can affect future calls. It is useful for adapting interfaces without writing a wrapper.

### Q223. What is function overloading in normal Python?

**Answer:** Defining the same function name twice simply replaces the earlier binding. Type-checking overloads describe multiple signatures, while runtime dispatch needs explicit logic or tools such as `singledispatch`.

### Q224. Why should wrapper functions accept and forward `*args, **kwargs` carefully?

**Answer:** Incorrect forwarding can break positional-only, keyword-only, or optional arguments. Wrappers should preserve the intended call contract and usually retain metadata with `functools.wraps`.

### Q225. What is the best mental model for a function call?

**Answer:** Evaluate argument expressions, create a new call frame, bind parameter names to the resulting objects, execute the body, and return an object or raise an exception. Objects are shared unless code explicitly creates copies.

---

## 12. Scope, Closures, and Decorators (Q226–Q245)

### Visual model: LEGB lookup and closure cells

```text
name lookup
   │
   ├── Local function frame
   ├── Enclosing function closure cells
   ├── Global module namespace
   └── Builtins

outer frame ends
      │
      └── captured cell survives ◄── inner function still refers to it
```

### Code lab: scope, late binding, and decorator stages

```python
callbacks = []
for number in range(3):
    callbacks.append(lambda: number)

print([fn() for fn in callbacks])  # [2, 2, 2]: one late-bound variable

fixed = []
for number in range(3):
    fixed.append(lambda number=number: number)

print([fn() for fn in fixed])      # [0, 1, 2]
```

```python
def make_counter():
    count = 0

    def increment():
        nonlocal count
        count += 1
        return count

    return increment

counter = make_counter()
print(counter(), counter())  # 1 2: closure cell keeps count alive
```

```python
from functools import wraps


def traced(function):
    print("decorating", function.__name__)  # Runs at definition/import time.

    @wraps(function)
    def wrapper(*args, **kwargs):
        print("calling", function.__name__) # Runs at call time.
        return function(*args, **kwargs)

    return wrapper


@traced
def add(a, b):
    return a + b

print(add(2, 3))
```

**Questions demonstrated:** Q226–Q235 cover LEGB, `global`, `nonlocal`, closure cells, late binding, and retention. Q236–Q245 cover decoration stages, metadata, decorator arguments, shadowing, and global lookup.

### Q226. What is LEGB scope lookup?

**Answer:** Python searches Local, Enclosing, Global, and Builtins namespaces in that order for a name. Assignment rules are determined from the function's code, not only from which branch happens to run.

### Q227. Why can a function raise `UnboundLocalError` before an assignment?

**Answer:** If the function assigns to a name anywhere, Python normally treats that name as local throughout the function. Reading it before the local assignment therefore fails, even if a global with the same name exists.

### Q228. What does `global` do?

**Answer:** It tells a function that assignments to a name should target the module's global namespace. Frequent global mutation creates hidden dependencies, so explicit state objects are often better.

### Q229. What does `nonlocal` do?

**Answer:** It lets a nested function rebind a variable from the nearest enclosing function scope. It does not refer to module globals. This supports stateful closures.

### Q230. Does mutating an enclosing list require `nonlocal`?

**Answer:** No, if the nested function only calls methods on the existing list. `nonlocal` is needed to rebind the enclosing name to a different object, not to mutate the object already referenced.

### Q231. What is a closure?

**Answer:** It is a function that retains access to variables from an enclosing function after that outer function has returned. Captured variables are stored in closure cells.

### Q232. Do closures capture a frozen copy of each value?

**Answer:** Usually no. They capture access to variables through cells, so lookup can see a later value. This behavior is called late binding.

### Q233. Why do lambdas created in a loop often use the final loop value?

**Answer:** They close over the same loop variable, and that variable contains its final value when callbacks later run. A factory function or a default parameter can capture each current value separately.

### Q234. How can a closure retain memory?

**Answer:** The closure keeps its captured objects reachable. Capturing one large object can retain its entire reachable graph until the closure is released.

### Q235. When is a class clearer than a closure?

**Answer:** Use a class when state has several operations, needs inspection, inheritance, explicit lifecycle, or complex testing. A closure is good for small private state with one simple callable interface.

### Q236. What is a decorator?

**Answer:** It takes a function or class and returns a replacement or modified object. `@decorator` syntax applies the decorator when the decorated definition executes, usually at import time.

### Q237. When does decorator code run?

**Answer:** The decorator expression and outer decoration logic run when the function is defined. The wrapper's body runs later when the decorated function is called. Confusing these stages causes surprising startup behavior.

### Q238. Why use `functools.wraps`?

**Answer:** It copies important metadata such as name, documentation, and the link to the original function. This helps debugging, documentation, introspection, and frameworks.

### Q239. How can a decorator accept its own arguments?

**Answer:** Use a function that receives decorator settings and returns the actual decorator, which then receives the target and returns a wrapper. This creates three stages: configuration, decoration, and invocation.

### Q240. Why can decorators make debugging difficult?

**Answer:** Several wrappers can hide the original call path, change signatures, catch exceptions, or add side effects. Keep wrappers small, preserve metadata, and avoid silently changing behavior.

### Q241. What is a class decorator?

**Answer:** It receives a class object and returns a class or replacement. It can register classes or add behavior, but metaclasses or explicit composition may be clearer for complex class-creation policies.

### Q242. What is name shadowing?

**Answer:** A closer-scope name hides one with the same spelling in an outer scope. Naming a variable `list` or `str` can hide the built-in and make later calls fail.

### Q243. Does a function remember the value of a global from definition time?

**Answer:** Normal global lookup happens when the function runs. If the module global is rebound after definition, the function usually sees the newer object.

### Q244. Why are module globals risky in servers and tests?

**Answer:** They can be shared across requests and tests, causing order dependence, races, and stale state. Explicit dependencies and scoped state are easier to isolate.

### Q245. What should a strong closure explanation include?

**Answer:** Mention nested functions, enclosing variables, closure cells, object lifetime, late binding, and the difference between mutating an object and rebinding the captured name.

---

## 13. Iterables, Iterators, Generators, and Comprehensions (Q246–Q270)

### Visual model: source, cursor, and lazy execution

```text
Iterable (list) ── iter() ──► Iterator (cursor/state)
                                  │ next()
                                  ├──► value
                                  ├──► value
                                  └──► StopIteration

Generator function ── call ──► Generator object
                                body has NOT run yet
                                     │ next()
                                     ▼
                                run until yield, suspend frame
```

### Code lab: single-use iterators and deferred work

```python
def squares(limit):
    print("generator started")
    for number in range(limit):
        print("producing", number)
        yield number * number

stream = squares(3)
print("created")         # Generator body has not run.
print(next(stream))      # Starts body; produces 0.
print(list(stream))      # Produces remaining values [1, 4].
print(list(stream))      # []: generator is exhausted.
```

```python
numbers = [1, 2, 3, 4]
eager = [n * n for n in numbers]
lazy = (n * n for n in numbers)

print(eager)       # [1, 4, 9, 16]
print(next(lazy))  # 1
print(list(lazy))  # [4, 9, 16]

print(any(n > 2 for n in numbers))  # Stops as soon as 3 succeeds.
```

```python
names = ["Ada", "Lin"]
scores = [90]
print(list(zip(names, scores)))  # [('Ada', 90)] -- shortest input wins

try:
    list(zip(names, scores, strict=True))
except ValueError as error:
    print(type(error).__name__)  # Detects mismatched lengths.
```

**Questions demonstrated:** Q246–Q254 cover iterable/iterator/generator state and lazy errors. Q255–Q270 cover expressions, consumers, `zip`, custom protocols, delegation, comprehensions, slicing, buffering, and infinite streams.

### Q246. What is an iterable?

**Answer:** It is an object that can provide an iterator, usually through `__iter__`. Lists, tuples, strings, dictionaries, and many custom containers are iterable.

### Q247. What is an iterator?

**Answer:** It tracks traversal state and provides values through `__next__`. It returns itself from `__iter__`. When exhausted, it raises `StopIteration`.

### Q248. What is the difference between an iterable and an iterator?

**Answer:** An iterable can often create a fresh iterator for each traversal. An iterator is the stateful traversal itself and is normally single-use. `iter(obj)` asks for an iterator.

### Q249. Why can a list be looped over more than once?

**Answer:** Each loop asks the list for a new iterator starting at the beginning. The list itself is not the one-use traversal object.

### Q250. Why is a generator normally consumed only once?

**Answer:** A generator object is an iterator with one suspended execution state. After it reaches the end, it remains exhausted. Call the generator function again to create a new generator.

### Q251. What is a generator function?

**Answer:** It is a function containing `yield`. Calling it creates a generator without executing the body immediately. Execution starts when a consumer requests the next value.

### Q252. What does `yield` do?

**Answer:** It produces a value and suspends the function while preserving local variables and its instruction position. The next request resumes after that `yield`.

### Q253. Why are generators memory-efficient?

**Answer:** They can produce one value at a time instead of storing the entire result collection. They still keep their execution frame and any referenced state, so they are not memory-free.

### Q254. When are generator errors raised?

**Answer:** Work is lazy, so many errors happen during iteration rather than when the generator is created. This timing difference matters for exception handling and tests.

### Q255. What is a generator expression?

**Answer:** It is a lazy expression such as `(x * x for x in data)`. It creates a generator-like iterator. A list comprehension uses brackets and eagerly creates a list.

### Q256. When is a list comprehension better than a generator expression?

**Answer:** Use it when all results are needed, repeated traversal is required, or the collection is small and random access matters. It also executes errors immediately during construction.

### Q257. When is a generator expression better?

**Answer:** Use it for large or streaming inputs, one-pass consumption, and short-circuit functions such as `any()` or `next()`. It avoids creating a full result list.

### Q258. Why can membership testing consume an iterator?

**Answer:** Python requests values until it finds a match or reaches exhaustion. Values passed during the search are gone from that iterator. Do not treat an iterator like a reusable container.

### Q259. What does `enumerate()` provide?

**Answer:** It lazily yields pairs of an index and an item. It is clearer and less error-prone than manually incrementing a counter.

### Q260. What does `zip()` do?

**Answer:** It lazily combines corresponding elements from input iterables and normally stops at the shortest. Use strict mode when differing lengths indicate a bug.

### Q261. Why can `zip()` hide missing data?

**Answer:** Its normal shortest-input behavior silently ignores extra elements in longer inputs. `zip(..., strict=True)` raises an error when lengths differ.

### Q262. What is iterator exhaustion?

**Answer:** It means there are no more values. `next(iterator)` raises `StopIteration`. A `for` loop catches that signal internally and ends normally.

### Q263. How should a custom iterator implement the protocol?

**Answer:** `__iter__` should return the iterator itself, and `__next__` should return one item or raise `StopIteration`. A separate container can implement `__iter__` by returning a new iterator.

### Q264. What does `yield from` do?

**Answer:** It delegates iteration to another iterable or generator and also supports advanced generator communication. For ordinary use, it is a concise way to yield every value from a child source.

### Q265. Why can `list(infinite_iterator)` crash a program?

**Answer:** It tries to consume and store values until the iterator ends, but an infinite iterator never ends. Memory keeps growing. Use bounded tools such as `itertools.islice`.

### Q266. Why can `itertools.tee()` use unexpected memory?

**Answer:** It creates logical iterator copies by buffering values that one consumer has passed but another has not. If consumers move at very different speeds, the buffer can grow large.

### Q267. Do comprehensions have their own scope?

**Answer:** In modern Python, the comprehension's loop variable does not normally leak into the surrounding scope. Closures created inside the comprehension can still have late-binding behavior.

### Q268. Why are side effects inside comprehensions discouraged?

**Answer:** Comprehensions are meant to describe constructed values. Hidden mutation or I/O makes order and intent harder to read. Use an explicit loop when the primary purpose is side effects.

### Q269. Why is repeated slicing in recursion expensive?

**Answer:** Built-in sequence slices usually allocate new containers and copy references or content. Repeated slicing can add substantial time and memory. Passing index boundaries may be better.

### Q270. What is the best iterator mental model?

**Answer:** An iterable is a source that can provide a cursor; an iterator is the cursor; a generator is a convenient suspended function implementing that cursor. Laziness changes when work, errors, and memory use occur.

---

## 14. Modules, Exceptions, Context Managers, Testing, and Measurement (Q271–Q300)

### Visual model: imports, exception flow, and cleanup

```text
import package.module
        │
        ├── already in sys.modules? ── yes ──► reuse module object
        │
        └── no ──► create module ──► execute top-level code ──► cache it

try block ── failure ──► matching except ──► finally ──► continue/raise
    │
    └── success ───────────────────────────► finally ──► continue

with resource:
__enter__ ──► body ──► __exit__ (success or exception)
```

### Code lab: import state, exception causes, and context cleanup

```python
class DataError(Exception):
    pass


def parse_count(raw):
    try:
        return int(raw)
    except ValueError as error:
        raise DataError(f"Invalid count: {raw!r}") from error


try:
    parse_count("many")
except DataError as error:
    print(error)                    # Domain-level message
    print(type(error.__cause__))    # <class 'ValueError'>
```

```python
class ManagedResource:
    def __enter__(self):
        print("open")
        return self

    def __exit__(self, exc_type, exc, traceback):
        print("close")
        return False  # Do not suppress an exception.


try:
    with ManagedResource():
        print("work")
        raise RuntimeError("failure")
except RuntimeError:
    print("exception preserved")
```

### Code lab: test behavior and measure instead of guessing

```python
# pytest-style test
from unittest.mock import Mock


def load_name(repository, user_id):
    return repository.get_user(user_id)["name"]


def test_load_name_uses_repository():
    repository = Mock()
    repository.get_user.return_value = {"name": "Ada"}

    assert load_name(repository, 7) == "Ada"
    repository.get_user.assert_called_once_with(7)
```

```python
import timeit
import tracemalloc

print(timeit.timeit("sum(range(100))", number=10_000))

tracemalloc.start()
values = [str(n) for n in range(10_000)]
current, peak = tracemalloc.get_traced_memory()
print(f"current={current:,} bytes, peak={peak:,} bytes")
tracemalloc.stop()
```

**Questions demonstrated:** Q271–Q275 cover imports and module initialization. Q276–Q286 cover exception flow and deterministic cleanup. Q287–Q300 cover testing, dependency injection, complexity, profiling, memory investigation, and portable reasoning.

### Q271. What happens when a module is imported?

**Answer:** Python finds the module, creates a module object, and executes its top-level code to build its namespace. It then normally caches the module in `sys.modules` so later imports reuse it.

### Q272. Why should module top-level code be limited?

**Answer:** It runs during import and can slow startup, perform unwanted I/O, or make tests hard to isolate. Definitions and lightweight configuration are usually safer than connecting to services at import time.

### Q273. What is `sys.modules`?

**Answer:** It is a mapping of loaded module names to module objects. Import checks this cache before loading again. Removing or manipulating entries can create confusing identity and state behavior.

### Q274. What is the purpose of `if __name__ == "__main__"`?

**Answer:** Code inside it runs when the file is executed as a program, not when imported normally as a module. This keeps reusable definitions separate from command-line startup behavior.

### Q275. What is a circular import?

**Answer:** Module A imports B while B also imports A before initialization is complete. One module may observe the other only partly initialized. Better module boundaries or dependency inversion usually fix the design.

### Q276. What is an exception?

**Answer:** It is an object representing an abnormal condition. Raising it stops normal flow and unwinds call frames until a matching handler is found or the program-level boundary is reached.

### Q277. Why should exception handlers be narrow?

**Answer:** Catching too broad a region can misclassify bugs from unrelated lines. Wrap only the operation expected to fail and catch the most specific meaningful exception.

### Q278. What is the problem with bare `except:`?

**Answer:** It catches almost everything, including system-exit and keyboard-interrupt signals. This can prevent a process from stopping correctly. Catch specific exceptions unless a true top-level safety boundary must record and re-raise.

### Q279. What is exception chaining?

**Answer:** `raise DomainError(...) from exc` creates a new meaningful exception while preserving the original cause. This gives callers a domain-level contract and gives debugging tools the low-level reason.

### Q280. What is the difference between `raise` and `raise exc` inside a handler?

**Answer:** Bare `raise` re-raises the active exception while preserving its traceback naturally. `raise exc` can make the current re-raise line appear as an additional traceback point. Bare `raise` is normally preferred.

### Q281. What does `finally` guarantee?

**Answer:** Its block runs when leaving the associated `try` in normal flow, through most returns, or through exceptions. It is intended for cleanup. Returning from `finally` is dangerous because it can hide an active exception.

### Q282. What is a context manager?

**Answer:** It defines setup and cleanup around a `with` block through `__enter__` and `__exit__`, or through a helper generator. Files, locks, transactions, and temporary state commonly use this pattern.

### Q283. Can a context manager suppress an exception?

**Answer:** Yes. If `__exit__` returns a truthy value, the exception is considered handled. Suppression should be deliberate and limited to exceptions the context manager truly understands.

### Q284. Why is a context manager better than manual cleanup?

**Answer:** It centralizes lifecycle logic and runs cleanup across normal returns and exceptions. Manual open/close patterns are easy to break with an early return or newly added failure path.

### Q285. What is `contextlib.ExitStack`?

**Answer:** It manages a dynamic number of context managers and cleanup callbacks. Resources are released in reverse order, even when acquisition fails partway through.

### Q286. Why should assertions not validate user input?

**Answer:** Assertions describe internal programmer assumptions and may be disabled with optimization settings. Invalid external input needs normal validation and explicit exceptions.

### Q287. What does a unit test check?

**Answer:** It verifies a small behavior in isolation with controlled inputs and dependencies. Good unit tests focus on observable contracts rather than private implementation details.

### Q288. Why can over-mocking make tests weak?

**Answer:** A test can end up proving that mocks return configured values rather than proving real components work together. Mock true external boundaries and use integration tests for important collaborations.

### Q289. Where should a dependency be patched?

**Answer:** Patch the name where the code under test looks it up, not necessarily where the object was originally defined. Imports bind names into the consuming module's namespace.

### Q290. What is dependency injection?

**Answer:** A component receives dependencies such as a repository, clock, or HTTP client instead of constructing hidden globals. This makes ownership explicit and allows tests to provide controlled substitutes.

### Q291. What is the difference between a mock, stub, and fake?

**Answer:** A stub returns planned responses, a mock also records or verifies interactions, and a fake provides a simplified working implementation such as an in-memory repository. Terminology varies, but the testing purpose should be clear.

### Q292. Why should tests include failure paths?

**Answer:** Real systems fail through timeouts, malformed input, missing data, and unavailable dependencies. Success-only tests leave exception mapping, cleanup, retries, and state consistency unverified.

### Q293. What is Big-O notation?

**Answer:** It describes how resource use grows as input size grows. It ignores many constants but helps identify scaling problems, such as repeated list scans creating quadratic behavior.

### Q294. Why can O(n) beat O(1) for small input?

**Answer:** Big-O describes growth, not fixed costs. Building a hash table has allocation and hashing overhead, while scanning five nearby elements may be cheaper. Measure realistic workloads.

### Q295. What is `timeit` for?

**Answer:** It runs small pieces of code repeatedly to reduce timing noise. It is useful for microbenchmarks, but results can mislead if inputs, outputs, setup, or production conditions differ.

### Q296. What is `cProfile` for?

**Answer:** It records function-call timing and counts to show where CPU time is spent. It adds overhead and gives call-level rather than every low-level detail, but it is a good first profiler.

### Q297. What is `dis` for?

**Answer:** It displays CPython bytecode, helping explain how a function is executed. Bytecode is implementation- and version-specific, so application correctness should not depend on a particular instruction sequence.

### Q298. How should a memory problem be investigated?

**Answer:** Reproduce it, graph memory over time, compare `tracemalloc` snapshots, inspect caches and queues, and distinguish Python allocations from native memory. Confirm which references retain objects before adding forced garbage collection.

### Q299. Why should language guarantees and CPython details be separated?

**Answer:** Code based on guarantees is more portable and stable. CPython details are useful for performance and debugging, but may change by version or differ in PyPy and other implementations.

### Q300. What does deep Python knowledge look like?

**Answer:** It means you can explain behavior through names, objects, references, data-structure design, protocols, and lifecycle—not only memorize syntax. You can predict trade-offs, test uncertain claims, and choose simple designs that remain correct under mutation, errors, and scale.

---

# Final Revision Checklist

You are ready to move on when you can explain, without memorized wording:

- Why assignment usually shares an object instead of copying it.
- How reference counting and cyclic garbage collection differ.
- Why list append is amortized O(1) and front insertion is O(n).
- How dictionary and set hashing, collisions, equality, and resizing work.
- Why tuple immutability can still contain mutable state.
- How Unicode text differs from encoded bytes.
- Why shallow and deep copies produce different object graphs.
- Why mutable default arguments retain state.
- How scope, closures, iterators, generators, and decorators retain state.
- Why context managers provide deterministic cleanup.
- How to measure CPU and memory behavior instead of guessing.

## Recommended Practice

For each group of 10 questions:

1. Write one small code experiment.
2. Draw one object/reference diagram.
3. Explain one performance trade-off aloud.
4. Describe one real backend bug the concept could cause.
5. Revisit incorrect answers after two days and again after one week.

