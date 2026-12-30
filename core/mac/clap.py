"""Two claps, 0.15 to 0.8 seconds apart, and nothing else around them. Pure Python on 16 kHz mono 16-bit sound; keeps 10 ms loudness numbers, never the sound itself.

A clap jumps out of the room's own noise within 30 ms, is gone again within 0.16 s, and hisses (most of it above 1 kHz) without being a click (keys, mouse).
Speech and music last longer or come in rows; a door and a knock are low; typing and applause are more than two. How well that works: docs/os/MAC.md"""
import array, collections, math, operator, sys

RATE, STEP = 16000, 160                                     # one number per 10 ms
RISE, FALL, LONG = 16, 12, 16                               # dB above the room, dB down again, within so many steps
LOUD, LOW, HIGH = -36, .18, 1.6                             # dB of full scale; hiss = energy of the differences / energy (0.18 is about 1.1 kHz, 1.6 about 5.6 kHz)
ECHO, TONE, JUMP = 14, .6, 16                               # steps in which the wall may answer; how much of it repeats itself (a voice, a bell); dB above the 30 ms before
GAP, QUIET = (15, 80), 80                                   # steps between the two claps; steps without any other sound before and after
def db(e): return 10 * math.log10(e + 1e-10)


class Ears:
    def __init__(self): self.rest, self.last, self.n, self.room, self.back, self.now, self.seen = b"", 0, 0, collections.deque(maxlen=100), collections.deque([0] * 3, 3), None, collections.deque(maxlen=3)

    def feed(self, sound):
        """bytes in, True when two claps have just been heard"""
        sound = self.rest + sound; cut = len(sound) - len(sound) % (2 * STEP); self.rest = sound[cut:]; hit = False
        a = array.array("h", sound[:cut])
        if sys.byteorder == "big": a.byteswap()
        for i in range(0, len(a), STEP): hit |= self.step(a[i:i + STEP])
        return hit

    def step(self, x):
        """one 10 ms piece. Loudness is taken from the differences between samples: that alone turns rumble, thumps and most of a voice down"""
        d = [b - a for a, b in zip([self.last, *x], x)]; self.last = x[-1]; h = sum(map(operator.mul, d, d)) / STEP / 2**30; v = db(h); self.n += 1; room = sorted(self.room)[len(self.room) // 2] if len(self.room) == 100 else 0
        if s := self.now:
            k = self.n - s["at"]
            if k < 3: s["top"] = max(s["top"], v); s["e"] += sum(map(operator.mul, x, x)) / STEP / 2**30; s["h"] += h; s["d"] += d
            else: s["late"] = max(s["late"], v - s["top"])
            if k >= 2 and v < s["top"] - FALL or k > LONG: self.now = None; s["long"] = k; self.end(s)
        elif v > max(-42, room + RISE) and v > min(self.back) + 10: self.now = {"at": self.n, "top": v, "e": sum(map(operator.mul, x, x)) / STEP / 2**30, "h": h, "d": d, "late": -99, "was": max(self.back)}
        self.back.append(v); self.room.append(v); return self.two()

    def end(self, s):
        if self.seen and s["at"] - self.seen[-1]["at"] <= ECHO and s["top"] < self.seen[-1]["top"] - 3: return              # the wall's answer to the clap before
        d = s.pop("d"); s["hiss"] = s.pop("h") / (s.pop("e") + 1e-12); own = sum(map(operator.mul, d, d)) + 1; s["tone"] = max(sum(map(operator.mul, d, d[k:])) / own * len(d) / (len(d) - k) for k in range(16, 200)); self.seen.append(s)

    def two(self):
        """the last two sounds were claps, alike, alone, and it has been quiet since"""
        if self.now or len(self.seen) < 2: return False
        *old, a, b = self.seen
        if self.n - b["at"] != QUIET or not GAP[0] <= b["at"] - a["at"] <= GAP[1] or (old and a["at"] - old[0]["at"] < QUIET): return False
        return all(s["long"] <= LONG and LOW <= s["hiss"] <= HIGH and s["tone"] <= TONE and s["late"] <= 4 and s["top"] > LOUD and s["top"] - s["was"] >= JUMP for s in (a, b)) and abs(a["top"] - b["top"]) <= 12 and max(a["hiss"], b["hiss"]) <= 2.5 * min(a["hiss"], b["hiss"])
