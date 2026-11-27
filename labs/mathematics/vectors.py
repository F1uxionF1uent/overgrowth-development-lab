"""Small explicit vector operations with dimension checks."""
from math import sqrt

def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))

def sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))

def scale(a, value):
    return tuple(x * value for x in a)

def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))

def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)

def length(a):
    return sqrt(dot(a, a))

def unit(a):
    n = length(a)
    if not n:
        raise ValueError("zero vector has no direction")
    return scale(a, 1/n)
