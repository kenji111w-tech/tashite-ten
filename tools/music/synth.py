# KYUPPO WORKS 音楽シンセ（オリジナル曲をオフラインで作る・numpy だけ・モノラル）
# すべての音はここで合成する（サンプル音源・既存曲の素材は使わない）。
import numpy as np
from scipy import signal

SR = 44100
RNG = np.random.default_rng(12345)

NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def midi(name):
    """'C4' 'F#3' 'Bb5' -> MIDI 番号"""
    if isinstance(name, (int, float)):
        return name
    n = NOTE[name[0]]
    i = 1
    while i < len(name) and name[i] in '#b':
        n += 1 if name[i] == '#' else -1
        i += 1
    return n + 12 * (int(name[i:]) + 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def seq(text):
    """'A4/1.5 D5/.5 r/1' -> [(beat, dur, midi or None)]"""
    out, t = [], 0.0
    for tok in text.split():
        p, d = tok.split('/')
        d = float(d)
        out.append((t, d, None if p == 'r' else midi(p)))
        t += d
    return out, t


# ---------- 帯域制限ウェーブテーブル（エイリアスを出さない） ----------
TBL = 2048


def _mk_tables(kind):
    tabs = []
    ph = np.arange(TBL) / TBL
    for octv in range(11):
        top = 27.5 * 2 ** octv * 1.5  # この表を使う最高の基本周波数（目安）
        nh = max(1, int((SR / 2 * 0.9) / top))
        nh = min(nh, 300)
        w = np.zeros(TBL)
        for k in range(1, nh + 1):
            if kind == 'saw':
                w += np.sin(2 * np.pi * k * ph) / k
            elif kind == 'square':
                if k % 2:
                    w += np.sin(2 * np.pi * k * ph) / k
            elif kind == 'tri':
                if k % 2:
                    w += ((-1) ** ((k - 1) // 2)) * np.sin(2 * np.pi * k * ph) / (k * k)
        w /= np.max(np.abs(w))
        tabs.append(np.append(w, w[0]))
    return tabs


TABLES = {k: _mk_tables(k) for k in ('saw', 'square', 'tri')}


def osc(kind, f, n, phase0=None, fm=None):
    """f：基本周波数（定数）、fm：周波数の倍率の配列（ビブラート・ピッチの曲がり）"""
    if phase0 is None:
        phase0 = RNG.random()
    if kind == 'sine':
        inc = np.full(n, f / SR) if fm is None else f * fm / SR
        return np.sin(2 * np.pi * (phase0 + np.cumsum(inc)))
    octv = int(np.clip(np.log2(max(f, 27.5) / 27.5 / 1.5) + 1, 0, 10))
    tab = TABLES[kind][octv]
    inc = np.full(n, f / SR) if fm is None else f * fm / SR
    ph = (phase0 + np.cumsum(inc)) % 1.0
    x = ph * TBL
    i = x.astype(np.int64)
    fr = x - i
    return tab[i] * (1 - fr) + tab[i + 1] * fr


def adsr(n, a, d, s, r, hold):
    """hold：鍵を押している長さ（秒）。全体 n サンプル"""
    t = np.arange(n) / SR
    e = np.empty(n)
    a = max(a, 0.001)
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-3)))
    rel_start = hold
    lvl = np.interp(rel_start, t, e) if n else 0
    e = np.where(t >= rel_start, lvl * np.exp(-(t - rel_start) / max(r, 1e-3)), e)
    return e


def lp(x, fc, order=2):
    fc = min(fc, SR * 0.45)
    b, a = signal.butter(order, fc / (SR / 2), 'low')
    return signal.lfilter(b, a, x)


def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), 'high')
    return signal.lfilter(b, a, x)


def bp(x, f1, f2, order=2):
    b, a = signal.butter(order, [f1 / (SR / 2), min(f2, SR * 0.45) / (SR / 2)], 'band')
    return signal.lfilter(b, a, x)


def vib(n, rate=5.2, depth=0.004, delay=0.25):
    t = np.arange(n) / SR
    ramp = np.clip((t - delay) / 0.4, 0, 1)
    return 1 + depth * ramp * np.sin(2 * np.pi * rate * t + RNG.random() * 6)


# ---------- 楽器（1音を作って返す） ----------
def inst_strings(f, dur, vel, bright=0.5, att=0.12, rel=0.35):
    n = int((dur + rel * 4) * SR)
    x = np.zeros(n)
    for dt in (-0.006, -0.002, 0.003, 0.007):
        x += osc('saw', f * (1 + dt), n, fm=vib(n, 5.0 + RNG.random(), 0.0025, 0.2))
    x = lp(x, f * (2.5 + 5 * bright) + 600, 2)
    x = lp(x, 6000, 1)
    return x * adsr(n, att, 0.3, 0.85, rel, dur) * vel * 0.25


def inst_stacc(f, dur, vel, bright=0.6):
    """スタッカートの弦（16分のきざみ）"""
    n = int((dur + 0.15) * SR)
    x = osc('saw', f * 0.997, n) + osc('saw', f * 1.004, n)
    x = lp(x, f * 4 + 1500 * bright, 2)
    e = adsr(n, 0.008, 0.08, 0.35, 0.05, dur * 0.7)
    return x * e * vel * 0.35


def inst_pizz(f, dur, vel):
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 10):
        if f * k > 9000:
            break
        x += np.sin(2 * np.pi * f * k * t + RNG.random()) * np.exp(-t * (6 + 3.2 * k)) / k ** 1.1
    x *= np.minimum(1, t / 0.003)
    return x * vel * 0.55


def inst_harp(f, dur, vel):
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 9):
        if f * k > 10000:
            break
        x += np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.6 + 1.3 * k)) / k ** 1.6
    x *= np.minimum(1, t / 0.002)
    return x * vel * 0.5


def inst_brass(f, dur, vel, bright=0.6, att=0.05):
    rel = 0.18
    n = int((dur + rel * 4) * SR)
    t = np.arange(n) / SR
    fm = vib(n, 5.3, 0.0035, 0.35) * (1 - 0.012 * np.exp(-t / 0.03))  # 立ち上がりで少し下から
    x = sum(osc('saw', f * (1 + d), n, fm=fm) for d in (-0.004, 0.0, 0.004))
    dark = lp(x, f * 2.0 + 300, 2)
    brt = lp(x, f * (4 + 6 * bright) + 1200, 2)
    env = adsr(n, att, 0.25, 0.8, rel, dur)
    bl = np.clip(0.35 + 0.65 * np.exp(-t / 0.18) * vel + 0.3 * bright, 0, 1)  # 吹きはじめは明るい
    y = dark * (1 - bl) + brt * bl
    return y * env * vel * 0.22


def inst_lowbrass(f, dur, vel):
    return inst_brass(f, dur, vel, bright=0.25, att=0.03) * 1.2


def inst_reed(f, dur, vel, kind='oboe'):
    rel = 0.12
    n = int((dur + rel * 4) * SR)
    fm = vib(n, 5.0, 0.005 if kind == 'oboe' else 0.006, 0.2)
    if kind == 'oboe':
        x = osc('square', f, n, fm=fm) * 0.5 + osc('saw', f, n, fm=fm) * 0.5
        x = bp(x, f * 0.9, 3800)
    else:  # flute
        x = osc('sine', f, n, fm=fm) + 0.18 * osc('sine', 2 * f, n, fm=fm) + 0.06 * osc('sine', 3 * f, n, fm=fm)
        br = bp(RNG.standard_normal(n), f * 1.5, min(f * 4, 12000)) * 0.05
        x = x + br
    return x * adsr(n, 0.05, 0.2, 0.85, rel, dur) * vel * 0.3


def inst_whistle(f, dur, vel):
    rel = 0.08
    n = int((dur + rel * 4) * SR)
    t = np.arange(n) / SR
    fm = vib(n, 5.8, 0.008, 0.12) * (1 + 0.03 * np.exp(-t / 0.025))
    x = osc('sine', f, n, fm=fm) + 0.08 * osc('sine', 2 * f, n, fm=fm)
    return x * adsr(n, 0.02, 0.1, 0.85, rel, dur) * vel * 0.28


def inst_choir(f, dur, vel):
    rel = 0.5
    n = int((dur + rel * 4) * SR)
    x = sum(osc('saw', f * (1 + d), n, fm=vib(n, 4.6 + RNG.random(), 0.005, 0.1)) for d in (-0.007, 0, 0.006))
    y = bp(x, 600, 900) * 1.0 + bp(x, 1000, 1300) * 0.6 + bp(x, 2400, 2900) * 0.25 + lp(x, 400) * 0.3
    return y * adsr(n, 0.35, 0.4, 0.9, rel, dur) * vel * 0.35


def inst_pad(f, dur, vel):
    rel = 0.8
    n = int((dur + rel * 4) * SR)
    x = sum(osc('tri', f * (1 + d), n) for d in (-0.005, 0.0, 0.005))
    x = lp(x, 2200)
    return x * adsr(n, 0.6, 0.5, 0.9, rel, dur) * vel * 0.18


def inst_bass(f, dur, vel, bright=0.3):
    rel = 0.06
    n = int((dur + rel * 5) * SR)
    t = np.arange(n) / SR
    x = osc('saw', f, n)
    cut = f * (2 + 8 * bright * np.exp(0)) + 150
    x = lp(x, cut, 2) * 0.8 + osc('sine', f, n) * 0.6
    return x * adsr(n, 0.004, 0.25, 0.7, rel, dur) * vel * 0.45


def inst_pickbass(f, dur, vel):
    n = int((dur + 0.4) * SR)
    t = np.arange(n) / SR
    x = osc('sine', f, n) + 0.35 * osc('tri', 2 * f, n) * np.exp(-t * 8)
    e = np.minimum(1, t / 0.004) * np.exp(-t * 2.2) * np.where(t > dur, np.exp(-(t - dur) * 25), 1)
    return x * e * vel * 0.6


def inst_marimba(f, dur, vel):
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 5)
         + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22)
         + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 45))
    x *= np.minimum(1, t / 0.002)
    return x * vel * 0.5


def inst_glock(f, dur, vel):
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 2.5)
         + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)
         + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 11))
    x *= np.minimum(1, t / 0.001)
    return x * vel * 0.28


def inst_celesta(f, dur, vel):
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 3)
         + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 9)
         + 0.1 * np.sin(2 * np.pi * f * 7.1 * t) * np.exp(-t * 18))
    x *= np.minimum(1, t / 0.002)
    return x * vel * 0.3


def inst_ep(f, dur, vel):
    """エレピ（FM）"""
    rel = 0.3
    n = int((dur + rel * 4) * SR)
    t = np.arange(n) / SR
    idx = (0.8 + 1.6 * vel) * np.exp(-t * 3.5) + 0.15
    mod = np.sin(2 * np.pi * f * t)
    x = np.sin(2 * np.pi * f * t + idx * mod)
    tine = 0.12 * np.sin(2 * np.pi * f * 7.0 * t) * np.exp(-t * 30)
    e = np.minimum(1, t / 0.003) * np.exp(-t * 0.9) * np.where(t > dur, np.exp(-(t - dur) / rel), 1)
    trem = 1 + 0.08 * np.sin(2 * np.pi * 4.2 * t)
    return (x + tine) * e * trem * vel * 0.3


def inst_pluck(f, dur, vel):
    """ウクレレ風"""
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 12):
        if f * k > 9000:
            break
        amp = np.sin(np.pi * k * 0.22) / k
        x += amp * np.sin(2 * np.pi * f * k * t + RNG.random()) * np.exp(-t * (4 + 2.5 * k))
    x *= np.minimum(1, t / 0.002)
    x *= np.where(t > dur, np.exp(-(t - dur) * 18), 1)
    return x * vel * 0.5


def inst_mallet(f, dur, vel):
    """やわらかいマレット（集中の曲のアルペジオ）"""
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.6) + 0.18 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 12)
    x *= np.minimum(1, t / 0.006)
    return x * vel * 0.32


INSTS = {k[5:]: v for k, v in globals().items() if k.startswith('inst_')}


# ---------- 打楽器 ----------
def _noise(n):
    return RNG.standard_normal(n)


def drum(kind, vel=1.0):
    if kind == 'kick':
        n = int(0.45 * SR); t = np.arange(n) / SR
        f = 48 + 110 * np.exp(-t / 0.035)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)
        x += lp(_noise(n), 3000) * np.exp(-t / 0.006) * 0.3
        return x * vel * 0.9
    if kind == 'softkick':
        n = int(0.35 * SR); t = np.arange(n) / SR
        f = 50 + 60 * np.exp(-t / 0.03)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12) * vel * 0.7
    if kind == 'snare':
        n = int(0.35 * SR); t = np.arange(n) / SR
        x = bp(_noise(n), 1500, 9000) * np.exp(-t / 0.07) * 0.6
        x += np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.5
        return x * vel * 0.7
    if kind == 'orchsnare':
        n = int(0.3 * SR); t = np.arange(n) / SR
        x = bp(_noise(n), 2500, 10000) * np.exp(-t / 0.05) * 0.6 + np.sin(2 * np.pi * 230 * t) * np.exp(-t / 0.03) * 0.3
        return x * vel * 0.55
    if kind == 'hat':
        n = int(0.08 * SR); t = np.arange(n) / SR
        return hp(_noise(n), 7000) * np.exp(-t / 0.018) * vel * 0.3
    if kind == 'ohat':
        n = int(0.4 * SR); t = np.arange(n) / SR
        return hp(_noise(n), 6500) * np.exp(-t / 0.12) * vel * 0.22
    if kind == 'shaker':
        n = int(0.09 * SR); t = np.arange(n) / SR
        e = np.minimum(1, t / 0.015) * np.exp(-t / 0.025)
        return bp(_noise(n), 4000, 11000) * e * vel * 0.25
    if kind == 'clap':
        n = int(0.3 * SR); t = np.arange(n) / SR
        e = np.zeros(n)
        for d in (0, 0.011, 0.022):
            e += (t >= d) * np.exp(-np.maximum(t - d, 0) / 0.006)
        e += (t >= 0.03) * np.exp(-np.maximum(t - 0.03, 0) / 0.08) * 0.7
        return bp(_noise(n), 900, 4000) * e * vel * 0.45
    if kind == 'crash':
        n = int(2.6 * SR); t = np.arange(n) / SR
        x = hp(_noise(n), 4000) * np.exp(-t / 0.7) + bp(_noise(n), 2500, 6000) * np.exp(-t / 0.25) * 0.5
        return x * vel * 0.3
    if kind in ('timp', 'timpC', 'timpG'):
        f0 = {'timp': 65.4, 'timpC': 65.4, 'timpG': 98.0}[kind]
        n = int(1.8 * SR); t = np.arange(n) / SR
        f = f0 * (1 + 0.08 * np.exp(-t / 0.04))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.6)
        x += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * np.exp(-t / 0.35)
        x += lp(_noise(n), 700) * np.exp(-t / 0.03) * 0.6
        return x * vel * 0.8
    if kind == 'taiko':
        n = int(1.0 * SR); t = np.arange(n) / SR
        f = 70 + 50 * np.exp(-t / 0.02)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22)
        x += lp(_noise(n), 1200) * np.exp(-t / 0.02) * 0.7
        return x * vel * 0.9
    if kind == 'tom':
        n = int(0.6 * SR); t = np.arange(n) / SR
        f = 110 + 40 * np.exp(-t / 0.03)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18) + lp(_noise(n), 1500) * np.exp(-t / 0.01) * 0.3
        return x * vel * 0.6
    if kind == 'frame':  # フレームドラム（やわらかい）
        n = int(0.6 * SR); t = np.arange(n) / SR
        f = 95 + 30 * np.exp(-t / 0.02)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2) + bp(_noise(n), 300, 2500) * np.exp(-t / 0.015) * 0.35
        return x * vel * 0.55
    if kind == 'rim':
        n = int(0.1 * SR); t = np.arange(n) / SR
        x = bp(_noise(n), 1500, 6000) * np.exp(-t / 0.008) + np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.012) * 0.5
        return x * vel * 0.3
    if kind == 'bubble':
        n = int(0.12 * SR); t = np.arange(n) / SR
        f = 500 + 1600 * (t / 0.12) ** 1.5
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.12) * vel * 0.3
    if kind == 'tick':
        n = int(0.03 * SR); t = np.arange(n) / SR
        return hp(_noise(n), 5000) * np.exp(-t / 0.006) * vel * 0.25
    raise KeyError(kind)


# ---------- 曲（トラック）の組み立て ----------
class Song:
    def __init__(self, bpm, beats_total, tail=3.5):
        self.bpm = bpm
        self.spb = 60.0 / bpm
        self.length = beats_total * self.spb
        self.n = int(round(self.length * SR))
        self.buses = {}
        self.tail = int(tail * SR)

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = np.zeros(self.n + self.tail + SR * 3)
        return self.buses[name]

    def add(self, busname, beat, x, gain=1.0):
        b = self.bus(busname)
        i = int(round(beat * self.spb * SR))
        if i < 0:
            x = x[-i:]; i = 0
        m = min(len(x), len(b) - i)
        if m > 0:
            b[i:i + m] += x[:m] * gain

    def note(self, busname, inst, beat, dur_beats, m, vel=0.8, **kw):
        f = hz(midi(m))
        x = INSTS[inst](f, dur_beats * self.spb, vel, **kw)
        self.add(busname, beat, x)

    def line(self, busname, inst, beat0, text, vel=0.8, transpose=0, legato=1.0, **kw):
        notes, total = seq(text)
        for b, d, m in notes:
            if m is None:
                continue
            self.note(busname, inst, beat0 + b, d * legato, m + transpose, vel, **kw)
        return total

    def hit(self, busname, kind, beat, vel=1.0):
        self.add(busname, beat, drum(kind, vel))

    def mix(self, gains, reverb_sends, rev_time=2.2, rev_gain=0.35, wrap_at=0.0, predelay=0.02):
        L = len(next(iter(self.buses.values())))
        dry = np.zeros(L)
        send = np.zeros(L)
        import os
        dbg = os.environ.get('BUSDBG')
        for name, b in self.buses.items():
            g = gains.get(name, 1.0)
            if dbg:
                r = np.sqrt(np.mean((b[:self.n] * g) ** 2)); pk = np.max(np.abs(b * g))
                print('   bus %-7s rms %.3f peak %.2f' % (name, r, pk))
            dry += b * g
            send += b * g * reverb_sends.get(name, 0.2)
        # リバーブ：減衰するノイズとのたたみこみ
        n = int(rev_time * SR)
        t = np.arange(n) / SR
        ir = RNG.standard_normal(n) * np.exp(-t * 6.9 / rev_time)
        ir = lp(ir, 5000) + 0.3 * lp(RNG.standard_normal(n), 1500) * np.exp(-t * 6.9 / rev_time)
        ir[: int(predelay * SR)] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        wet = signal.fftconvolve(send, ir)[:L]
        wet = hp(wet, 120)
        out = dry + wet * rev_gain
        # ループ：曲の長さより後ろ（余韻）を、ループの頭（wrap_at）に重ねる
        body = out[: self.n].copy()
        rest = out[self.n:]
        w = int(round(wrap_at * SR))
        m = min(len(rest), self.n - w)
        body[w:w + m] += rest[:m]
        return body


def master(x, target_peak=0.89, drive=1.6):
    x = hp(x, 30)
    x = x / (np.max(np.abs(x)) + 1e-9)
    y = np.tanh(x * drive) / np.tanh(drive)  # やわらかいリミッタ
    return y / np.max(np.abs(y)) * target_peak


def write_wav(path, x):
    from scipy.io import wavfile
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
