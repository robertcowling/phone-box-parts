"""When the water stands where, and where the camera is. Used by scene.py (the picture) and compose.py (the words)."""
import math
FPS, DUR = 30, 24.0
PLACES = [("Southend", 621, 2.8, 4.9), ("London", 683, 5.3, 7.3), ("Manchester", 1045, 8.6, 10.7), ("Glasgow", 1220, 11.5, 13.5), ("Cardiff", 1306, 14.0, 16.0), ("Fort William", 2066, 18.4, 21.2)]   # ERA5 totals, 1 Jan to 22 Dec 2026; arrives, leaves
FULL = 1.955                 # the box is full to its ceiling here
KEYS = [(0, .30)] + [(t, min(mm / 1000, FULL)) for _, mm, a, b in PLACES for t in (a, b)] + [(DUR, FULL)]
def ez(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def depth(t):
    for (a, p), (b, q) in zip(KEYS, KEYS[1:]):
        if t <= b: return p + (q - p) * ez((t - a) / (b - a))
    return KEYS[-1][1]
def camera(t):               # place, what it looks at, lens: starts close on the duck, draws back, then drifts
    u = ez(t / 3.4); a = math.radians(20.8 - 3.5 * t / DUR); r = 9.3 - .35 * t / DUR
    return (-r * math.sin(a), -r * math.cos(a), 1.12 + .18 * u), (.03, 0, .74 + .90 * u), 128 - 51 * u
