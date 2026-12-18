#!/usr/bin/env python3
"""Batch-GCD Primorial, Brent Finish.

Factors batches of up to 128 integers below 2^62 into primes.

Method, in the order the constants were benchmarked:
1. Strip small factors with chunked primorial GCDs. The primes up to
   1000 are grouped into chunks whose product stays under 2^512, so
   one C-level gcd per chunk tells whether any prime in that chunk
   divides the number; only a hit chunk is trial-divided prime by
   prime. A remainder below 1000^2 is then certainly prime.
2. Deterministic Miller-Rabin. Below 3,215,031,751 the bases
   2, 3, 5, 7 decide; below 2,152,302,898,747 the bases 2, 3, 5, 7, 11
   decide; above that the seven bases 2, 325, 9375, 28178, 450775,
   9780504, 1795265022 decide every number below 2^64, which covers
   the whole input range and the strong pseudoprimes planted in it.
3. Exact integer square root splits prime squares instantly.
4. Pollard's rho with Brent's cycle search and a batched gcd every
   128 steps splits what is left; a batch gcd of n backtracks step
   by step to isolate the factor. Seeds are deterministic
   (polynomial x^2 + c, start 1 + c, c rising from 1 on failure or
   past a 2^22 cycle bound), so repeated runs write identical bytes.

Reads the single case file in /input and writes /output/<id>.out.
With no /input directory it reads stdin and prints, which is how the
brief's sample is tried locally.
"""

import math
import os
import sys

gcd = math.gcd
isqrt = math.isqrt

LIM = 1000


def _chunks():
    sieve = bytearray(b"\x01") * (LIM + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(LIM ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = b"\x00" * len(sieve[i * i::i])
    chunks = []
    cur = []
    prod = 1
    for p in range(2, LIM + 1):
        if not sieve[p]:
            continue
        if cur and prod.bit_length() + p.bit_length() > 512:
            chunks.append((prod, cur))
            cur = []
            prod = 1
        cur.append(p)
        prod *= p
    if cur:
        chunks.append((prod, cur))
    return chunks


CHUNKS = _chunks()
BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)


def is_prime(n):
    # Only called on a remainder whose prime factors all exceed LIM
    # (or on a split part of one), so below LIM^2 it cannot be a
    # product of two such factors.
    if n < LIM * LIM:
        return True
    d = n - 1
    s = (d & -d).bit_length() - 1
    d >>= s
    if n < 3215031751:
        bases = (2, 3, 5, 7)
    elif n < 2152302898747:
        bases = (2, 3, 5, 7, 11)
    else:
        bases = BASES
    for a in bases:
        a %= n
        if a == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def brent(n):
    if n % 2 == 0:
        return 2
    c = 1
    while True:
        y = 1 + c
        r = 1
        q = 1
        g = 1
        while g == 1 and r <= 1 << 22:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                lim = 128 if 128 < r - k else r - k
                for _ in range(lim):
                    y = (y * y + c) % n
                    q *= x - y
                    if q.bit_length() > 512:
                        q %= n
                q %= n
                g = gcd(q, n)
                k += 128
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(x - ys, n)
        if 1 < g < n:
            return g
        c += 1


def factor(n):
    out = []
    for prod, ps in CHUNKS:
        if n == 1:
            break
        if gcd(n, prod) > 1:
            for p in ps:
                if p * p > n:
                    break
                while n % p == 0:
                    out.append(p)
                    n //= p
                if n == 1:
                    break
    stack = [n] if n > 1 else []
    while stack:
        n = stack.pop()
        if n == 1:
            continue
        if is_prime(n):
            out.append(n)
            continue
        r = isqrt(n)
        if r * r == n:
            stack.append(r)
            stack.append(r)
            continue
        d = brent(n)
        stack.append(d)
        stack.append(n // d)
    out.sort()
    return out


def solve(data):
    nums = list(map(int, data.split()))
    count = nums[0]
    cache = {}
    lines = []
    for x in nums[1:1 + count]:
        got = cache.get(x)
        if got is None:
            got = " ".join(map(str, factor(x)))
            cache[x] = got
        lines.append(got)
    return "\n".join(lines) + "\n"


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join("/input", name), "rb") as fh:
            data = fh.read()
        stem = name[:-3] if name.endswith(".in") else name
        with open(os.path.join("/output", stem + ".out"), "w") as fh:
            fh.write(solve(data))
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
