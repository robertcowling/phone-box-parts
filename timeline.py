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
d_ = M["duck"]; f_ = M["fills"]; s_ = M["send"]
LENS = [(0, 128), (.25, 128), (3.6, 77), (f_ + 1.5, 77), (M["metres"] + 1.0, 53), (d_ - 1.0, 53), (d_ + .9, 200), (s_ - .5, 206), (s_ + 1.3, 74), (DUR, 72)]
LOOK = [(0, .74), (.25, .74), (3.6, 1.76), (f_ + 1.5, 1.76), (M["metres"] + 1.0, 2.74), (d_ - 1.0, 2.74), (d_ + .9, 2.06), (s_ - .5, 2.06), (s_ + 1.3, 1.78), (DUR, 1.78)]
def camera(t):
    a = math.radians(20.8 - 7 * t / DUR); r = 9.3 - .35 * t / DUR; return (-r * math.sin(a), -r * math.cos(a), 1.12 + .18 * ez(t / 3.6)), (.03, 0, keyed(LOOK, t)), math.exp(keyed([(k, math.log(v)) for k, v in LENS], t))
