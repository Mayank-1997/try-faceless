# Assessment Prep: Python + Docker + Pytest + FastAPI

400 beginner-level questions with answers to prepare for the assessment test.

---

## Python (100 Questions)

### Q1: What is Python?
Python is a high-level, interpreted, general-purpose programming language. It emphasizes code readability and supports multiple programming paradigms (procedural, object-oriented, functional).

### Q2: What is the difference between interpreted and compiled languages?
- **Compiled** (e.g., C++): Source code is converted to machine code before execution. Faster at runtime.
- **Interpreted** (e.g., Python): Source code is executed line by line at runtime by an interpreter. Slower but more flexible and portable.

### Q3: What are Python's key features?
- Dynamically typed (no need to declare variable types)
- Interpreted (no compilation step)
- Object-oriented (everything is an object)
- Cross-platform (runs on Windows, Linux, macOS)
- Large standard library
- Supports multiple paradigms

### Q4: What is a variable in Python?
A variable is a name that refers to a value stored in memory. In Python, you don't declare types — the interpreter infers them.

```python
name = "Alice"    # str
age = 30          # int
height = 5.6      # float
```

### Q5: What are the built-in data types in Python?
- **Numeric**: `int`, `float`, `complex`
- **Sequence**: `str`, `list`, `tuple`, `range`
- **Mapping**: `dict`
- **Set**: `set`, `frozenset`
- **Boolean**: `bool`
- **None**: `NoneType`

### Q6: What is the difference between a list and a tuple?
- **List**: Mutable (can be changed), uses `[]`, e.g., `[1, 2, 3]`
- **Tuple**: Immutable (cannot be changed), uses `()`, e.g., `(1, 2, 3)`

### Q7: What is a dictionary in Python?
A dictionary is an unordered collection of key-value pairs. Keys must be unique and immutable (e.g., strings, numbers, tuples).

```python
person = {"name": "Alice", "age": 30}
print(person["name"])  # Alice
```

### Q8: What is a set in Python?
A set is an unordered collection of unique elements. Useful for removing duplicates and performing set operations (union, intersection).

```python
nums = {1, 2, 3, 3}  # {1, 2, 3}
```

### Q9: What is the difference between `==` and `is`?
- `==` checks **value equality** (do the objects have the same content?)
- `is` checks **identity** (are they the same object in memory?)

```python
a = [1, 2]
b = [1, 2]
a == b  # True (same values)
a is b  # False (different objects)
```

### Q10: What is a function in Python?
A function is a reusable block of code that performs a specific task. Defined using `def`.

```python
def greet(name):
    return f"Hello, {name}!"
```

### Q11: What are default arguments in functions?
Default arguments allow you to specify a default value that is used if the caller doesn't provide one.

```python
def greet(name="World"):
    return f"Hello, {name}!"

greet()        # Hello, World!
greet("Bob")   # Hello, Bob!
```

### Q12: What are `*args` and `**kwargs`?
- `*args`: Collects extra positional arguments as a tuple
- `**kwargs`: Collects extra keyword arguments as a dict

```python
def func(*args, **kwargs):
    print(args)    # (1, 2, 3)
    print(kwargs)  # {'name': 'Alice'}

func(1, 2, 3, name="Alice")
```

### Q13: What is a lambda function?
A lambda is a small anonymous function defined with the `lambda` keyword. It can have any number of arguments but only one expression.

```python
square = lambda x: x ** 2
print(square(5))  # 25
```

### Q14: What is list comprehension?
A concise way to create lists using a single line.

```python
# Traditional
squares = []
for x in range(10):
    squares.append(x ** 2)

# List comprehension
squares = [x ** 2 for x in range(10)]
```

### Q15: What is dictionary comprehension?
Similar to list comprehension but creates dictionaries.

```python
squares = {x: x ** 2 for x in range(5)}
# {0: 0, 1: 1, 2: 4, 3: 9, 4: 16}
```

### Q16: What is the difference between `append()` and `extend()` on a list?
- `append()`: Adds a single element to the end
- `extend()`: Adds all elements from an iterable to the end

```python
a = [1, 2]
a.append([3, 4])  # [1, 2, [3, 4]]
b = [1, 2]
b.extend([3, 4])  # [1, 2, 3, 4]
```

### Q17: What is string slicing?
Extracting a portion of a string using `[start:stop:step]`.

```python
s = "Hello World"
s[0:5]   # "Hello"
s[-5:]   # "World"
s[::-1]  # "dlroW olleH" (reversed)
```

### Q18: What is the difference between `deepcopy` and `shallow copy`?
- **Shallow copy** (`copy.copy()`): Creates a new object but references the same nested objects
- **Deep copy** (`copy.deepcopy()`): Creates a new object and recursively copies all nested objects

```python
import copy
a = [[1, 2], [3, 4]]
b = copy.copy(a)       # Shallow: b[0] is a[0]
c = copy.deepcopy(a)   # Deep: c[0] is a new list
```

### Q19: What is a class in Python?
A class is a blueprint for creating objects. It defines attributes (data) and methods (functions).

```python
class Dog:
    def __init__(self, name):
        self.name = name

    def bark(self):
        return f"{self.name} says Woof!"
```

### Q20: What is `__init__`?
`__init__` is the constructor method. It is automatically called when an object is created. It initializes the object's attributes.

### Q21: What is `self` in Python?
`self` refers to the current instance of the class. It is the first parameter of instance methods and allows access to instance attributes and other methods.

### Q22: What is inheritance in Python?
Inheritance allows a class (child) to inherit attributes and methods from another class (parent).

```python
class Animal:
    def eat(self):
        return "Eating"

class Dog(Animal):
    def bark(self):
        return "Woof!"

d = Dog()
d.eat()   # "Eating" (inherited)
d.bark()  # "Woof!"
```

### Q23: What is method overriding?
A child class redefines a method that exists in the parent class to provide its own implementation.

```python
class Animal:
    def sound(self):
        return "Some sound"

class Cat(Animal):
    def sound(self):
        return "Meow"
```

### Q24: What is polymorphism?
Polymorphism means "many forms." In Python, different classes can have methods with the same name, and you can call them interchangeably.

```python
class Dog:
    def speak(self): return "Woof"

class Cat:
    def speak(self): return "Meow"

for animal in [Dog(), Cat()]:
    print(animal.speak())
```

### Q25: What is encapsulation?
Encapsulation is the practice of bundling data and methods together and restricting direct access to internal state. In Python, this is done with conventions:
- `name` — public
- `_name` — protected (convention, not enforced)
- `__name` — private (name-mangled)

### Q26: What is the difference between a class variable and an instance variable?
- **Class variable**: Shared across all instances. Defined inside the class but outside `__init__`.
- **Instance variable**: Unique to each instance. Defined inside `__init__` using `self`.

```python
class Dog:
    species = "Canis lupus"  # Class variable

    def __init__(self, name):
        self.name = name      # Instance variable
```

### Q27: What are decorators in Python?
Decorators are functions that modify the behavior of other functions without changing their code. They use the `@` syntax.

```python
def uppercase(func):
    def wrapper():
        result = func()
        return result.upper()
    return wrapper

@uppercase
def greet():
    return "hello"

greet()  # "HELLO"
```

### Q28: What is a generator in Python?
A generator is a function that yields values one at a time using the `yield` keyword, instead of returning all at once. This is memory-efficient for large sequences.

```python
def count_up_to(n):
    i = 0
    while i < n:
        yield i
        i += 1

for num in count_up_to(5):
    print(num)  # 0, 1, 2, 3, 4
```

### Q29: What is the difference between `return` and `yield`?
- `return`: Returns a value and ends the function
- `yield`: Returns a value but pauses the function, allowing it to resume later

### Q30: What is exception handling in Python?
Exception handling uses `try`, `except`, `finally` to gracefully handle errors.

```python
try:
    result = 10 / 0
except ZeroDivisionError as e:
    print(f"Error: {e}")
finally:
    print("This always runs")
```

### Q31: What is the difference between `except Exception` and `except SpecificError`?
- `except Exception`: Catches all exceptions (broad, can hide bugs)
- `except SpecificError`: Catches only the specified exception type (recommended)

### Q32: What is `finally` block used for?
`finally` always executes regardless of whether an exception occurred. It's used for cleanup operations like closing files or connections.

### Q33: How do you open and read a file in Python?
```python
# Using context manager (recommended)
with open("file.txt", "r") as f:
    content = f.read()

# Line by line
with open("file.txt", "r") as f:
    for line in f:
        print(line.strip())
```

### Q34: What are file modes in Python?
- `"r"` — Read (default)
- `"w"` — Write (overwrites)
- `"a"` — Append
- `"r+"` — Read and write
- `"b"` — Binary mode (e.g., `"rb"`, `"wb"`)

### Q35: What is a virtual environment in Python?
A virtual environment is an isolated Python environment that has its own package directory, separate from the system-wide packages. It prevents dependency conflicts between projects.

```bash
python -m venv myenv
myenv\Scripts\activate        # Windows
source myenv/bin/activate     # Linux/Mac
```

### Q36: What is `pip`?
`pip` is the Python package installer. It installs packages from the Python Package Index (PyPI).

```bash
pip install requests           # Install a package
pip install -r requirements.txt  # Install from requirements file
pip freeze > requirements.txt    # Save current packages
```

### Q37: What is the difference between `import module` and `from module import function`?
- `import module`: Imports the entire module. Access functions with `module.function()`.
- `from module import function`: Imports specific items. Access directly with `function()`.

### Q38: What is `if __name__ == "__main__"`?
It checks whether the script is being run directly or imported as a module. If run directly, `__name__` is `"__main__"` and the block executes. If imported, it doesn't.

```python
def main():
    print("Running")

if __name__ == "__main__":
    main()
```

### Q39: What are f-strings in Python?
F-strings (formatted string literals) provide a concise way to embed expressions inside string literals.

```python
name = "Alice"
age = 30
print(f"My name is {name} and I am {age} years old.")
```

### Q40: What is the difference between `sort()` and `sorted()`?
- `sort()`: Sorts the list in place (modifies original), returns `None`
- `sorted()`: Returns a new sorted list, original is unchanged

```python
a = [3, 1, 2]
a.sort()          # a is now [1, 2, 3]
b = sorted([3, 1, 2])  # b is [1, 2, 3], original unchanged
```

### Q41: What is the difference between `map()`, `filter()`, and `reduce()`?
- `map(func, iterable)`: Applies func to each element, returns new iterable
- `filter(func, iterable)`: Keeps only elements where func returns True
- `reduce(func, iterable)`: Reduces iterable to a single value by applying func cumulatively

```python
from functools import reduce
nums = [1, 2, 3, 4, 5]
list(map(lambda x: x**2, nums))       # [1, 4, 9, 16, 25]
list(filter(lambda x: x % 2 == 0, nums))  # [2, 4]
reduce(lambda a, b: a + b, nums)      # 15
```

### Q42: What is the difference between `str` and `repr`?
- `str()`: Human-readable string representation (for end users)
- `repr()`: Developer-readable representation (for debugging), should be unambiguous

```python
import datetime
d = datetime.datetime(2024, 1, 15)
str(d)   # '2024-01-15 00:00:00'
repr(d)  # 'datetime.datetime(2024, 1, 15, 0, 0)'
```

### Q43: What is the `with` statement?
The `with` statement is a context manager that ensures resources are properly cleaned up, even if an exception occurs.

```python
with open("file.txt") as f:
    content = f.read()
# File is automatically closed, even if an exception occurred
```

### Q44: What are magic methods (dunder methods)?
Magic methods are special methods with double underscores. They define how objects behave with built-in operations.

```python
class Vector:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Vector(self.x + other.x, self.y + other.y)

    def __str__(self):
        return f"Vector({self.x}, {self.y})"

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y
```

### Q45: What is the difference between `@staticmethod` and `@classmethod`?
- `@staticmethod`: No access to class or instance. Behaves like a regular function placed inside a class.
- `@classmethod`: Receives the class as first argument (`cls`). Can access/modify class state.

```python
class MyClass:
    count = 0

    @staticmethod
    def greet():
        return "Hello!"

    @classmethod
    def get_count(cls):
        return cls.count
```

### Q46: What is `__new__` vs `__init__`?
- `__new__`: Creates the object (allocates memory). Called first. Must return an instance.
- `__init__`: Initializes the object. Called after `__new__`. Does not return anything.

### Q47: What is the difference between shallow and deep equality?
- Shallow: `==` compares values (calls `__eq__`)
- Deep: `is` compares identity (same object in memory)

### Q48: What is a context manager?
A context manager defines setup and teardown behavior using `__enter__` and `__exit__` methods. Used with the `with` statement.

```python
class MyContext:
    def __enter__(self):
        print("Setup")
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        print("Teardown")
        return False

with MyContext():
    print("Inside")
# Output: Setup, Inside, Teardown
```

### Q49: What is the `collections` module?
The `collections` module provides specialized container datatypes:
- `Counter`: Counts occurrences of elements
- `defaultdict`: Dictionary with default values
- `OrderedDict`: Dictionary that maintains insertion order
- `namedtuple`: Tuple with named fields
- `deque`: Double-ended queue

```python
from collections import Counter, defaultdict, namedtuple

Counter("hello")  # {'l': 2, 'h': 1, 'e': 1, 'o': 1}
d = defaultdict(list)
d["a"].append(1)  # No KeyError
Point = namedtuple("Point", "x y")
p = Point(1, 2)   # p.x = 1, p.y = 2
```

### Q50: What is the `itertools` module?
`itertools` provides memory-efficient tools for working with iterables:

```python
import itertools

list(itertools.chain([1, 2], [3, 4]))    # [1, 2, 3, 4]
list(itertools.combinations([1, 2, 3], 2))  # [(1,2), (1,3), (2,3)]
list(itertools.permutations([1, 2], 2))  # [(1,2), (2,1)]
list(itertools.product([1, 2], [3, 4]))  # [(1,3), (1,4), (2,3), (2,4)]
```

### Q51: What is the `enum` module?
`enum` creates enumerated constants — a set of named values.

```python
from enum import Enum

class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3

Color.RED  # <Color.RED: 1>
Color.RED.value  # 1
```

### Q52: What is type hinting in Python?
Type hints specify expected types for variables, function parameters, and return values. They are not enforced at runtime but help with IDE support and static analysis.

```python
def greet(name: str) -> str:
    return f"Hello, {name}"

def add(a: int, b: int) -> int:
    return a + b

from typing import List, Dict, Optional
def process(items: List[int]) -> Optional[Dict[str, int]]:
    pass
```

### Q53: What is the `typing` module?
The `typing` module provides type hints for complex types:
- `List[int]`, `Dict[str, int]`, `Tuple[int, str]`
- `Optional[str]` = `str | None`
- `Union[int, str]` = `int | str`
- `Any` = any type
- `Callable[[int], str]` = function taking int, returning str

### Q54: What is `dataclass` in Python?
`@dataclass` automatically generates `__init__`, `__repr__`, and `__eq__` for classes that primarily store data.

```python
from dataclasses import dataclass

@dataclass
class Person:
    name: str
    age: int
    email: str = ""

p = Person("Alice", 30)
print(p)  # Person(name='Alice', age=30, email='')
```

### Q55: What is the difference between `isinstance()` and `type()`?
- `isinstance(obj, cls)`: Returns True if obj is an instance of cls or any subclass (recommended)
- `type(obj) == cls`: Returns True only if the exact type matches (does not check subclasses)

```python
class Animal: pass
class Dog(Animal): pass

d = Dog()
isinstance(d, Animal)  # True
type(d) == Animal      # False
```

### Q56: What is the `glob` module?
`glob` finds files matching a pattern:

```python
import glob
glob.glob("*.py")        # All .py files in current dir
glob.glob("**/*.py", recursive=True)  # All .py files recursively
```

### Q57: What is the `os` module used for?
`os` provides functions for interacting with the operating system:

```python
import os
os.getcwd()           # Current working directory
os.listdir(".")       # List files in directory
os.environ["HOME"]    # Environment variables
os.path.join("a", "b")  # "a/b" (platform-independent)
os.path.exists("file.txt")  # True/False
```

### Q58: What is the `sys` module used for?
`sys` provides system-specific parameters and functions:

```python
import sys
sys.argv       # Command-line arguments
sys.path       # Python module search paths
sys.platform   # 'win32', 'linux', 'darwin'
sys.exit(0)    # Exit with status code
```

### Q59: What is the `json` module used for?
`json` serializes/deserializes JSON data:

```python
import json

data = {"name": "Alice", "age": 30}
json_str = json.dumps(data)     # '{"name": "Alice", "age": 30}'
parsed = json.loads(json_str)   # {"name": "Alice", "age": 30}

with open("data.json") as f:
    data = json.load(f)         # Load from file
```

### Q60: What is the `datetime` module used for?
`datetime` handles dates and times:

```python
from datetime import datetime, timedelta

now = datetime.now()
future = now + timedelta(days=7)
formatted = now.strftime("%Y-%m-%d %H:%M:%S")
parsed = datetime.strptime("2024-01-15", "%Y-%m-%d")
```

### Q61: What is the `re` module used for?
`re` provides regular expression operations:

```python
import re

re.findall(r"\d+", "abc123def456")  # ['123', '456']
re.sub(r"\s+", "_", "hello world")  # 'hello_world'
re.match(r"^(\w+)@(\w+)", "user@domain.com")  # Match object
```

### Q62: What is the difference between ` threading` and `multiprocessing`?
- `threading`: Multiple threads in the same process. Share memory. Limited by GIL (only one thread runs Python at a time). Good for I/O-bound tasks.
- `multiprocessing`: Multiple processes with separate memory. True parallelism. Good for CPU-bound tasks.

### Q63: What is the GIL (Global Interpreter Lock)?
The GIL is a mutex in CPython that ensures only one thread executes Python bytecode at a time. This means threading doesn't provide true parallelism for CPU-bound tasks in Python. Use `multiprocessing` for CPU-bound parallelism.

### Q64: What is `asyncio`?
`asyncio` is Python's library for writing concurrent code using async/await. It uses a single-threaded event loop to handle many I/O-bound tasks concurrently without threads.

```python
import asyncio

async def fetch_data():
    await asyncio.sleep(1)
    return "data"

async def main():
    result = await fetch_data()
    print(result)

asyncio.run(main())
```

### Q65: What is the difference between `asyncio.gather()` and `asyncio.wait()`?
- `asyncio.gather(*tasks)`: Runs coroutines concurrently, returns results in order
- `asyncio.wait(tasks)`: Returns two sets: done and pending tasks

```python
results = await asyncio.gather(task1(), task2(), task3())
done, pending = await asyncio.wait({task1(), task2()})
```

### Q66: What is a decorator with arguments?
A decorator that accepts arguments requires an extra wrapper layer:

```python
def repeat(n):
    def decorator(func):
        def wrapper(*args, **kwargs):
            for _ in range(n):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def greet():
    print("Hello")
```

### Q67: What is `functools.wraps` and why is it used?
`functools.wraps` preserves the original function's metadata (name, docstring) when creating decorators. Without it, the wrapper function's metadata overwrites the original's.

```python
from functools import wraps

def my_decorator(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper
```

### Q68: What is the difference between `pickle` and `json`?
- `pickle`: Python-specific binary serialization. Can serialize any Python object. Not secure (can execute arbitrary code).
- `json`: Text-based, language-independent. Only serializes basic types (str, int, float, list, dict, bool, None). Safe.

### Q69: What is the `pathlib` module?
`pathlib` provides an object-oriented way to work with file paths:

```python
from pathlib import Path

p = Path("/home/user/file.txt")
p.name      # "file.txt"
p.stem      # "file"
p.suffix    # ".txt"
p.parent    # Path("/home/user")
p.exists()  # True/False
```

### Q70: What is the difference between `__str__` and `__repr__`?
- `__str__`: Called by `str()` and `print()`. Human-readable.
- `__repr__`: Called by `repr()` and in the REPL. Should be unambiguous, ideally valid Python code to recreate the object.

### Q71: What is the `property` decorator?
`@property` turns a method into a read-only attribute. You can also define setters and deleters.

```python
class Circle:
    def __init__(self, radius):
        self._radius = radius

    @property
    def radius(self):
        return self._radius

    @radius.setter
    def radius(self, value):
        if value < 0:
            raise ValueError("Radius must be positive")
        self._radius = value

    @property
    def area(self):
        import math
        return math.pi * self._radius ** 2
```

### Q72: What is the difference between `@property` and a regular attribute?
A regular attribute can be freely set to any value. A `@property` allows validation, computation, or side effects when getting/setting.

### Q73: What is an abstract class in Python?
An abstract class cannot be instantiated and may contain abstract methods that subclasses must implement. Uses the `abc` module.

```python
from abc import ABC, abstractmethod

class Animal(ABC):
    @abstractmethod
    def sound(self):
        pass

class Dog(Animal):
    def sound(self):
        return "Woof"

# Animal()  # TypeError: Can't instantiate abstract class
Dog()  # Works
```

### Q74: What is the difference between an interface and an abstract class?
Python doesn't have a formal "interface" keyword. Convention:
- **Abstract class**: Can have both abstract methods and concrete implementations
- **Interface** (convention): An abstract class with only abstract methods (no implementation)

### Q75: What is multiple inheritance?
Python allows a class to inherit from multiple parent classes. Method resolution order (MRO) determines which parent's method is called.

```python
class Flyer:
    def fly(self): return "Flying"

class Swimmer:
    def swim(self): return "Swimming"

class Duck(Flyer, Swimmer):
    pass

d = Duck()
d.fly()  # "Flying"
d.swim()  # "Swimming"
```

### Q76: What is MRO (Method Resolution Order)?
MRO is the order in which Python searches for methods in a multiple inheritance hierarchy. Uses the C3 linearization algorithm.

```python
print(Duck.__mro__)
# (<class 'Duck'>, <class 'Flyer'>, <class 'Swimmer'>, <class 'object'>)
```

### Q77: What is the `super()` function?
`super()` returns a proxy object that delegates method calls to the parent class. Used to call parent methods without explicitly naming the parent.

```python
class Child(Parent):
    def __init__(self, name, age):
        super().__init__(name)  # Calls Parent.__init__
        self.age = age
```

### Q78: What is a metaclass in Python?
A metaclass is a class whose instances are classes. It defines how a class behaves. `type` is the default metaclass.

```python
class MyMeta(type):
    def __new__(cls, name, bases, attrs):
        attrs["custom"] = True
        return super().__new__(cls, name, bases, attrs)

class MyClass(metaclass=MyMeta):
    pass

MyClass.custom  # True
```

### Q79: What is the difference between `__init__.py` and a regular Python file?
`__init__.py` marks a directory as a Python package. It can be empty or contain initialization code. It runs when the package is imported.

### Q80: What is a relative import vs absolute import?
- **Absolute**: `from mypackage.mymodule import myfunc` — full path from project root
- **Relative**: `from .mymodule import myfunc` — relative to current package (`.` = current, `..` = parent)

### Q81: What is the `__name__` variable?
`__name__` is a special variable. When a script is run directly, it's `"__main__"`. When imported, it's the module name.

### Q82: What is the `logging` module?
`logging` provides a flexible framework for emitting log messages with different severity levels:

```python
import logging

logging.basicConfig(level=logging.INFO)
logging.debug("Debug message")    # Not shown (below INFO)
logging.info("Info message")      # Shown
logging.warning("Warning!")       # Shown
logging.error("Error occurred")   # Shown
logging.critical("Critical!")     # Shown
```

### Q83: What are log levels in Python?
From lowest to highest severity:
1. `DEBUG` — Detailed diagnostic info
2. `INFO` — General information
3. `WARNING` — Something unexpected, but program still works
4. `ERROR` — A serious problem, some functionality failed
5. `CRITICAL` — A very serious error, program may not continue

### Q84: What is the `try/except/else/finally` structure?
```python
try:
    result = risky_operation()
except ValueError:
    print("Value error")
else:
    # Runs only if NO exception occurred
    print(result)
finally:
    # Always runs
    cleanup()
```

### Q85: What is the `raise` statement?
`raise` throws an exception. You can raise built-in or custom exceptions.

```python
def check_age(age):
    if age < 0:
        raise ValueError("Age cannot be negative")
    return age
```

### Q86: How do you create a custom exception?
```python
class MyError(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code

try:
    raise MyError("Something went wrong", code=500)
except MyError as e:
    print(f"Error: {e}, Code: {e.code}")
```

### Q87: What is the `with` statement for database connections?
```python
import sqlite3
with sqlite3.connect("db.sqlite") as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    # Connection automatically committed/closed
```

### Q88: What is the difference between `read()`, `readline()`, and `readlines()`?
- `read()`: Reads entire file as a single string
- `readline()`: Reads one line at a time
- `readlines()`: Reads all lines into a list of strings

### Q89: What is the `csv` module?
```python
import csv

with open("data.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(row["name"], row["age"])

with open("output.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["name", "age"])
    writer.writerow(["Alice", 30])
```

### Q90: What is the `subprocess` module?
`subprocess` runs external commands from Python:

```python
import subprocess

result = subprocess.run(["ls", "-la"], capture_output=True, text=True)
print(result.stdout)
print(result.returncode)  # 0 = success
```

### Q91: What is the `requests` library?
`requests` is a popular HTTP library (not in stdlib, needs `pip install requests`):

```python
import requests

response = requests.get("https://api.example.com/users")
data = response.json()
print(response.status_code)  # 200

response = requests.post("https://api.example.com/users", json={"name": "Alice"})
```

### Q92: What is the difference between `GET` and `POST` requests?
- `GET`: Retrieves data. Parameters in URL query string. Should not modify data.
- `POST`: Submits data. Parameters in request body. Can create/modify data.

### Q93: What is a contextlib?
`contextlib` provides utilities for creating context managers without classes:

```python
from contextlib import contextmanager

@contextmanager
def open_file(name):
    f = open(name, "w")
    try:
        yield f
    finally:
        f.close()

with open_file("test.txt") as f:
    f.write("Hello")
```

### Q94: What is the `__slots__` attribute?
`__slots__` restricts the attributes a class can have, reducing memory usage and preventing dynamic attribute creation:

```python
class Point:
    __slots__ = ['x', 'y']
    def __init__(self, x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
p.z = 3  # AttributeError: 'Point' object has no attribute 'z'
```

### Q95: What is the difference between `any()` and `all()`?
- `any()`: Returns True if at least one element is truthy
- `all()`: Returns True if all elements are truthy

```python
any([False, False, True])   # True
all([True, True, False])    # False
any([])  # False
all([])  # True (vacuously true)
```

### Q96: What is the `zip()` function?
`zip` pairs elements from multiple iterables:

```python
names = ["Alice", "Bob", "Charlie"]
ages = [25, 30, 35]
list(zip(names, ages))  # [("Alice", 25), ("Bob", 30), ("Charlie", 35)]

# Unzip
pairs = [("Alice", 25), ("Bob", 30)]
names, ages = zip(*pairs)
```

### Q97: What is the `enumerate()` function?
`enumerate` adds a counter to an iterable:

```python
fruits = ["apple", "banana", "cherry"]
for index, fruit in enumerate(fruits):
    print(f"{index}: {fruit}")
# 0: apple, 1: banana, 2: cherry

for index, fruit in enumerate(fruits, start=1):
    print(f"{index}: {fruit}")
# 1: apple, 2: banana, 3: cherry
```

### Q98: What is the difference between `min()`, `max()` with and without `key`?
```python
nums = [1, -5, 3, -2]
min(nums)              # -5
min(nums, key=abs)     # 1 (smallest absolute value)

words = ["apple", "pie", "banana"]
max(words)             # "pie" (alphabetically last)
max(words, key=len)    # "banana" (longest)
```

### Q99: What is the `walrus operator` (`:=`)?
The walrus operator assigns a value as part of an expression (Python 3.8+):

```python
# Without walrus
line = input()
while line != "quit":
    print(line)
    line = input()

# With walrus
while (line := input()) != "quit":
    print(line)
```

### Q100: What is the difference between `copy()` and `deepcopy()` on a list?
- `copy()`: Creates a new list, but nested objects are shared (shallow)
- `deepcopy()`: Creates a new list with all nested objects recursively copied (deep)

```python
import copy
a = [[1, 2], [3, 4]]
b = a.copy()           # Shallow: b[0] is a[0]
c = copy.deepcopy(a)   # Deep: c[0] is a new list
a[0][0] = 99
b[0][0]  # 99 (shared)
c[0][0]  # 1 (independent)
```

---

## Docker (100 Questions)

### Q101: What is Docker?
Docker is a platform for developing, shipping, and running applications in **containers**. Containers package an application with all its dependencies so it runs consistently across any environment.

### Q102: What is a container?
A container is a lightweight, standalone, executable package that includes everything needed to run an application: code, runtime, libraries, environment variables, and config files.

### Q103: What is the difference between a container and a virtual machine?
- **VM**: Includes a full guest OS. Heavy (GBs). Slow to start. Strong isolation.
- **Container**: Shares the host OS kernel. Lightweight (MBs). Fast to start (seconds). Less isolation but more efficient.

```
VM:           [App] [Bins/Libs] [Guest OS] → [Hypervisor] → [Host OS] → [Hardware]
Container:    [App] [Bins/Libs] → [Docker Engine] → [Host OS] → [Hardware]
```

### Q104: What is a Docker image?
An image is a read-only template with instructions for creating a container. It includes the application code, libraries, tools, dependencies, and a start command.

### Q105: What is a Dockerfile?
A Dockerfile is a text file containing a series of instructions that Docker uses to build an image.

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "app.py"]
```

### Q106: What is the difference between an image and a container?
- **Image**: Read-only template (blueprint). Cannot be "run."
- **Container**: A running instance of an image. Can be started, stopped, paused, removed.

```bash
docker build -t myapp .     # Build image from Dockerfile
docker run myapp             # Create and start container from image
```

### Q107: What does `FROM` do in a Dockerfile?
`FROM` specifies the base image to build on. Every Dockerfile must start with a `FROM` instruction.

```dockerfile
FROM python:3.12-slim
FROM node:20-alpine
FROM ubuntu:22.04
```

### Q108: What does `RUN` do in a Dockerfile?
`RUN` executes a command during the **build** phase and creates a new layer in the image.

```dockerfile
RUN apt-get update && apt-get install -y curl
RUN pip install -r requirements.txt
```

### Q109: What does `CMD` do in a Dockerfile?
`CMD` specifies the default command to run when a container starts. There can only be one `CMD` (if multiple, only the last one takes effect).

```dockerfile
CMD ["python", "app.py"]
```

### Q110: What does `ENTRYPOINT` do in a Dockerfile?
`ENTRYPOINT` sets the main executable for the container. Unlike `CMD`, it cannot be easily overridden at runtime. `CMD` can provide default arguments to `ENTRYPOINT`.

```dockerfile
ENTRYPOINT ["python"]
CMD ["app.py"]
# docker run myapp → python app.py
# docker run myapp test.py → python test.py
```

### Q111: What is the difference between `CMD` and `ENTRYPOINT`?
- **CMD**: Default command, easily overridden by `docker run <command>`
- **ENTRYPOINT**: Fixed command, arguments from `docker run` are appended as arguments

### Q112: What does `COPY` do in a Dockerfile?
`COPY` copies files or directories from the host machine into the image during build.

```dockerfile
COPY . /app
COPY requirements.txt /app/
```

### Q113: What does `ADD` do in a Dockerfile?
`ADD` is similar to `COPY` but also supports:
- Auto-extraction of tar archives
- Downloading from URLs

**Best practice**: Use `COPY` for simple file copying. Use `ADD` only when you need its extra features.

### Q114: What does `WORKDIR` do in a Dockerfile?
`WORKDIR` sets the working directory for subsequent instructions (`RUN`, `CMD`, `ENTRYPOINT`, `COPY`).

```dockerfile
WORKDIR /app
COPY . .        # Copies into /app
RUN pip install -r requirements.txt  # Runs in /app
```

### Q115: What does `EXPOSE` do in a Dockerfile?
`EXPOSE` documents which port the container listens on. It does NOT actually publish the port. You still need `-p` when running.

```dockerfile
EXPOSE 8000
# docker run -p 8000:8000 myapp  → Actually publishes the port
```

### Q116: What does `ENV` do in a Dockerfile?
`ENV` sets environment variables inside the image. These persist in the container.

```dockerfile
ENV PYTHONPATH=/app
ENV DEBUG=true
```

### Q117: What is the difference between `ARG` and `ENV`?
- **ARG**: Build-time variable only. Not available after the image is built.
- **ENV**: Runtime variable. Available in the running container.

```dockerfile
ARG VERSION=3.12        # Build time only
FROM python:${VERSION}
ENV APP_ENV=production  # Available at runtime too
```

### Q118: What is a Docker layer?
Each instruction in a Dockerfile creates a layer. Docker caches layers, so if a layer hasn't changed, it's reused on rebuild — making builds faster.

```
FROM python:3.12-slim  → Layer 1 (cached)
WORKDIR /app           → Layer 2 (cached)
COPY requirements.txt  → Layer 3 (changes if file changes)
RUN pip install ...    → Layer 4 (rebuilt if layer 3 changed)
COPY . .               → Layer 5 (rebuilt if any source file changes)
```

### Q119: Why is the order of instructions in a Dockerfile important?
Docker caches layers. If a layer changes, all subsequent layers are rebuilt. So you should put rarely-changing instructions (like installing dependencies) before frequently-changing ones (like copying source code).

```dockerfile
# GOOD: requirements rarely change, so pip install is cached
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .   # Source changes often, but only this layer rebuilds

# BAD: any source change invalidates the pip install cache
COPY . .
RUN pip install -r requirements.txt
```

### Q120: What is a multi-stage build?
A multi-stage build uses multiple `FROM` statements to create smaller images. You build in one stage and copy only the needed artifacts to the final stage.

```dockerfile
# Stage 1: Build
FROM node:20 AS builder
WORKDIR /app
COPY . .
RUN npm run build

# Stage 2: Production (smaller image)
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
```

### Q121: What is `docker build`?
`docker build` reads a Dockerfile and creates an image.

```bash
docker build -t myapp:latest .
#  -t: tag (name:tag)
#  . : build context (current directory)
```

### Q122: What is `docker run`?
`docker run` creates a new container from an image and starts it.

```bash
docker run -d -p 8000:8000 --name myapp myapp:latest
#  -d: detached (background)
#  -p: port mapping (host:container)
#  --name: container name
```

### Q123: What is `docker ps`?
`docker ps` lists running containers. Use `docker ps -a` to see all containers (including stopped).

### Q124: What is `docker images`?
`docker images` lists all images stored on your machine.

### Q125: How do you stop and remove a container?
```bash
docker stop <container_id>    # Stop a running container
docker rm <container_id>      # Remove a stopped container
docker rm -f <container_id>   # Force remove a running container
```

### Q126: How do you remove a Docker image?
```bash
docker rmi <image_id>
docker rmi myapp:latest
```
You cannot remove an image if a container is using it. Remove the container first.

### Q127: What is `docker exec`?
`docker exec` runs a command inside a running container.

```bash
docker exec -it myapp bash      # Open a bash shell inside the container
docker exec myapp python test.py  # Run a Python script inside
```

### Q128: What is `docker logs`?
`docker logs` shows the output (stdout/stderr) of a container.

```bash
docker logs myapp           # All logs
docker logs -f myapp        # Follow (tail) logs
docker logs --tail 50 myapp # Last 50 lines
```

### Q129: What is `docker-compose`?
Docker Compose is a tool for defining and running multi-container applications. You define services in a `docker-compose.yml` file.

```yaml
version: "3.8"
services:
  web:
    build: .
    ports:
      - "8000:8000"
  db:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: secret
```

```bash
docker-compose up        # Start all services
docker-compose down      # Stop and remove all services
docker-compose up -d     # Start in background
```

### Q130: What is a Docker volume?
A volume is Docker's mechanism for persistent data. Data in volumes survives container removal.

```bash
docker run -v mydata:/app/data myapp          # Named volume
docker run -v /host/path:/container/path myapp # Bind mount
```

### Q131: What is the difference between a named volume and a bind mount?
- **Named volume**: Docker manages the storage location. Good for persistent data.
- **Bind mount**: You specify a host directory. Good for development (live code reloading).

### Q132: What is a Docker network?
A network allows containers to communicate with each other. By default, Docker creates a bridge network.

```bash
docker network create mynet
docker run --network mynet myapp
```

### Q133: What is `docker pull`?
`docker pull` downloads an image from a registry (like Docker Hub) without running it.

```bash
docker pull python:3.12-slim
```

### Q134: What is `docker push`?
`docker push` uploads an image to a registry.

```bash
docker tag myapp username/myapp:latest
docker push username/myapp:latest
```

### Q135: What is Docker Hub?
Docker Hub is the default public registry for Docker images. It hosts official images (like `python`, `nginx`, `postgres`) and user images.

### Q136: What is a `.dockerignore` file?
Similar to `.gitignore`, it tells Docker which files to exclude from the build context, making builds faster and images smaller.

```
# .dockerignore
__pycache__
*.pyc
.git
.env
venv/
```

### Q137: What is the Docker build context?
The build context is the set of files sent to the Docker daemon when building an image. It's the directory path you specify in `docker build` (e.g., `.` in `docker build .`).

### Q138: What does `docker tag` do?
`docker tag` creates a new tag (alias) for an existing image. It doesn't create a new image — just a new name pointing to the same image.

```bash
docker tag myapp myapp:v1.0
docker tag myapp username/myapp:latest
```

### Q139: What is the difference between `docker stop` and `docker kill`?
- `docker stop`: Sends SIGTERM, waits 10s for graceful shutdown, then SIGKILL
- `docker kill`: Sends SIGKILL immediately (no graceful shutdown)

### Q140: What is `docker inspect`?
`docker inspect` returns detailed JSON information about a container or image, including its config, network settings, volumes, and state.

```bash
docker inspect myapp
docker inspect --format '{{.NetworkSettings.IPAddress}}' myapp
```

### Q141: What is `docker stats`?
`docker stats` shows real-time resource usage of running containers (CPU, memory, network, disk I/O).

```bash
docker stats
# CONTAINER  CPU%  MEM USAGE  MEM%  NET I/O  BLOCK I/O
# myapp      0.5%  128MiB     2.5%  5kB/3kB  10MB/0B
```

### Q142: What is `docker system prune`?
`docker system prune` removes unused data: stopped containers, dangling images, unused networks, and build cache. Use `--volumes` to also remove unused volumes.

```bash
docker system prune        # Remove unused data
docker system prune -a     # Also remove all unused images (not just dangling)
```

### Q143: What is a dangling image?
A dangling image is an image that has no tag and is not referenced by any container. It usually results from rebuilding an image with the same tag — the old image loses its tag and becomes dangling.

### Q144: What is `docker-compose up --build`?
The `--build` flag forces Docker Compose to rebuild images before starting containers, even if the images already exist.

### Q145: What is the difference between `docker-compose up` and `docker-compose start`?
- `docker-compose up`: Creates and starts containers (builds if needed)
- `docker-compose start`: Starts existing stopped containers (does not create new ones)

### Q146: What is `docker-compose down -v`?
The `-v` flag also removes named volumes declared in the `volumes` section of the compose file. Useful for clean resets.

### Q147: What are Docker network types?
- **bridge**: Default. Containers on the same bridge can communicate. Isolated from host.
- **host**: Container uses the host's network directly. No isolation.
- **none**: No networking.
- **overlay**: For multi-host communication (Docker Swarm).
- **macvlan**: Assigns a MAC address to the container, making it appear as a physical device.

### Q148: What is `HEALTHCHECK` in a Dockerfile?
`HEALTHCHECK` tells Docker how to test if the container is healthy. Docker runs the command periodically and marks the container as healthy/unhealthy.

```dockerfile
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```

### Q149: What is the difference between `shell` form and `exec` form in Dockerfile?
- **Shell form**: `CMD python app.py` — runs as `/bin/sh -c "python app.py"`
- **Exec form**: `CMD ["python", "app.py"]` — runs directly, no shell. Recommended.

### Q150: What is `.dockerignore` and why should you use it?
It prevents unnecessary files from being sent to the build context, making builds faster and images smaller. Always exclude `.git`, `__pycache__`, `venv`, `.env`, test files, etc.

### Q151: What is `USER` in a Dockerfile?
`USER` sets the user to run subsequent commands and the container as. Best practice for security — don't run as root.

```dockerfile
RUN groupadd -r appuser && useradd -r -g appuser appuser
USER appuser
```

### Q152: What is `LABEL` in a Dockerfile?
`LABEL` adds metadata to an image as key-value pairs. Useful for tracking version, author, description.

```dockerfile
LABEL maintainer="dev@example.com"
LABEL version="1.0"
LABEL description="My Python App"
```

### Q153: What is `docker history`?
`docker history` shows the layers of an image and the commands that created them. Useful for debugging large images.

```bash
docker history myapp:latest
```

### Q154: What is `docker save` and `docker load`?
- `docker save`: Exports an image to a tar archive file
- `docker load`: Imports an image from a tar archive

```bash
docker save myapp:latest -o myapp.tar
docker load -i myapp.tar
```

### Q155: What is `docker cp`?
`docker cp` copies files between a container and the host.

```bash
docker cp myapp:/app/logs.txt ./logs.txt    # Container → Host
docker cp ./config.yaml myapp:/app/config.yaml  # Host → Container
```

### Q156: What is `docker rename`?
`docker rename` changes the name of a container.

```bash
docker rename old_name new_name
```

### Q157: What is `docker port`?
`docker port` shows port mappings for a container.

```bash
docker port myapp
# 8000/tcp -> 0.0.0.0:8080
```

### Q158: What is the difference between `docker-compose.yml` and `docker-compose.override.yml`?
Docker Compose automatically reads both files and merges them. `docker-compose.yml` has the base config, `docker-compose.override.yml` has local overrides (e.g., development settings).

### Q159: What are Docker Compose profiles?
Profiles allow you to group services and start only specific groups:

```yaml
services:
  web:
    image: myapp
  db:
    image: postgres
    profiles: ["full"]
  redis:
    image: redis
    profiles: ["full"]
```

```bash
docker-compose up                # Only starts web
docker-compose --profile full up # Starts web, db, redis
```

### Q160: What is `docker-compose exec`?
`docker-compose exec` runs a command in a running service container.

```bash
docker-compose exec web bash
docker-compose exec db psql -U postgres
```

### Q161: What is `docker-compose logs`?
`docker-compose logs` shows logs from all services or a specific one.

```bash
docker-compose logs              # All services
docker-compose logs web          # Only web service
docker-compose logs -f web       # Follow web logs
```

### Q162: What is `depends_on` in docker-compose?
`depends_on` controls startup order. The dependent service waits for the dependency to start, but does NOT wait for it to be "ready" (use healthchecks for that).

```yaml
services:
  web:
    depends_on:
      - db
  db:
    image: postgres:15
```

### Q163: What is `docker swarm`?
Docker Swarm is Docker's native orchestration tool for running containers across multiple hosts. It provides service discovery, load balancing, and scaling. (Kubernetes is more popular for production.)

### Q164: What is a Docker service in Swarm?
A service is a definition of how a container should run across the swarm — including replicas, networks, and ports. Docker Swarm ensures the desired number of replicas are always running.

### Q165: What is `docker stack deploy`?
`docker stack deploy` deploys a compose file to a Docker Swarm cluster as a stack of services.

```bash
docker stack deploy -c docker-compose.yml mystack
```

### Q166: What is the difference between Docker Community Edition and Enterprise Edition?
- **CE**: Free, open-source. Includes core Docker engine and Docker Compose.
- **EE**: Paid. Adds certified images, vulnerability scanning, and enterprise support.

### Q167: What is Docker Scout?
Docker Scout is a tool for analyzing image security. It scans images for vulnerabilities and provides recommendations.

### Q168: What is a Docker registry vs Docker Hub?
- **Registry**: A server that stores Docker images (can be private)
- **Docker Hub**: A specific public registry (the default one)
- You can run your own registry with `docker run -d -p 5000:5000 registry`

### Q169: What is `docker buildx`?
`docker buildx` is an extended build tool that supports multi-platform builds (e.g., building for ARM and x86 from one command).

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t myapp:latest .
```

### Q170: What is `VOLUME` in a Dockerfile?
`VOLUME` creates a mount point in the image, telling Docker that this directory should be stored externally (in a volume) rather than in the container's writable layer.

```dockerfile
VOLUME /app/data
```

### Q171: What is the `STOPSIGNAL` instruction?
`STOPSIGNAL` sets the system call signal for stopping the container (default is SIGTERM).

```dockerfile
STOPSIGNAL SIGQUIT
```

### Q172: What is the `SHELL` instruction?
`SHELL` overrides the default shell used for shell-form commands. Useful on Windows to switch from `cmd` to `powershell`.

```dockerfile
SHELL ["powershell", "-Command"]
```

### Q173: What is `docker commit`?
`docker commit` creates a new image from a container's current state. It's useful for debugging but not recommended for production (use Dockerfile instead).

```bash
docker commit myapp myapp:debugged
```

### Q174: What is `docker diff`?
`docker diff` shows files changed in a container's filesystem since it was started (A=added, C=changed, D=deleted).

```bash
docker diff myapp
```

### Q175: What is the `--rm` flag in `docker run`?
`--rm` automatically removes the container when it exits. Useful for one-off commands.

```bash
docker run --rm python:3.12 python -c "print('Hello')"
```

### Q176: What is `docker login`?
`docker login` authenticates with a registry so you can push/pull private images.

```bash
docker login              # Docker Hub
docker login registry.example.com  # Private registry
```

### Q177: What is `docker logout`?
`docker logout` removes registry credentials from the local machine.

### Q178: What is a Docker secret?
In Docker Swarm, a secret is sensitive data (passwords, keys) stored securely and only accessible to services that need them. They are mounted as files in `/run/secrets/`.

### Q179: What is `docker config`?
In Docker Swarm, a config is non-sensitive configuration data stored externally and mounted into containers as files.

### Q180: What is the difference between `docker-compose` v2 and v3?
- **v2**: Focused on multi-container dev environments. Supports `volumes_from`, `cpu_share`.
- **v3**: Focused on Swarm deployment. Removed some dev features, added `deploy` section for replicas, placement, resources.

### Q181: What is the `deploy` section in docker-compose?
The `deploy` section configures how a service runs in Docker Swarm (replicas, resources, restart policy, placement).

```yaml
deploy:
  replicas: 3
  resources:
    limits:
      memory: 512M
  restart_policy:
    condition: on-failure
```

### Q182: What is `docker-compose config`?
`docker-compose config` validates and displays the resolved compose file (after merging overrides and interpolating variables).

### Q183: What is `docker-compose down --rmi all`?
Removes all images used by the compose services, in addition to containers and networks.

### Q184: What is the `restart` policy in docker-compose?
Controls when a container restarts:
- `no` (default): Never restart
- `always`: Always restart on exit
- `unless-stopped`: Always restart unless manually stopped
- `on-failure`: Restart only on non-zero exit code

```yaml
restart: unless-stopped
```

### Q185: What is `env_file` in docker-compose?
`env_file` loads environment variables from a file into the container.

```yaml
env_file:
  - .env
  - .env.production
```

### Q186: What is the difference between `ports` and `expose` in docker-compose?
- `ports`: Publishes to the host (`"8080:80"` — host:container)
- `expose`: Only makes the port accessible to linked services (not the host)

```yaml
ports:
  - "8080:80"    # Accessible from host
expose:
  - "9000"       # Only accessible from other containers
```

### Q187: What is `docker network connect`?
`docker network connect` attaches a running container to an additional network.

```bash
docker network connect mynet myapp
```

### Q188: What is `docker network disconnect`?
`docker network disconnect` removes a container from a network.

### Q189: What is `docker volume create`?
`docker volume create` creates a named volume explicitly (they can also be created automatically by `docker run -v`).

```bash
docker volume create mydata
```

### Q190: What is `docker volume ls`?
`docker volume ls` lists all Docker volumes on the host.

### Q191: What is `docker volume inspect`?
`docker volume inspect` shows details about a volume, including its mountpoint on the host.

### Q192: What is `docker volume rm`?
`docker volume rm` removes a named volume. The volume must not be in use by any container.

### Q193: What is `docker image prune`?
`docker image prune` removes unused images. Use `-a` to remove all unused images (not just dangling ones).

### Q194: What is `docker container prune`?
`docker container prune` removes all stopped containers.

### Q195: What is `docker network prune`?
`docker network prune` removes all unused networks.

### Q196: What is the `--no-cache` flag in `docker build`?
`--no-cache` disables layer caching, forcing every instruction to be re-executed. Useful when you need a completely fresh build.

```bash
docker build --no-cache -t myapp .
```

### Q197: What is the `--platform` flag?
`--platform` specifies the target platform (OS/architecture) for the build or run. Useful for cross-platform development.

```bash
docker build --platform linux/arm64 -t myapp .
```

### Q198: What is `docker context`?
`docker context` manages multiple Docker endpoints. Useful for switching between local Docker and remote Docker hosts.

```bash
docker context create remote --docker "host=ssh://user@server"
docker context use remote
```

### Q199: What is a `.env` file in Docker Compose?
Docker Compose automatically reads a `.env` file in the same directory for variable interpolation in the compose file.

```env
# .env
POSTGRES_PASSWORD=secret
PORT=8000
```

```yaml
# docker-compose.yml
services:
  db:
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
  web:
    ports:
      - "${PORT}:8000"
```

### Q200: What are Docker best practices for Python apps?
1. Use `python:slim` or `python:alpine` base images for smaller size
2. Use multi-stage builds to exclude build tools from final image
3. Put `COPY requirements.txt` + `RUN pip install` before `COPY . .` for caching
4. Use `.dockerignore` to exclude unnecessary files
5. Run as non-root user with `USER` instruction
6. Use `HEALTHCHECK` for container health monitoring
7. Pin exact versions in `requirements.txt` for reproducibility
8. Use `exec` form for `CMD`/`ENTRYPOINT` (not shell form)
9. Combine `RUN` commands with `&&` to reduce layers
10. Use `docker-compose` for local development, Dockerfile for production

---

## Pytest (100 Questions)

### Q201: What is pytest?
Pytest is a popular Python testing framework. It makes it easy to write simple, readable tests and provides powerful features like fixtures, parameterization, and detailed failure reports.

### Q202: How do you install pytest?
```bash
pip install pytest
```

### Q203: How do you write a basic test in pytest?
Create a file named `test_something.py` with functions starting with `test_`:

```python
# test_math.py
def test_addition():
    assert 1 + 1 == 2
```

Run with:
```bash
pytest
```

### Q204: What is the naming convention for pytest files and functions?
- **Files**: `test_*.py` or `*_test.py`
- **Functions**: `test_*` (must start with `test_`)
- **Classes**: `Test*` (must start with `Test`, no `__init__` method)

### Q205: What is `assert` in pytest?
`assert` is Python's built-in keyword. If the expression is `False`, the test fails. Pytest enhances assertion failure messages to show the values.

```python
def test_string():
    assert "hello" == "hello"
    assert "hello".upper() == "HELLO"
```

### Q206: How do you run a specific test file?
```bash
pytest test_math.py
```

### Q207: How do you run a specific test function?
```bash
pytest test_math.py::test_addition
```

### Q208: What are common pytest command-line options?
```bash
pytest -v              # Verbose output (show each test)
pytest -s              # Show print statements (don't capture stdout)
pytest -k "addition"   # Run tests matching the keyword
pytest --tb=short      # Short traceback format
pytest -x              # Stop on first failure
pytest --maxfail=2     # Stop after 2 failures
```

### Q209: What is a fixture in pytest?
A fixture is a function that provides setup data or resources to tests. Fixtures are reusable and can be shared across multiple tests.

```python
import pytest

@pytest.fixture
def sample_list():
    return [1, 2, 3, 4, 5]

def test_sum(sample_list):
    assert sum(sample_list) == 15

def test_length(sample_list):
    assert len(sample_list) == 5
```

### Q210: What are fixture scopes in pytest?
Scopes control how often a fixture is created:
- **`function`** (default): Created for each test function
- **`class`**: Created once per test class
- **`module`**: Created once per test file
- **`session`**: Created once for the entire test session

```python
@pytest.fixture(scope="module")
def db_connection():
    conn = create_connection()
    yield conn  # Teardown after all tests in module
    conn.close()
```

### Q211: What is the `yield` keyword in fixtures?
`yield` separates setup from teardown. Code before `yield` is setup, code after is teardown.

```python
@pytest.fixture
def temp_file():
    # Setup
    f = open("temp.txt", "w")
    yield f
    # Teardown (always runs, even if test fails)
    f.close()
    import os
    os.remove("temp.txt")
```

### Q212: What is `conftest.py`?
`conftest.py` is a special file where you define shared fixtures. Pytest automatically discovers fixtures in `conftest.py` without importing them.

```
tests/
  conftest.py          # Shared fixtures (auto-discovered)
  test_math.py
  test_string.py
```

```python
# conftest.py
import pytest

@pytest.fixture
def sample_data():
    return {"name": "Alice", "age": 30}
```

### Q213: How do you test for exceptions in pytest?
Use `pytest.raises` as a context manager:

```python
import pytest

def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        result = 10 / 0

def test_value_error():
    with pytest.raises(ValueError, match="invalid"):
        int("abc")
```

### Q214: What is parametrize in pytest?
`@pytest.mark.parametrize` allows you to run the same test with different inputs:

```python
@pytest.mark.parametrize("input, expected", [
    (1, 1),
    (2, 4),
    (3, 9),
    (4, 16),
])
def test_square(input, expected):
    assert input ** 2 == expected
```

This runs 4 separate test cases.

### Q215: What are markers in pytest?
Markers are labels you can put on tests to categorize them or control execution.

```python
import pytest

@pytest.mark.slow
def test_large_dataset():
    # Takes a long time
    pass

@pytest.mark.skip(reason="Not implemented yet")
def test_future_feature():
    pass

@pytest.mark.skipif(sys.platform == "win32", reason="Linux only")
def test_linux_feature():
    pass
```

Run specific markers:
```bash
pytest -m slow          # Run only slow tests
pytest -m "not slow"    # Run everything except slow tests
```

### Q216: What is `pytest.mark.xfail`?
`xfail` marks a test as expected to fail. If it fails, it's shown as `XFAIL` (expected failure). If it passes, it's shown as `XPASS` (unexpected pass).

```python
@pytest.mark.xfail(reason="Known bug #123")
def test_known_bug():
    assert buggy_function() == "correct"
```

### Q217: How do you use `monkeypatch` in pytest?
`monkeypatch` is a built-in fixture for safely modifying or mocking attributes, environment variables, and functions during tests.

```python
def test_env_var(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://test")
    assert os.environ["DATABASE_URL"] == "sqlite://test"
    # After test, the env var is automatically restored

def test_mock_function(monkeypatch):
    monkeypatch.setattr("os.getcwd", lambda: "/fake/path")
    assert os.getcwd() == "/fake/path"
```

### Q218: What is the difference between `setup`/`teardown` methods and fixtures?
- **`setup`/`teardown`**: Old-style (xUnit) methods. `setup_method()` runs before each test, `teardown_method()` after.
- **Fixtures**: Modern pytest approach. More flexible, reusable, support dependency injection and scopes.

```python
# Old style
class TestMath:
    def setup_method(self):
        self.data = [1, 2, 3]

    def test_sum(self):
        assert sum(self.data) == 6

    def teardown_method(self):
        self.data = None
```

### Q219: How do you mock objects in pytest?
Use the `unittest.mock` module (comes with Python) or the `pytest-mock` plugin:

```python
from unittest.mock import Mock, patch

def test_api_call():
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"key": "value"}

    with patch("requests.get", return_value=mock_response):
        result = fetch_data()
        assert result == {"key": "value"}
```

With `pytest-mock` (uses `mocker` fixture):
```python
def test_api_call(mocker):
    mock_get = mocker.patch("requests.get")
    mock_get.return_value.status_code = 200
    # ...
```

### Q220: What is `capfd` in pytest?
`capfd` captures stdout/stderr output during a test.

```python
def test_print(capfd):
    print("Hello World")
    captured = capfd.readouterr()
    assert "Hello World" in captured.out
```

### Q221: What is `capsys` in pytest?
`capsys` is similar to `capfd` but captures at the Python level (sys.stdout/sys.stderr) rather than file descriptor level.

```python
def test_print(capsys):
    print("Hello")
    captured = capsys.readouterr()
    assert "Hello" in captured.out
```

### Q222: How do you structure a test using the Arrange-Act-Assert pattern?
```python
def test_addition():
    # Arrange
    a = 5
    b = 3

    # Act
    result = a + b

    # Assert
    assert result == 8
```

### Q223: What is `tmp_path` in pytest?
`tmp_path` is a built-in fixture that provides a unique temporary directory for each test. It's automatically cleaned up after the test.

```python
def test_file_write(tmp_path):
    file_path = tmp_path / "test.txt"
    file_path.write_text("Hello")
    assert file_path.read_text() == "Hello"
```

### Q224: How do you generate a test coverage report?
Install `pytest-cov` and use the `--cov` flag:

```bash
pip install pytest-cov
pytest --cov=myapp --cov-report=term-missing
```

This shows which lines of your code are covered by tests.

### Q225: What is a good test structure for a Python project?
```
project/
  src/
    myapp/
      __init__.py
      calculator.py
  tests/
    __init__.py
    conftest.py          # Shared fixtures
    test_calculator.py   # Tests for calculator module
    test_helpers.py      # Tests for helper functions
  pytest.ini             # Pytest configuration
  requirements.txt
```

```ini
# pytest.ini
[pytest]
testpaths = tests
addopts = -v --tb=short
markers =
    slow: marks tests as slow
    integration: marks integration tests
```

### Q226: What is `pytest.fixture` with `params`?
You can parametrize fixtures to run tests multiple times with different data:

```python
@pytest.fixture(params=[1, 2, 3])
def number(request):
    return request.param

def test_is_positive(number):
    assert number > 0
# Runs 3 times: test_is_positive[1], test_is_positive[2], test_is_positive[3]
```

### Q227: What is `request` in pytest fixtures?
`request` is a built-in fixture that gives access to test context. It's commonly used to access parametrized values (`request.param`) or the test node.

### Q228: What is `autouse` in fixtures?
`autouse=True` makes a fixture run automatically for every test, without needing to explicitly request it:

```python
@pytest.fixture(autouse=True)
def reset_db():
    # Runs before every test in the file
    db.reset()
```

### Q229: How do you use fixtures from other files?
Put shared fixtures in `conftest.py`. For fixtures in other test files, import them explicitly or use `conftest.py` at the appropriate directory level.

### Q230: What is `pytest.ini`?
`pytest.ini` is the configuration file for pytest. It lets you set test paths, addopts, markers, and other settings.

```ini
[pytest]
testpaths = tests
addopts = -v --tb=short
markers =
    slow: marks tests as slow
```

### Q231: What is `pyproject.toml` for pytest?
You can configure pytest in `pyproject.toml` under `[tool.pytest.ini_options]`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --tb=short"
markers = ["slow: marks tests as slow"]
```

### Q232: What is `setup.cfg` for pytest?
Another way to configure pytest, under `[tool:pytest]`:

```ini
[tool:pytest]
testpaths = tests
addopts = -v
```

### Q233: What is `conftest.py` scoping?
`conftest.py` files are hierarchical. A fixture in `tests/conftest.py` applies to all tests in `tests/`. A fixture in `tests/unit/conftest.py` only applies to tests in `tests/unit/`.

### Q234: What is `pytest.skip()` vs `pytest.mark.skip`?
- `pytest.skip("reason")`: Skips at runtime (inside the test function)
- `@pytest.mark.skip(reason="...")`: Skips at collection time (decorator)

### Q235: What is `pytest.importorskip`?
Skips a test if a module cannot be imported. Useful for optional dependencies:

```python
pytest.importorskip("numpy")
def test_numpy():
    import numpy as np
    assert np.array([1, 2]).sum() == 3
```

### Q236: What is `pytest.approx` for floating point comparisons?
`pytest.approx` compares floating point numbers with a tolerance:

```python
def test_float():
    assert 0.1 + 0.2 == pytest.approx(0.3)
    assert 3.14159 == pytest.approx(3.14, abs=0.01)
```

### Q237: What is `pytest.deprecated_call`?
Tests that a `DeprecationWarning` is raised:

```python
def test_deprecated():
    with pytest.deprecated_call():
        old_function()
```

### Q238: What is `pytest.warns`?
Tests that a specific warning is raised:

```python
def test_warning():
    with pytest.warns(UserWarning):
        warnings.warn("Be careful", UserWarning)
```

### Q239: What is `--ff` (failed first) in pytest?
`--ff` (or `--failed-first`) runs the tests that failed in the last run first, then the rest.

### Q240: What is `--lf` (last failed) in pytest?
`--lf` (or `--last-failed`) runs only the tests that failed in the last run.

### Q241: What is `--pdb` in pytest?
`--pdb` drops into the Python debugger at the point of failure. Useful for interactive debugging.

### Q242: What is `--lf --ff` combined?
Runs only failed tests, with the failed ones first.

### Q243: What is `pytest-xdist`?
`pytest-xdist` is a plugin for parallel test execution:

```bash
pip install pytest-xdist
pytest -n 4  # Run tests across 4 CPU cores
```

### Q244: What is `pytest-asyncio`?
`pytest-asyncio` provides support for testing async code:

```python
import pytest

@pytest.mark.asyncio
async def test_async_function():
    result = await my_async_function()
    assert result == "expected"
```

### Q245: What is `pytest-httpx` or `pytest-requests`?
Plugins for mocking HTTP requests in tests. They intercept HTTP calls and return predefined responses.

### Q246: What is `pytest-cli` vs `pytest` command?
They're the same. `pytest` is the standard command. Some older projects use `py.test`.

### Q247: How do you test a class with pytest?
```python
class TestCalculator:
    def test_add(self):
        assert Calculator.add(1, 2) == 3

    def test_subtract(self):
        assert Calculator.subtract(5, 3) == 2
```

### Q248: What is `pytest.fixture` with `name` parameter?
You can give a fixture a different name than its function:

```python
@pytest.fixture(name="db")
def _create_db():
    return Database()

def test_query(db):  # Uses "db" not "_create_db"
    assert db.query("SELECT 1")
```

### Q249: What is `pytest.Config`?
`pytest.Config` provides access to configuration and command-line options. Available via `request.config` or the `pytest_configure` hook.

### Q250: What are pytest hooks?
Hooks are functions that pytest calls at specific points. Defined in `conftest.py`:

```python
def pytest_runtest_setup(item):
    # Called before each test
    print(f"Setting up {item}")

def pytest_runtest_teardown(item, nextitem):
    # Called after each test
    print(f"Tearing down {item}")
```

### Q251: What is `pytest_collection_modifyitems`?
A hook that lets you modify collected test items (reorder, skip, add markers):

```python
def pytest_collection_modifyitems(config, items):
    # Skip all tests with "slow" marker if --fast is passed
    if config.getoption("--fast"):
        skip_slow = pytest.mark.skip(reason="Fast mode")
        for item in items:
            if "slow" in item.keywords:
                item.add_marker(skip_slow)
```

### Q252: What is `conftest.py` `pytest_addoption`?
Adds custom command-line options:

```python
def pytest_addoption(parser):
    parser.addoption("--env", default="dev", help="Test environment")
```

```bash
pytest --env staging
```

### Q253: What is `request.config.getoption`?
Accesses custom command-line options in tests:

```python
def test_with_env(request):
    env = request.config.getoption("--env")
    assert env == "dev"
```

### Q254: What is `pytest.mark.usefixtures`?
Applies fixtures to a test without using their return value:

```python
@pytest.mark.usefixtures("setup_database")
def test_query():
    # setup_database runs, but we don't use its return value
    assert db.query("SELECT 1")
```

### Q255: What is the difference between `Mock`, `MagicMock`, and `patch`?
- `Mock`: Basic mock object. You set return values and assert calls.
- `MagicMock`: Like Mock but supports magic methods (`__len__`, `__iter__`, etc.)
- `patch`: Replaces an object in a module with a mock for the duration of a test.

### Q256: What is `assert_called_with` in mocking?
Verifies a mock was called with specific arguments:

```python
mock_func.assert_called_with("arg1", keyword="value")
mock_func.assert_called_once()  # Called exactly once
mock_func.assert_not_called()   # Never called
```

### Q257: What is `side_effect` in mocking?
`side_effect` defines what happens when a mock is called:
- A list: Returns each value in sequence
- An exception: Raises the exception
- A function: Calls the function

```python
mock_func.side_effect = [1, 2, 3]  # Returns 1, then 2, then 3
mock_func.side_effect = ValueError("error")  # Raises ValueError
mock_func.side_effect = lambda x: x * 2  # Calls the lambda
```

### Q258: What is `return_value` in mocking?
`return_value` sets what the mock returns when called:

```python
mock_func.return_value = {"status": "ok"}
result = mock_func()  # {"status": "ok"}
```

### Q259: What is `@patch` as a decorator?
`@patch` replaces an object for the duration of the test. The mock is passed as an argument to the test:

```python
@patch("mymodule.requests.get")
def test_fetch(mock_get):
    mock_get.return_value.status_code = 200
    result = mymodule.fetch_data()
    assert result is not None
```

### Q260: What is `patch.object`?
`patch.object` patches a specific attribute on an object:

```python
with patch.object(MyClass, "method", return_value="mocked"):
    assert MyClass().method() == "mocked"
```

### Q261: What is `create_autospec` in mocking?
`create_autospec` creates a mock that has the same API (attributes, methods, signatures) as the original:

```python
mock_requests = create_autospec(requests)
mock_requests.get.return_value.status_code = 200
```

### Q262: What is `pytest-mock`'s `mocker` fixture?
`pytest-mock` provides a `mocker` fixture that wraps `unittest.mock` with a cleaner API and automatic cleanup:

```python
def test_with_mock(mocker):
    mock_get = mocker.patch("requests.get")
    mock_get.return_value.json.return_value = {"key": "value"}
```

### Q263: What is `assert_any_call` in mocking?
Verifies the mock was called with specific args at least once (among potentially other calls):

```python
mock_func("a")
mock_func("b")
mock_func.assert_any_call("a")  # Passes
```

### Q264: What is `call_count` in mocking?
Returns the number of times a mock was called:

```python
mock_func()
mock_func()
assert mock_func.call_count == 2
```

### Q265: What is `mock_calls` in mocking?
A list of all calls made to the mock, including calls to its methods and return value mocks:

```python
mock_obj.method()
mock_obj.attribute.method()
print(mock_obj.mock_calls)  # [call.method(), call.attribute.method()]
```

### Q266: How do you test async functions with pytest?
Use `pytest-asyncio` and mark the test with `@pytest.mark.asyncio`:

```python
@pytest.mark.asyncio
async def test_async_fetch():
    result = await fetch_data()
    assert result == "data"
```

### Q267: What is `anyio` backend in pytest?
`anyio` lets you test async code with different async backends (asyncio, trio):

```python
@pytest.mark.anyio
async def test_with_anyio():
    result = await my_function()
    assert result is True
```

### Q268: What is `pytest-benchmark`?
A plugin for benchmarking code performance:

```python
def test_performance(benchmark):
    result = benchmark(my_function, arg1, arg2)
    assert result is not None
```

### Q269: What is `pytest-timeout`?
A plugin that sets a time limit for each test:

```bash
pip install pytest-timeout
pytest --timeout=10  # Each test has 10 seconds
```

### Q270: What is `pytest-sugar`?
A plugin that provides a prettier test output with progress bar and icons:

```bash
pip install pytest-sugar
pytest  # Now shows a nice progress bar
```

### Q271: What is `pytest-html`?
A plugin that generates an HTML test report:

```bash
pip install pytest-html
pytest --html=report.html
```

### Q272: What is `pytest-repeat`?
A plugin that repeats each test a specified number of times:

```bash
pytest --count=5  # Run each test 5 times
```

### Q273: What is `pytest-randomly`?
A plugin that randomizes test execution order to catch order-dependent test failures:

```bash
pip install pytest-randomly
pytest  # Tests run in random order
```

### Q274: What is `pytest-cov`?
A plugin for measuring code coverage:

```bash
pytest --cov=myapp --cov-report=html
# Generates htmlcov/ directory with detailed coverage report
```

### Q275: What is `--cov-fail-under` in pytest-cov?
Fails the test run if coverage is below a threshold:

```bash
pytest --cov=myapp --cov-fail-under=80
# Fails if coverage < 80%
```

### Q276: What is `pytest-env`?
A plugin for setting environment variables in pytest configuration:

```ini
[pytest]
env =
    DATABASE_URL=sqlite://test
    DEBUG=true
```

### Q277: What is `pytest-freezegun`?
A plugin for freezing time in tests:

```python
from freezegun import freeze_time

@freeze_time("2024-01-15")
def test_date():
    assert datetime.now() == datetime(2024, 1, 15)
```

### Q278: What is `factory_boy` in testing?
`factory_boy` is a library for creating test data factories:

```python
import factory

class UserFactory(factory.Factory):
    class Meta:
        model = User
    name = "Alice"
    email = factory.Sequence(lambda n: f"user{n}@example.com")

user = UserFactory()  # Creates a User with auto-generated data
```

### Q279: What is `pytest-vcr`?
A plugin for recording and replaying HTTP requests:

```python
@pytest.mark.vcr()
def test_api():
    response = requests.get("https://api.example.com/data")
    # First run: records the request/response
    # Subsequent runs: replays the recording (no real HTTP)
```

### Q280: What is `pytest-subtests`?
A plugin for subtests within a single test function:

```python
def test_multiple(subtests):
    for i in range(5):
        with subtests.test(msg=f"case_{i}", i=i):
            assert i >= 0
```

### Q281: What is `pytest-check`?
A plugin that allows multiple assertions in a single test, reporting all failures:

```python
import pytest_check as check

def test_all():
    check.equal(1 + 1, 2)
    check.equal(2 + 2, 4)  # Even if first fails, this still runs
    check.greater(5, 3)
```

### Q282: What is `pytest-socket`?
A plugin that disables network sockets to prevent tests from making real network calls:

```bash
pytest --disable-socket  # All network calls fail
```

### Q283: What is `pytest-aiohttp`?
A plugin for testing aiohttp applications:

```python
async def test_hello(aiohttp_client):
    app = aiohttp.web.Application()
    app.router.add_get("/", hello_handler)
    client = await aiohttp_client(app)
    resp = await client.get("/")
    assert resp.status == 200
```

### Q284: What is `pytest-django`?
A plugin for testing Django applications. Provides fixtures like `db`, `client`, `settings`.

### Q285: What is `pytest-flask`?
A plugin for testing Flask applications:

```python
import pytest

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_home(client):
    resp = client.get('/')
    assert resp.status_code == 200
```

### Q286: What is `pytest-fastapi` / `TestClient`?
FastAPI provides `TestClient` (based on `httpx`) for testing:

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
```

### Q287: What is `pytest` fixture dependency injection?
Fixtures can depend on other fixtures:

```python
@pytest.fixture
def db():
    return Database()

@pytest.fixture
def user(db):  # Depends on db fixture
    return db.create_user("Alice")

def test_user(user):
    assert user.name == "Alice"
```

### Q288: What is `pytest` conftest scope hierarchy?
Fixtures in `conftest.py` are available to:
- Root `conftest.py`: All tests
- Package-level `conftest.py`: Tests in that package
- Test file fixtures: Only tests in that file

### Q289: What is `yield` vs `return` in fixtures?
- `return`: Provides the value, no teardown
- `yield`: Provides the value AND allows teardown code after yield

```python
@pytest.fixture
def with_return():
    return 42  # No teardown

@pytest.fixture
def with_yield():
    setup()
    yield 42
    teardown()  # Always runs
```

### Q290: What is `pytest` fixture finalization?
Finalization is cleanup code that runs after a fixture is no longer needed. Done with `yield` or `request.addfinalizer`:

```python
@pytest.fixture
def db(request):
    conn = Database()
    def cleanup():
        conn.close()
    request.addfinalizer(cleanup)
    return conn
```

### Q291: What is `indirect` parametrization?
`indirect=True` passes parametrize values through a fixture instead of directly to the test:

```python
@pytest.fixture
def user(request):
    return User(name=request.param)

@pytest.mark.parametrize("user", ["Alice", "Bob"], indirect=True)
def test_user(user):
    assert user.name in ["Alice", "Bob"]
```

### Q292: What is `pytest` test IDs?
Each parametrized test gets an ID based on the parameters. You can customize with `ids`:

```python
@pytest.mark.parametrize("x", [1, 2], ids=["one", "two"])
def test_x(x):
    pass
# test_x[one], test_x[two]
```

### Q293: What is `--co` (collect only) in pytest?
`--co` (or `--collect-only`) lists all tests that would run without executing them:

```bash
pytest --co
```

### Q294: What is `pytest` test discovery?
Pytest automatically discovers tests by:
1. Looking in `testpaths` (default: current directory)
2. Finding files matching `test_*.py` or `*_test.py`
3. Finding functions/classes matching `test_*` / `Test*`

### Q295: What is `--rootdir` in pytest?
`--rootdir` sets the root directory for test discovery and configuration file search.

### Q296: What is `--confcutdir` in pytest?
`--confcutdir` limits how far up pytest searches for `conftest.py` files.

### Q297: What is `pytest` exit codes?
- `0`: All tests passed
- `1`: Some tests failed
- `2`: Test execution was interrupted
- `3`: Internal error
- `4`: pytest command line usage error
- `5`: No tests were collected

### Q298: What is `pytest` `--durations`?
Shows the slowest test durations:

```bash
pytest --durations=10  # Show 10 slowest tests
```

### Q299: What is `pytest` `--strict-markers`?
Fails if a test uses an unregistered marker. Forces you to declare all markers in `pytest.ini`:

```ini
[pytest]
addopts = --strict-markers
markers =
    slow: marks tests as slow
```

### Q300: What are best practices for pytest?
1. Follow naming conventions (`test_*.py`, `test_*` functions)
2. Use `conftest.py` for shared fixtures
3. Use `pytest.mark.parametrize` for data-driven tests
4. Test one thing per test function
5. Use descriptive test names
6. Use `--strict-markers` to catch typos
7. Use `--cov` to track coverage
8. Mock external dependencies (APIs, databases)
9. Use `tmp_path` for file operations
10. Keep tests independent — no test should depend on another

---

## FastAPI (100 Questions)

### Q301: What is FastAPI?
FastAPI is a modern, fast (high-performance) web framework for building APIs with Python. It's based on standard Python type hints and uses ASGI (Asynchronous Server Gateway Interface). Key features: automatic OpenAPI docs, type validation via Pydantic, async support, and high performance.

### Q302: How do you install FastAPI?
```bash
pip install fastapi
pip install "uvicorn[standard]"  # ASGI server to run it
```

### Q303: How do you create a basic FastAPI app?
```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"Hello": "World"}
```

Run with:
```bash
uvicorn main:app --reload
```

### Q304: What is `uvicorn`?
Uvicorn is an ASGI server that runs FastAPI applications. It handles HTTP requests and passes them to the app.

```bash
uvicorn main:app --reload  # main.py, app variable, auto-reload on changes
uvicorn main:app --host 0.0.0.0 --port 8000
```

### Q305: What is the difference between ASGI and WSGI?
- **WSGI** (Flask, Django): Synchronous. One request at a time per worker.
- **ASGI** (FastAPI, Starlette): Asynchronous. Can handle many concurrent requests. Supports WebSockets.

### Q306: What are path parameters in FastAPI?
Path parameters are extracted from the URL path:

```python
@app.get("/items/{item_id}")
def read_item(item_id: int):
    return {"item_id": item_id}
# GET /items/42 → {"item_id": 42}
```

### Q307: What are query parameters in FastAPI?
Query parameters are the key-value pairs after `?` in the URL:

```python
@app.get("/items")
def list_items(skip: int = 0, limit: int = 10):
    return {"skip": skip, "limit": limit}
# GET /items?skip=0&limit=5 → {"skip": 0, "limit": 5}
```

### Q308: What is the difference between path and query parameters?
- **Path**: Part of the URL path (`/items/42`). Required. Defined with `{}` in the route.
- **Query**: After `?` in the URL (`/items?limit=5`). Optional (can have defaults). Defined as function parameters without `{}`.

### Q309: What are request body parameters in FastAPI?
Use Pydantic models to define the request body:

```python
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float
    quantity: int = 0

@app.post("/items")
def create_item(item: Item):
    return item
```

### Q310: What is Pydantic?
Pydantic is a data validation library. It uses Python type hints to validate data and serialize it. FastAPI uses it for request/response validation.

```python
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int
    email: str = ""
```

### Q311: How does FastAPI use type hints?
FastAPI uses type hints for:
- **Path parameters**: `item_id: int` → auto-converts and validates
- **Query parameters**: `skip: int = 0` → validates with default
- **Request body**: `item: Item` → validates as Pydantic model
- **Response model**: `response_model=Item` → filters output

### Q312: What is `response_model` in FastAPI?
`response_model` defines the shape of the response. FastAPI filters the output to match the model:

```python
@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int):
    user = db.get(user_id)  # May have extra fields
    return user  # Only UserResponse fields are returned
```

### Q313: What are HTTP methods supported by FastAPI?
```python
@app.get("/items")       # GET - retrieve
@app.post("/items")      # POST - create
@app.put("/items/{id}")  # PUT - update (full)
@app.patch("/items/{id}")# PATCH - update (partial)
@app.delete("/items/{id}")# DELETE - remove
```

### Q314: What is the difference between `@app.get` and `@app.post`?
- `@app.get`: Handles GET requests. Used for retrieving data. No request body.
- `@app.post`: Handles POST requests. Used for creating data. Has request body.

### Q315: How do you handle multiple parameters (path, query, body) in one endpoint?
```python
@app.put("/items/{item_id}")
def update_item(item_id: int, q: str | None = None, item: Item = None):
    result = {"item_id": item_id}
    if q:
        result["q"] = q
    if item:
        result["item"] = item
    return result
```

### Q316: What is automatic documentation in FastAPI?
FastAPI auto-generates API docs at:
- `/docs` — Swagger UI (interactive)
- `/redoc` — ReDoc (read-only, cleaner)

No extra configuration needed.

### Q317: What is OpenAPI in FastAPI?
FastAPI generates an OpenAPI (Swagger) JSON schema at `/openapi.json`. This describes all endpoints, parameters, request/response models, and can be used to generate client SDKs.

### Q318: What is a Pydantic `BaseModel`?
`BaseModel` is the base class for all Pydantic models. It validates data against type hints and provides serialization:

```python
class User(BaseModel):
    name: str
    age: int

user = User(name="Alice", age=30)  # Validates
user.model_dump()  # {"name": "Alice", "age": 30} (Pydantic v2)
user.model_json_schema()  # JSON schema
```

### Q319: What is Pydantic v1 vs v2?
- **v1**: `user.dict()`, `user.json()`, `parse_obj()`, `parse_raw()`
- **v2**: `user.model_dump()`, `user.model_dump_json()`, `model_validate()`, `model_validate_json()`
- v2 is faster (Rust core), stricter validation, better error messages

### Q320: How do you add validation in Pydantic?
Use `Field` constraints or `Annotated` types:

```python
from pydantic import BaseModel, Field

class Item(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0, description="Must be positive")
    quantity: int = Field(ge=0, default=0)
```

### Q321: What is `Field` in Pydantic?
`Field` adds metadata and validation constraints to model fields:

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str = Field(..., min_length=2)  # ... means required
    email: str = Field(default=None, regex=r"^[\w.-]+@[\w.-]+$")
```

### Q322: What is `Optional` vs `default` in Pydantic?
- `name: str` — Required, must be a string
- `name: str = ""` — Optional with default
- `name: str | None` — Can be string or None (but required)
- `name: str | None = None` — Optional, defaults to None

### Q323: How do you nest Pydantic models?
```python
class Address(BaseModel):
    city: str
    country: str

class User(BaseModel):
    name: str
    address: Address  # Nested model

user = User(name="Alice", address={"city": "NYC", "country": "USA"})
```

### Q324: What is a Pydantic `validator`?
Validators run custom validation logic on fields:

```python
from pydantic import BaseModel, field_validator

class User(BaseModel):
    name: str
    email: str

    @field_validator("email")
    @classmethod
    def email_must_contain_at(cls, v):
        if "@" not in v:
            raise ValueError("Must contain @")
        return v
```

### Q325: What is `model_validator` in Pydantic v2?
Validates the entire model (before or after field validation):

```python
from pydantic import BaseModel, model_validator

class PasswordReset(BaseModel):
    password: str
    confirm: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm:
            raise ValueError("Passwords don't match")
        return self
```

### Q326: What is `@app.middleware` in FastAPI?
Middleware runs on every request before/after the route handler:

```python
@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time"] = str(time.time() - start)
    return response
```

### Q327: What is CORS in FastAPI?
CORS (Cross-Origin Resource Sharing) allows web browsers to make requests to your API from a different domain:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Or specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Q328: What is `Depends` in FastAPI?
`Depends` is FastAPI's dependency injection system. It injects the return value of a function into your endpoint:

```python
from fastapi import Depends

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/items")
def list_items(db = Depends(get_db)):
    return db.query(Item).all()
```

### Q329: What is dependency injection in FastAPI?
Dependency injection means a function's dependencies are automatically provided by the framework. You declare what you need with `Depends()`, and FastAPI calls the dependency function and passes its result.

### Q330: Can dependencies have dependencies?
Yes! Dependencies can themselves use `Depends`:

```python
def get_token(authorization: str = Header(...)):
    return authorization.split(" ")[1]

def get_current_user(token: str = Depends(get_token)):
    return decode_token(token)

@app.get("/me")
def read_me(user = Depends(get_current_user)):
    return user
```

### Q331: What are class-based dependencies in FastAPI?
You can use classes for dependencies with `__call__`:

```python
class VerifyRole:
    def __init__(self, role: str):
        self.role = role
    def __call__(self, user = Depends(get_current_user)):
        if user.role != self.role:
            raise HTTPException(403)
        return user

admin_required = VerifyRole("admin")

@app.get("/admin")
def admin_panel(user = Depends(admin_required)):
    return {"admin": user.name}
```

### Q332: What is `HTTPException` in FastAPI?
`HTTPException` raises an HTTP error with a status code and detail:

```python
from fastapi import HTTPException

@app.get("/items/{item_id}")
def get_item(item_id: int):
    item = db.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
```

### Q333: What are common HTTP status codes?
- `200` — OK (success)
- `201` — Created
- `204` — No Content
- `400` — Bad Request (client error)
- `401` — Unauthorized (not authenticated)
- `403` — Forbidden (authenticated but not allowed)
- `404` — Not Found
- `422` — Unprocessable Entity (validation error)
- `500` — Internal Server Error

### Q334: How do you set a custom status code?
```python
@app.post("/items", status_code=201)
def create_item(item: Item):
    return item
```

### Q335: What is `status` in FastAPI?
`fastapi.status` provides constants for HTTP status codes:

```python
from fastapi import status

@app.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(item: Item):
    return item
```

### Q336: What is `APIRouter` in FastAPI?
`APIRouter` lets you split routes into separate files/modules:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/items", tags=["items"])

@router.get("/")
def list_items():
    return []

# In main app:
app.include_router(router)
```

### Q337: What are `tags` in FastAPI?
Tags group endpoints in the auto-generated documentation:

```python
@app.get("/users", tags=["users"])
@app.get("/items", tags=["items"])
```

### Q338: What is `prefix` in APIRouter?
`prefix` adds a common path prefix to all routes in the router:

```python
router = APIRouter(prefix="/api/v1/items")

@router.get("/")  # → /api/v1/items/
@router.get("/{id}")  # → /api/v1/items/{id}
```

### Q339: How do you handle exceptions globally in FastAPI?
Use exception handlers:

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class ItemNotFound(Exception):
    pass

@app.exception_handler(ItemNotFound)
async def item_not_found_handler(request: Request, exc: ItemNotFound):
    return JSONResponse(
        status_code=404,
        content={"message": "Item not found"},
    )
```

### Q340: What is `RequestValidationError` in FastAPI?
Raised when request data fails Pydantic validation. You can add a custom handler:

```python
from fastapi.exceptions import RequestValidationError

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(status_code=422, content={"errors": exc.errors()})
```

### Q341: What is `BackgroundTasks` in FastAPI?
`BackgroundTasks` runs functions after the response is sent. Useful for emails, notifications, etc.:

```python
from fastapi import BackgroundTasks

def send_email(email: str, message: str):
    # Send email logic
    pass

@app.post("/register")
def register(user: User, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_email, user.email, "Welcome!")
    return {"status": "registered"}
```

### Q342: What is the difference between `BackgroundTasks` and Celery?
- `BackgroundTasks`: Simple, in-process, no external dependencies. Good for lightweight tasks.
- **Celery**: Distributed task queue. External broker (Redis/RabbitMQ). Good for heavy/long tasks.

### Q343: What are `Header` parameters in FastAPI?
Extract HTTP headers from the request:

```python
from fastapi import Header

@app.get("/items")
def read_items(user_agent: str | None = Header(None)):
    return {"User-Agent": user_agent}
```

### Q344: What are `Cookie` parameters in FastAPI?
Extract cookies from the request:

```python
from fastapi import Cookie

@app.get("/items")
def read_items(session_id: str | None = Cookie(None)):
    return {"session_id": session_id}
```

### Q345: What is `Form` data in FastAPI?
For form-encoded data (not JSON):

```python
from fastapi import Form

@app.post("/login")
def login(username: str = Form(), password: str = Form()):
    return {"username": username}
```

### Q346: What is `File` upload in FastAPI?
For file uploads:

```python
from fastapi import File, UploadFile

@app.post("/upload")
async def upload_file(file: UploadFile = File()):
    contents = await file.read()
    return {"filename": file.filename, "size": len(contents)}
```

### Q347: What is the difference between `File` and `UploadFile`?
- `File`: Returns bytes. Loads entire file into memory.
- `UploadFile`: Returns a file-like object with `filename`, `content_type`, `read()`, `write()`. Spools to disk for large files. Recommended.

### Q348: How do you serve static files in FastAPI?
```python
from fastapi.staticfiles import StaticFiles

app.mount("/static", StaticFiles(directory="static"), name="static")
# Serves files from /static/ directory
```

### Q349: What is `WebSocket` support in FastAPI?
FastAPI supports WebSocket connections:

```python
from fastapi import WebSocket

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    while True:
        data = await ws.receive_text()
        await ws.send_text(f"Echo: {data}")
```

### Q350: What is `JSONResponse` in FastAPI?
`JSONResponse` returns a custom JSON response:

```python
from fastapi.responses import JSONResponse

@app.get("/custom")
def custom_response():
    return JSONResponse(
        status_code=200,
        content={"message": "Hello"},
        headers={"X-Custom": "value"},
    )
```

### Q351: What are other response types in FastAPI?
- `JSONResponse` — JSON (default)
- `HTMLResponse` — HTML content
- `PlainTextResponse` — Plain text
- `RedirectResponse` — HTTP redirect
- `StreamingResponse` — Streaming data
- `FileResponse` — File download

### Q352: How do you return HTML in FastAPI?
```python
from fastapi.responses import HTMLResponse

@app.get("/", response_class=HTMLResponse)
def read_root():
    return "<h1>Hello World</h1>"
```

### Q353: How do you redirect in FastAPI?
```python
from fastapi.responses import RedirectResponse

@app.get("/old")
def old_route():
    return RedirectResponse(url="/new")
```

### Q354: How do you stream a response in FastAPI?
```python
from fastapi.responses import StreamingResponse

def generate():
    for i in range(10):
        yield f"Line {i}\n"

@app.get("/stream")
def stream():
    return StreamingResponse(generate(), media_type="text/plain")
```

### Q355: How do you return a file download in FastAPI?
```python
from fastapi.responses import FileResponse

@app.get("/download")
def download():
    return FileResponse("report.pdf", media_type="application/pdf", filename="report.pdf")
```

### Q356: What is `Request` object in FastAPI?
`Request` gives direct access to the raw HTTP request:

```python
from fastapi import Request

@app.get("/info")
def get_info(request: Request):
    return {
        "client": request.client.host,
        "method": request.method,
        "url": str(request.url),
        "headers": dict(request.headers),
    }
```

### Q357: What is `settings` / configuration management in FastAPI?
Typically use `pydantic-settings` for config:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "My API"
    database_url: str = "sqlite:///db.sqlite"
    debug: bool = False
    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
```

### Q358: What is `lifespan` in FastAPI?
`lifespan` manages startup and shutdown events:

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await db.connect()
    yield
    # Shutdown
    await db.disconnect()

app = FastAPI(lifespan=lifespan)
```

### Q359: What are `@app.on_event("startup")` and `@app.on_event("shutdown")`?
Older way to handle startup/shutdown (deprecated in favor of `lifespan`):

```python
@app.on_event("startup")
async def startup():
    await db.connect()

@app.on_event("shutdown")
async def shutdown():
    await db.disconnect()
```

### Q360: What is `Security` in FastAPI?
`Security` extends `Depends` with security scopes. Used with `OAuth2`, `HTTPBearer`, etc.:

```python
from fastapi import Security
from fastapi.security import HTTPBearer

security = HTTPBearer()

@app.get("/secure")
def secure_endpoint(credentials = Security(security)):
    return {"token": credentials.credentials}
```

### Q361: What is `OAuth2PasswordBearer` in FastAPI?
Implements OAuth2 password flow for authentication:

```python
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.get("/me")
def read_me(token: str = Depends(oauth2_scheme)):
    return validate_token(token)
```

### Q362: How do you implement JWT authentication in FastAPI?
```python
import jwt
from datetime import datetime, timedelta

SECRET = "mysecret"

def create_token(data: dict):
    payload = data.copy()
    payload["exp"] = datetime.utcnow() + timedelta(hours=1)
    return jwt.encode(payload, SECRET, algorithm="HS256")

def decode_token(token: str):
    return jwt.decode(token, SECRET, algorithms=["HS256"])
```

### Q363: What is `HTTPBearer` security in FastAPI?
Expects a Bearer token in the Authorization header:

```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.get("/protected")
def protected(credentials: HTTPAuthorizationCredentials = Security(security)):
    token = credentials.credentials  # The actual token
    return {"token": token}
```

### Q364: What is `APIKeyHeader` security?
Expects an API key in a specific header:

```python
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

@app.get("/protected")
def protected(api_key: str = Security(api_key_header)):
    if api_key != "secret":
        raise HTTPException(403)
    return {"status": "ok"}
```

### Q365: What is SQLAlchemy integration with FastAPI?
FastAPI works well with SQLAlchemy (async or sync):

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine("sqlite:///db.sqlite")
SessionLocal = sessionmaker(engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/items")
def list_items(db = Depends(get_db)):
    return db.query(Item).all()
```

### Q366: How do you use async SQLAlchemy with FastAPI?
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

engine = create_async_engine("postgresql+asyncpg://user:pass@localhost/db")

async def get_db():
    async with AsyncSession(engine) as session:
        yield session

@app.get("/items")
async def list_items(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Item))
    return result.scalars().all()
```

### Q367: What is the `async` vs `def` difference in FastAPI endpoints?
- `async def`: Runs in the event loop. Use for I/O-bound operations (async DB, HTTP calls).
- `def`: Runs in a thread pool. Use for CPU-bound or sync operations.

### Q368: When should you use `async def` vs `def` in FastAPI?
- Use `async def` when you `await` something (async DB, HTTPX, etc.)
- Use `def` when you call blocking code (sync DB, file I/O, CPU work)
- **Never** call blocking code in `async def` — it blocks the event loop

### Q369: What is `pytest` with FastAPI `TestClient`?
```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Hello": "World"}
```

### Q370: How do you test POST endpoints with TestClient?
```python
def test_create_item():
    response = client.post(
        "/items",
        json={"name": "Widget", "price": 9.99},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Widget"
```

### Q371: How do you test authentication with TestClient?
```python
def test_protected():
    response = client.get(
        "/me",
        headers={"Authorization": "Bearer mytoken"},
    )
    assert response.status_code == 200
```

### Q372: How do you override dependencies in tests?
```python
def get_db_test():
    # Return a test database session
    yield TestSession()

app.dependency_overrides[get_db] = get_db_test

def test_items():
    response = client.get("/items")
    assert response.status_code == 200

# Clean up
app.dependency_overrides.clear()
```

### Q373: What is `app.dependency_overrides`?
A dict that lets you replace any dependency with a mock for testing. Keys are the original functions, values are the replacements.

### Q374: How do you test file uploads with TestClient?
```python
def test_upload():
    response = client.post(
        "/upload",
        files={"file": ("test.txt", b"Hello World", "text/plain")},
    )
    assert response.status_code == 200
```

### Q375: What is `Response` object in FastAPI?
You can inject a `Response` to set status code, headers, cookies:

```python
from fastapi import Response

@app.get("/set-cookie")
def set_cookie(response: Response):
    response.set_cookie(key="session", value="abc123")
    return {"message": "Cookie set"}
```

### Q376: What is `status_code` parameter in route decorators?
Sets the default HTTP status code for the response:

```python
@app.post("/items", status_code=201)
@app.delete("/items/{id}", status_code=204)
```

### Q377: What is `responses` parameter in route decorators?
Documents additional response codes and models for OpenAPI:

```python
@app.get(
    "/items/{id}",
    response_model=Item,
    responses={
        404: {"model": NotFoundResponse, "description": "Item not found"},
    },
)
def get_item(item_id: int):
    ...
```

### Q378: What is `OpenAPI` customization in FastAPI?
```python
app = FastAPI(
    title="My API",
    description="A sample API",
    version="1.0.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)
```

### Q379: How do you disable docs in production?
```python
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
```

### Q380: What is `include_router` with dependencies?
You can apply dependencies to all routes in a router:

```python
app.include_router(
    admin_router,
    prefix="/admin",
    dependencies=[Depends(verify_admin)],
)
```

### Q381: What is `Depends` with `use_cache=True`?
By default, FastAPI caches dependency results within a single request. If the same dependency is used multiple times, it's only called once. `use_cache=False` disables this.

### Q382: What is `yield` dependency in FastAPI?
Dependencies can use `yield` for setup/teardown:

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### Q383: What is the difference between `yield` and `return` in dependencies?
- `return`: Provides the value, no cleanup
- `yield`: Provides the value AND runs cleanup code after the request

### Q384: What is `WebSocket` authentication in FastAPI?
```python
@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str = Query(...)):
    if not validate_token(token):
        await ws.close(code=1008)
        return
    await ws.accept()
    # Handle messages
```

### Q385: What is `StreamingResponse` vs `FileResponse`?
- `StreamingResponse`: Streams data from a generator/iterable. Good for dynamic content.
- `FileResponse`: Serves a file with proper headers (content-type, content-length). Good for downloads.

### Q386: What is `graceful shutdown` in FastAPI/Uvicorn?
When Uvicorn receives a shutdown signal (SIGTERM/SIGINT), it stops accepting new requests and waits for in-flight requests to complete. The `lifespan` shutdown handler runs after all requests are done.

### Q387: What is `workers` in Uvicorn?
`--workers N` runs multiple Uvicorn processes for handling more traffic. Typically set to `2 * CPU_cores + 1`:

```bash
uvicorn main:app --workers 4
```

### Q388: What is Gunicorn with Uvicorn workers?
In production, Gunicorn manages Uvicorn worker processes:

```bash
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Q389: What is `__init__.py` pattern for FastAPI projects?
```
app/
  __init__.py
  main.py          # FastAPI app instance
  routers/
    __init__.py
    users.py
    items.py
  models/
    __init__.py
    user.py
  schemas/
    __init__.py
    user.py
  database.py
  config.py
```

### Q390: What is the difference between `models` and `schemas` in FastAPI?
- **Models**: SQLAlchemy ORM models (database tables)
- **Schemas**: Pydantic models (request/response validation)
- They're separate concerns: DB representation vs API representation

### Q391: What is `from_attributes=True` in Pydantic v2?
Allows creating a Pydantic model from an ORM object's attributes:

```python
class UserResponse(BaseModel):
    name: str
    email: str
    model_config = ConfigDict(from_attributes=True)

# From SQLAlchemy model
user_orm = db.query(User).first()
user_response = UserResponse.model_validate(user_orm)
```

### Q392: What is `orm_mode` in Pydantic v1?
The v1 equivalent of `from_attributes=True`:

```python
class UserResponse(BaseModel):
    name: str
    email: str

    class Config:
        orm_mode = True
```

### Q393: What is `Body()` in FastAPI?
`Body()` explicitly marks a parameter as part of the request body:

```python
from fastapi import Body

@app.post("/items")
def create_item(item: Item = Body(...)):
    return item
```

### Q394: What is `Embed` in FastAPI body?
`Body(embed=True)` wraps the body in a key:

```python
@app.post("/items")
def create_item(item: Item = Body(embed=True)):
    return item
# Request body: {"item": {"name": "...", "price": ...}}
# Instead of: {"name": "...", "price": ...}
```

### Q395: What is `Query` parameters with validation?
```python
from fastapi import Query

@app.get("/items")
def list_items(
    q: str | None = Query(None, min_length=3, max_length=50),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    return {"q": q, "skip": skip, "limit": limit}
```

### Q396: What is `Path` parameters with validation?
```python
from fastapi import Path

@app.get("/items/{item_id}")
def get_item(item_id: int = Path(..., ge=1, le=1000)):
    return {"item_id": item_id}
```

### Q397: What is `Cookie` with validation?
```python
from fastapi import Cookie

@app.get("/items")
def read_items(session_id: str | None = Cookie(None, max_length=64)):
    return {"session_id": session_id}
```

### Q398: What is `Header` with validation?
```python
from fastapi import Header

@app.get("/items")
def read_items(
    x_token: str | None = Header(None, alias="X-Token"),
):
    return {"x_token": x_token}
```

### Q399: What is `response_model_exclude` and `response_model_include`?
Controls which fields are included/excluded in the response:

```python
@app.get("/users", response_model=User, response_model_exclude={"password"})
def list_users():
    ...
# Returns user without password field
```

### Q400: What are FastAPI best practices?
1. Use `APIRouter` to organize routes into modules
2. Use Pydantic schemas separate from SQLAlchemy models
3. Use `Depends` for database sessions, auth, and shared logic
4. Use `async def` only when you actually `await` something
5. Use `lifespan` for startup/shutdown logic
6. Use `TestClient` and `dependency_overrides` for testing
7. Use `pydantic-settings` for configuration management
8. Use `from_attributes=True` to convert ORM objects to response schemas
9. Set `response_model` to control what's returned
10. Use `--workers` in production for multiple processes
11. Use CORS middleware when serving frontend apps
12. Use `HTTPException` for expected errors, exception handlers for custom errors
13. Use `BackgroundTasks` for lightweight async work, Celery for heavy tasks
14. Disable docs in production (`docs_url=None`)
15. Use environment variables for secrets, never hardcode them

---

## Quick Reference Cheat Sheet

### Python
| Concept | Syntax |
|---------|--------|
| Function | `def func(args):` |
| Lambda | `lambda x: x * 2` |
| List comp | `[x for x in range(10)]` |
| Dict comp | `{k: v for k, v in items}` |
| Exception | `try / except / finally` |
| Class | `class Name: def __init__(self):` |
| Import | `from module import thing` |
| F-string | `f"Hello {name}"` |
| Virtual env | `python -m venv myenv` |
| Type hints | `def func(x: int) -> str:` |
| Dataclass | `@dataclass` |
| Async | `async def / await` |
| Decorator | `@decorator` |
| Generator | `yield` |
| Walrus | `x := value` |

### Docker
| Command | Purpose |
|---------|---------|
| `docker build -t name .` | Build image |
| `docker run -d -p 8080:80 name` | Run container |
| `docker ps` / `docker ps -a` | List containers |
| `docker images` | List images |
| `docker stop <id>` | Stop container |
| `docker rm <id>` | Remove container |
| `docker rmi <id>` | Remove image |
| `docker exec -it <id> bash` | Enter container |
| `docker logs -f <id>` | View logs |
| `docker-compose up -d` | Start multi-container |
| `docker-compose down` | Stop multi-container |
| `docker system prune` | Clean unused resources |
| `docker network create` | Create network |
| `docker volume create` | Create volume |
| `docker build --no-cache` | Build without cache |
| `docker save/load` | Export/import image |

### Pytest
| Command / Concept | Purpose |
|---------|---------|
| `pytest` | Run all tests |
| `pytest -v` | Verbose output |
| `pytest -s` | Show print output |
| `pytest -k "name"` | Run matching tests |
| `pytest -x` | Stop on first failure |
| `pytest --lf` | Run last failed only |
| `pytest --ff` | Failed tests first |
| `pytest -n 4` | Parallel (4 cores) |
| `pytest --cov=app` | Coverage report |
| `pytest --pdb` | Debug on failure |
| `@pytest.fixture` | Define fixture |
| `@pytest.mark.parametrize` | Data-driven tests |
| `pytest.raises(Error)` | Test exceptions |
| `conftest.py` | Shared fixtures |
| `tmp_path` | Temp directory fixture |
| `monkeypatch` | Mock/patch fixture |
| `capsys` / `capfd` | Capture output |
| `mocker` (pytest-mock) | Easy mocking |

### FastAPI
| Concept | Syntax |
|---------|--------|
| Create app | `app = FastAPI()` |
| GET route | `@app.get("/path")` |
| POST route | `@app.post("/path")` |
| Path param | `@app.get("/items/{id}")` + `id: int` |
| Query param | `def f(skip: int = 0)` |
| Body | `def f(item: Item)` (Pydantic model) |
| Response model | `@app.get("/", response_model=Item)` |
| Dependency | `Depends(get_db)` |
| Exception | `raise HTTPException(404, "msg")` |
| Router | `APIRouter(prefix="/api")` |
| Test | `TestClient(app)` |
| Run | `uvicorn main:app --reload` |
| Docs | `/docs` (Swagger) |
| Middleware | `@app.middleware("http")` |
| CORS | `CORSMiddleware` |
| Background | `BackgroundTasks` |
| WebSocket | `@app.websocket("/ws")` |
