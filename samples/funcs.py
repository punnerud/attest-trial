"""Twenty small functions for the trial."""


def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def sign(x):
    return (x > 0) - (x < 0)


def gcd(a, b):
    while b:
        a, b = b, a % b
    return abs(a)


def lcm(a, b):
    if a == 0 or b == 0:
        return 0
    return abs(a * b) // gcd(a, b)


def is_even(n):
    return n % 2 == 0


def digit_sum(n):
    n, s = abs(n), 0
    while n:
        s += n % 10
        n //= 10
    return s


def reverse_list(xs):
    out = []
    i = len(xs) - 1
    while i >= 0:
        out.append(xs[i])
        i -= 1
    return out


def count_true(xs):
    n = 0
    for x in xs:
        if x:
            n += 1
    return n


def first_or(xs, default):
    if len(xs) > 0:
        return xs[0]
    return default


def last_or(xs, default):
    if xs:
        return xs[len(xs) - 1]
    return default


def mean_floor(xs):
    if not xs:
        return 0
    return sum(xs) // len(xs)


def max_index(xs):
    best = 0
    for i in range(1, len(xs)):
        if xs[i] > xs[best]:
            best = i
    return best


def min_index(xs):
    best = 0
    for i in range(1, len(xs)):
        if xs[i] < xs[best]:
            best = i
    return best


def dot(xs, ys):
    n = min(len(xs), len(ys))
    s = 0
    for i in range(n):
        s += xs[i] * ys[i]
    return s


def prefix_sums(xs):
    out, s = [], 0
    for x in xs:
        s += x
        out.append(s)
    return out


def is_sorted(xs):
    for i in range(1, len(xs)):
        if xs[i - 1] > xs[i]:
            return False
    return True


def contains(xs, x):
    for y in xs:
        if y == x:
            return True
    return False


def index_of(xs, x):
    for i in range(len(xs)):
        if xs[i] == x:
            return i
    return -1


def repeat_text(s, n):
    out = ""
    for _ in range(max(n, 0)):
        out += s
    return out


def safe_div(a, b, default):
    if b == 0:
        return default
    return a // b
