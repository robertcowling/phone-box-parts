"""When the water stands where, and where the camera is, all taken from the voice (marks.json). Used by scene.py (the picture) and compose.py (the words)."""
import json, math, os
M = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "marks.json")))
FPS, DUR = 30, math.ceil((M["print"] + 1.2) * 10) / 10        # the phone box part; the print on its wall follows
FULL, TOP = 1.955, 3.71                                      # full to the ceiling; Seathwaite Farm's gauge
PLACES = [("London", .53, "london", "0.5 metres"), ("Manchester", .98, "manchester", "1 metre"), ("Keswick", 1.44, "keswick", "1.4 metres"), ("Seathwaite", TOP, "seath", "3.7 metres")]     # Environment Agency gauges, see gauges.json
def ez(u): u = min(max(u, 0), 1); return u * u * u * (u * (6 * u - 15) + 10)
def keyed(K, t):
    for (a, p), (b, q) in zip(K, K[1:]):
        if t <= b: return p + (q - p) * ez((t - a) / max(b - a, 1e-6)) if t > a else p
    return K[-1][1]
KEYS = [(0, .30), (M["london"] - .9, .36), (M["london"] + 1.0, .53), (M["manchester"] - .7, .53), (M["manchester"] + 1.0, .98), (M["keswick"] - .7, .98), (M["keswick"] + 1.9, 1.44), (M["seath"] + .6, 1.44), (M["fills"] + 1.5, FULL), (M["fills"] + 1.9, FULL), (M["metres"] + 1.2, TOP)]
def level(t): return keyed(KEYS, t)
def depth(t): return min(level(t), FULL)
d_, f_, s_, v_ = M["duck"], M["fills"], M["send"], M["seath"]
# each stop: time, way round (degrees), distance, camera height, height looked at, lens
SHOTS = [(0, 20.8, 9.3, 1.12, .74, 128), (.25, 20.8, 9.3, 1.12, .74, 128), (3.6, 20.4, 9.2, 1.30, 1.76, 77), (v_ - .1, 16, 8.9, 1.30, 1.76, 79), (f_ + .5, 27, 4.7, .34, 2.10, 31), (M["metres"] + 1.4, 23, 4.7, .30, 2.80, 29), (M["wettest"] + .7, 21, 4.9, .34, 2.82, 29), (d_ + .5, 12, 6.6, 4.35, 3.90, 158), (s_ - .5, 9, 6.6, 4.30, 3.90, 168), (s_ + 1.5, 13, 10.2, 1.9, 2.66, 57), (DUR, 14, 10.0, 1.9, 2.66, 57)]
def camera(t):
    a, r, z, look, lens = (keyed([(s[0], math.log(s[k]) if k == 5 else s[k]) for s in SHOTS], t) for k in range(1, 6)); a = math.radians(a); return (-r * math.sin(a), -r * math.cos(a), z), (.10 * min(1, max(0, (t - 3) / 3)), 0, look), math.exp(lens)
