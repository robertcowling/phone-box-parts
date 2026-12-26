"""When the water stands where, and where the camera is, all taken from the voice (marks.json). Used by scene.py (the picture), compose.py (the words) and sound.py."""
import json, math, os
M = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "marks.json"))); IN = .0254
FPS, DUR = 30, math.ceil((M["print"] + 1.2) * 10) / 10        # the phone booth part; the print on its wall follows
FULL = 1.80; TOP = 354.7 * IN                                 # full to the ceiling; Mount Waialeale, mean of the 27 full years from 1996 to 2025 (USGS gauge, work/waia.py)
PHX, SEA, NYC, MIA = 7.22 * IN, 39.34 * IN, 49.52 * IN, 67.41 * IN      # a typical year: NOAA normals 1991 to 2020 (work/typical.py)
def clip(u): return min(max(u, 0), 1)
def ez(u): u = clip(u); return u * u * u * (u * (6 * u - 15) + 10)
def keyed(K, t):
    for (a, p), (b, q) in zip(K, K[1:]):
        if t <= b: return p + (q - p) * ez((t - a) / max(b - a, 1e-6)) if t > a else p
    return K[-1][1]
KEYS = [(0, .05), (M["phoenix"] - .8, .05), (M["phoenix"] + 1.0, PHX), (M["seattle"] - .6, PHX), (M["seattle"] + 1.4, SEA), (M["newyork"] - .6, SEA), (M["newyork"] + 1.2, NYC), (M["five"] - .05, NYC), (M["five"] + .55, MIA + .07), (M["five"] + 1.0, MIA - .03), (M["five"] + 1.5, MIA), (M["hawaii"] + 1.2, MIA), (M["fills"] + 1.4, FULL), (M["fills"] + 1.7, FULL), (M["feet"] + 1.0, TOP)]
def level(t): return keyed(KEYS, t)
def depth(t): return min(level(t), FULL)
h_, f_, e_, w_, d_, s_ = M["hawaii"], M["fills"], M["feet"], M["wettest"], M["duck"], M["send"]
# each stop: time, way round (degrees), distance, camera height, height looked at, lens, sideways, how much is sharp
SHOTS = [(0, 20.5, 9.3, 1.10, .62, 142, .02, 1.9), (.25, 20.5, 9.3, 1.10, .62, 142, .02, 1.9), (3.4, 20.5, 9.3, 1.25, 1.75, 68, .12, 1.9), (M["miami"] - .3, 18.5, 9.2, 1.25, 1.75, 68, .12, 1.9), (M["five"] - .1, 18, 9.2, 1.25, 1.78, 71, .12, 1.9), (M["five"] + .6, 17.5, 9.2, 1.25, 1.98, 77, .12, 1.9), (h_ - .2, 16.5, 9.0, 1.25, 1.98, 77, .12, 1.9), (h_ + .9, 16, 9.0, 1.25, 1.80, 68, .12, 1.9), (f_ + 1.6, 26, 5.6, .42, 2.25, 31, .10, 2.4), (e_ + 1.1, 24, 17, .50, 5.25, 37, .12, 4), (w_ + .3, 22, 17.4, .50, 5.25, 37, .12, 4), (d_ + .4, 14, 6.4, TOP + .83, TOP + .43, 84, .24, 1.5), (M["duck_end"] + .95, 11, 6.4, TOP + .80, TOP + .43, 90, .24, 1.5), (s_ + 1.5, 17, 21, 2.2, 5.3, 41, .12, 4), (DUR, 18, 21, 2.2, 5.3, 41, .12, 4)]
def stop(k, t): return keyed([(s[0], s[k]) for s in SHOTS], t)
def camera(t):
    a, z, look, side = math.radians(stop(1, t)), stop(3, t), stop(4, t), stop(6, t); r, lens = (math.exp(keyed([(s[0], math.log(s[k])) for s in SHOTS], t)) for k in (2, 5)); return (-r * math.sin(a), -r * math.cos(a), z), (side, 0, look), lens
def sharp(t): return stop(7, t)
