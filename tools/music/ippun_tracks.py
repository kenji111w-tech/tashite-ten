# 1分酒場 オリジナル曲 2つ（作曲・編曲・音づくり：すべてこのファイルと synth.py で。サンプル素材なし）
# 使い方：python3 ippun_tracks.py [title play]   → out/ippun-*.wav
#   play  ＝「カウンター越しの スウィング」 F メジャー 128 BPM 32小節 AABA（60.0 秒）  営業中（プレイ）
#            ピアノ（ルートなしの和音・チャールストンのリズム）・ウッドベース（4つ打ちの ウォーキング）・
#            ブラシの ドラム（スネアを こする音＋ライド）・サックス風の リード（しゃくり・ビブラート・息）
#   title ＝「のれんの 奥の 夜」      Db メジャー 80 BPM 20小節（60.0 秒）   タイトル・結果
#            しずかな バラード：ピアノの アルペジオ・ベースの 2分音符・ブラシの ゆっくりした スウィープ・ミュートの サックス
# 和音の 進み方は ジャズの 型（II–V–I・ターンアラウンド）だけ。メロディは 新しく書いた
# どれも 前奏なしで 頭から切れ目なくループ（曲の余韻を ループの頭に重ねる）
import sys, os, time
import numpy as np
import synth
from synth import Song, midi, hz, master, write_wav, SR, osc, adsr, lp, hp, bp, vib, RNG
from tracks import chord, OUT


# ---------------- 楽器（この曲で 足したもの） ----------------
def inst_piano(f, dur, vel):
    """アコースティック ピアノ風：少し ずれた 倍音（弦の かたさ）・高い音ほど 早く 消える・ハンマーの 音"""
    n = int((min(dur, 3.0) + 0.6) * SR)
    t = np.arange(n) / SR
    B = 0.00035
    x = np.zeros(n)
    dec = 0.9 + f / 500.0
    for k in range(1, 11):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > 12000:
            break
        a = (1.0 / k ** 1.25) * (0.6 + 0.4 * vel) ** (k * 0.35)
        x += a * np.sin(2 * np.pi * fk * t + RNG.random()) * (np.exp(-t * dec * (0.6 + 0.35 * k)) * 0.75 + 0.25 * np.exp(-t * dec * 0.25 * k))
    ham = bp(RNG.standard_normal(n), 600, 4000) * np.exp(-t / 0.006) * 0.12
    x = x + ham
    e = np.minimum(1, t / 0.0025) * np.where(t > dur, np.exp(-(t - dur) * 14), 1)
    return lp(x * e, 3200 + 2500 * vel) * vel * 0.3


def inst_upright(f, dur, vel):
    """ウッドベース：はじいた 指の音（どすっ）＋ まるい 胴鳴り"""
    n = int((dur + 0.25) * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t + 0.3) * np.exp(-t * 6) + 0.2 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 14)
    thump = lp(RNG.standard_normal(n), 900) * np.exp(-t / 0.012) * 0.35
    e = np.minimum(1, t / 0.004) * (0.55 + 0.45 * np.exp(-t * 5)) * np.exp(-t * 0.9) * np.where(t > dur, np.exp(-(t - dur) * 30), 1)
    return lp((x + thump) * e, 1400) * vel * 0.55


def inst_sax(f, dur, vel, breath=0.07, mute=False):
    """サックス風：のこぎり波＋矩形波を 口の 形（フォルマント）で しぼる・音の 頭の しゃくり・あとから ビブラート・息"""
    rel = 0.09
    n = int((dur + rel * 4) * SR)
    t = np.arange(n) / SR
    fm = vib(n, 5.4, 0.0065, 0.28) * (1 - 0.03 * np.exp(-t / 0.045))
    x = osc('saw', f, n, fm=fm) * 0.65 + osc('square', f, n, fm=fm) * 0.35
    y = bp(x, 380, 1100) * 1.0 + bp(x, 1300, 2200) * 0.55 + bp(x, 2600, 3400) * 0.18 + lp(x, 300) * 0.25
    bl = np.clip(0.4 + 0.6 * np.exp(-t / 0.12), 0, 1)
    base = 1800 if mute else 3000
    y = lp(y, base) * (1 - bl) + lp(y, base + 2600 * vel) * bl
    br = bp(RNG.standard_normal(n), 1200, 5000) * breath * (0.5 + np.exp(-t / 0.05))
    env = adsr(n, 0.035, 0.25, 0.82, rel, dur)
    swell = 1 + 0.12 * np.clip((t - 0.15) / 0.5, 0, 1)
    return (y + br) * env * swell * vel * 0.42


synth.INSTS.update({'piano': inst_piano, 'upright': inst_upright, 'sax': inst_sax})


# ---------------- ブラシの ドラム ----------------
def ride(vel):
    n = int(1.4 * SR); t = np.arange(n) / SR
    x = hp(RNG.standard_normal(n), 5000) * np.exp(-t / 0.35) * 0.5
    for fr in (3150, 4420, 5310, 6870):
        x += np.sin(2 * np.pi * fr * t + RNG.random() * 6) * np.exp(-t / 0.5) * 0.06
    ping = np.sin(2 * np.pi * 2600 * t) * np.exp(-t / 0.05) * 0.15
    return (x + ping) * np.minimum(1, t / 0.001) * vel * 0.22


def brush_tap(vel):
    n = int(0.25 * SR); t = np.arange(n) / SR
    x = bp(RNG.standard_normal(n), 900, 7000) * np.exp(-t / 0.045)
    return x * vel * 0.35


def brush_sweep(sec, vel):
    """スネアを こする「さーっ」：ゆっくり 大きくなって 消える"""
    n = int(sec * SR); t = np.arange(n) / SR
    u = t / sec
    env = np.sin(np.pi * u) ** 1.5
    x = bp(RNG.standard_normal(n), 1800, 8000)
    return x * env * vel * 0.09


def foot_hat(vel):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return bp(RNG.standard_normal(n), 3000, 9000) * np.exp(-t / 0.02) * vel * 0.25


def feather_kick(vel):
    n = int(0.3 * SR); t = np.arange(n) / SR
    fr = 52 + 30 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.13) * vel * 0.55


# ---------------- スウィング（8分の うら を 3連の 3つめへ） ----------------
def swing_pos(b, amt=2 / 3):
    i = np.floor(b + 1e-9); fr = b - i
    return i + (fr * (amt / 0.5) if fr < 0.5 else amt + (fr - 0.5) * ((1 - amt) / 0.5))


def sline(S, bus, inst, beat0, text, vel=0.8, transpose=0, legato=0.92, amt=2 / 3, accent=True, **kw):
    notes, total = synth.seq(text)
    for b, d, m in notes:
        if m is None:
            continue
        s0 = swing_pos(b, amt); s1 = swing_pos(b + d, amt)
        v = vel * (1.0 if (not accent or abs(b - round(b)) > 1e-6) else 0.9)   # うらを 少し 強く（ジャズの 歌い方）
        S.note(bus, inst, beat0 + s0, (s1 - s0) * legato, m + transpose, v, **kw)
    return total


def shell(c):
    """ルートなしの 和音（3度・7度 ＋ 9度 or 5度）を 中音域に"""
    q = c[1:] if len(c) < 2 or c[1] not in '#b' else c[2:]
    root, _ = chord(c, 3)
    third = 3 if q.startswith('m') and not q.startswith('maj') else 4
    sev = 11 if 'maj' in q else 10 if '7' in q or '9' in q else 9
    ninth = 14
    v = [root + third, root + sev, root + ninth]
    v = [m + 12 if m < midi('F3') else m for m in v]
    v = [m - 12 if m > midi('C5') else m for m in v]
    return sorted(v), root


def walk(S, bus, beat0, c, nxt, vel=0.8, beats=4):
    """ウォーキング ベース：1拍目＝根音・2・3拍目＝和音の 音・4拍目＝つぎの 根音への 半音の 近づき"""
    root, tones = chord(c, 2)
    nroot, _ = chord(nxt, 2)
    if root > midi('Bb2'): root -= 12; tones = [t - 12 for t in tones]
    if nroot > midi('Bb2'): nroot -= 12
    third = tones[1]; fifth = tones[2]
    if beats == 4:
        pat = [root, third if (beat0 // 4) % 2 else fifth, fifth if (beat0 // 4) % 2 else root + 12, nroot + (1 if (beat0 // 4) % 3 else -1)]
    else:
        pat = [root, nroot + (1 if (beat0 // 2) % 2 else -1)]
    for k, m in enumerate(pat):
        S.note(bus, 'upright', beat0 + k, 0.92, m, vel * (1.0 if k == 0 else 0.85))


# =====================================================================
# play：「カウンター越しの スウィング」 F メジャー 128 BPM 32小節 AABA（60 秒）
# =====================================================================
def play():
    S = Song(128, 32 * 4)
    A = ['Fmaj7', 'D7', 'Gm7', 'C7', 'Am7|D7', 'Gm7|C7', 'Fmaj7|D7', 'Gm7|C7']
    A2 = ['Fmaj7', 'D7', 'Gm7', 'C7', 'Am7|D7', 'Gm7|C7', 'F6', 'Cm7|F7']
    Bp = ['Bbmaj7', 'Bbm7|Eb7', 'Am7', 'D7', 'Gm7', 'Gm7|C7', 'Am7|D7', 'Gm7|C7']
    prog = A + A2 + Bp + A
    flat = []
    for bar, cc in enumerate(prog):
        parts = cc.split('|')
        for h, c in enumerate(parts):
            flat.append((bar * 4 + h * (4 / len(parts)), 4 / len(parts), c))
    for i, (b, span, c) in enumerate(flat):
        nxt = flat[(i + 1) % len(flat)][2]
        bar = int(b // 4); sec = bar // 8
        walk(S, 'bass', b, c, nxt, 0.85 if sec != 2 else 0.8, beats=int(span))
        v, root = shell(c)
        # ピアノ：チャールストン（1拍目＋2拍目うら）・B は 2拍目と 4拍目うら
        hits = ((0, 0.5, 0.55), (1.5, 0.35, 0.5)) if sec != 2 else ((1, 0.6, 0.45), (2.5, 0.3, 0.5))
        for bt, dd, vv in hits:
            if bt >= span:
                continue
            p = b + swing_pos(bt)
            for j, m in enumerate(v):
                S.note('pno', 'piano', p + j * 0.008, dd, m, vv + 0.05 * (bar % 2))
    # ブラシの ドラム
    for bar in range(32):
        b0 = bar * 4
        for k in range(4):
            S.add('drm', b0 + k, ride(0.8 if k % 2 else 0.65))
            if k in (1, 3):
                S.add('drm', b0 + k + 2 / 3, ride(0.45))
                S.add('drm', b0 + k, foot_hat(0.7))
            S.add('drm', b0 + k, feather_kick(0.32))
            S.add('sw', b0 + k, brush_sweep(60 / 128 * 0.95, 0.9 if k % 2 else 0.6))
        if bar % 4 == 3:
            S.add('drm', b0 + 3 + 2 / 3, brush_tap(0.8))
            S.add('drm', b0 + 2 + 2 / 3, brush_tap(0.5))
        if bar % 8 == 7:
            S.add('drm', b0 + 3 + 2 / 3, feather_kick(0.7))
    # サックス風の メロディ（AABA・新しく書いた ふし）
    mA = ('r/.5 C5/.5 F5/.5 A5/.5 G5/1 F5/.5 D5/.5 '
          'r/.5 F#5/.5 A5/.5 C6/.5 Bb5/1.5 A5/.5 '
          'G5/.5 Bb5/.5 D6/.5 C6/.5 Bb5/.5 A5/.5 G5/.5 F5/.5 '
          'E5/2 r/1 C5/.5 D5/.5 '
          'E5/.5 G5/.5 C6/.5 B5/.5 C6/1 A5/.5 F#5/.5 '
          'G5/.5 Bb5/.5 A5/.5 G5/.5 E5/1 C5/1 ')
    endA1 = 'F5/1.5 D5/.5 A5/1 F#5/1 G5/2 r/1.5 C5/.5 '
    endA2 = 'F5/.5 A5/.5 D6/.5 C6/.5 A5/1 F5/1 Eb5/1 C5/.5 A4/.5 G4/1 r/1 '
    mB = ('r/.5 D5/.5 F5/.5 A5/.5 C6/1.5 A5/.5 Bb5/.5 Ab5/.5 F5/.5 Db5/.5 Eb5/1 r/1 '
          'C5/.5 E5/.5 G5/.5 B5/.5 A5/1 G5/1 F#5/.5 A5/.5 C6/.5 Eb6/.5 D6/2 '
          'r/.5 Bb4/.5 D5/.5 F5/.5 A5/1 G5/.5 F5/.5 E5/1 C5/1 G5/.5 Bb5/.5 '
          'A5/.5 C6/.5 B5/.5 A5/.5 G5/.5 F5/.5 E5/.5 D5/.5 E5/1 G5/1 C5/1.5 r/.5 ')
    endA3 = 'F5/1 A5/.5 C6/.5 D6/.5 C6/.5 A5/1 Bb5/.5 A5/.5 G5/.5 E5/.5 C5/1 r/1 '
    sline(S, 'sax', 'sax', 0, mA + endA1, 0.82)
    sline(S, 'sax', 'sax', 32, mA + endA2, 0.86)
    # B：ピアノの ソロ（右手の 8分の ふし）＋ サックスは うしろで のばす
    sline(S, 'pnosolo', 'piano', 64, mB, 0.62, legato=0.8)
    for bar, m in ((16, 'D4'), (18, 'E4'), (20, 'D4'), (22, 'E4')):
        S.note('pad', 'sax', bar * 4, 7.5, m, 0.35, breath=0.04, mute=True)
    sline(S, 'sax', 'sax', 96, mA + endA3, 0.86)
    x = S.mix({'bass': 0.6, 'pno': 0.7, 'pnosolo': 1.1, 'drm': 0.45, 'sw': 0.8, 'sax': 1.15, 'pad': 0.8},
              {'bass': 0.04, 'pno': 0.25, 'pnosolo': 0.3, 'drm': 0.12, 'sw': 0.15, 'sax': 0.32, 'pad': 0.4},
              rev_time=1.8, rev_gain=0.32)
    return master(x, drive=1.3), 0.0


# =====================================================================
# title：「のれんの 奥の 夜」 Db メジャー 80 BPM 20小節（60 秒）しずかな バラード
# =====================================================================
def title():
    S = Song(80, 20 * 4)
    prog = ['Dbmaj7', 'Bbm7', 'Ebm7', 'Ab7', 'Dbmaj7', 'Gbmaj7', 'Fm7', 'Bbm7',
            'Ebm7', 'Ab7', 'Fm7', 'Bb7', 'Ebm7', 'Ab7', 'Dbmaj7', 'Gbmaj7',
            'Fm7', 'Bb7', 'Ebm7', 'Ab7']
    for bar, c in enumerate(prog):
        b0 = bar * 4
        nxt = prog[(bar + 1) % len(prog)]
        root, tones = chord(c, 2)
        if root > midi('Bb2'): root -= 12; tones = [t - 12 for t in tones]
        S.note('bass', 'upright', b0, 1.9, root, 0.8)
        S.note('bass', 'upright', b0 + 2, 1.9, tones[2] if bar % 2 else root + 12, 0.6)
        v, _ = shell(c)
        # ピアノ：ゆっくりした アルペジオ（下から）
        arp = [root + 12] + v + [v[1] + 12]
        for k, m in enumerate(arp):
            S.note('pno', 'piano', b0 + k * 0.5 + (0.02 if k else 0), 3.2 - k * 0.4, m, 0.42 - 0.03 * k)
        S.note('pno', 'piano', b0 + 3, 1, v[2] + 12, 0.25)
        # ブラシの スウィープ（2拍で 1回）・ライドを そっと
        for k in (0, 2):
            S.add('sw', b0 + k, brush_sweep(60 / 80 * 1.9, 0.7 if k else 0.5))
        S.add('drm', b0 + 1, foot_hat(0.4)); S.add('drm', b0 + 3, foot_hat(0.45))
        if bar % 2:
            S.add('drm', b0 + 3 + 2 / 3, ride(0.25))
    # ミュートの サックス：2 か所だけ（A：1〜4小節・B：9〜14小節）
    m1 = 'r/1 Ab4/.5 Bb4/.5 F5/2.5 Eb5/.5 Db5/.5 C5/.5 Bb4/2 r/1 Gb4/.5 Ab4/.5 Bb4/1.5 Db5/.5 C5/3 r/1 '
    m2 = ('r/1 Bb4/.5 Db5/.5 Gb5/2 F5/.5 Eb5/.5 Db5/1 Eb5/1 C5/2 r/1 Ab4/.5 C5/.5 Eb5/2 Db5/1 Bb4/1 C5/4 '
          'r/1 Eb5/.5 F5/.5 Gb5/1.5 F5/.5 Eb5/1 Db5/1 F5/3 r/1 ')
    m3 = 'r/2 F5/.5 Eb5/.5 Db5/1 Ab4/3 r/1 '
    sline(S, 'sax', 'sax', 0, m1, 0.6, mute=True, breath=0.09, amt=0.6)
    sline(S, 'sax', 'sax', 32, m2, 0.62, mute=True, breath=0.09, amt=0.6)
    sline(S, 'sax', 'sax', 64, m3, 0.5, mute=True, breath=0.1, amt=0.6)
    # ピアノの 高い ひとこと（5〜8小節）
    sline(S, 'pnohi', 'piano', 16, 'r/1 Db6/.5 Eb6/.5 F6/1 Ab6/1 Gb6/2 F6/1 Db6/1 C6/1 Bb5/.5 Ab5/.5 Bb5/2 r/2 Ab5/1 C6/1 Eb6/2 Db6/4', 0.4, amt=0.6)
    x = S.mix({'bass': 0.6, 'pno': 0.9, 'pnohi': 1.0, 'sw': 0.9, 'drm': 0.7, 'sax': 1.1},
              {'bass': 0.05, 'pno': 0.35, 'pnohi': 0.45, 'sw': 0.2, 'drm': 0.2, 'sax': 0.4},
              rev_time=2.4, rev_gain=0.4)
    return master(x, drive=1.2), 0.0


TRACKS = {'title': title, 'play': play}

if __name__ == '__main__':
    for name in sys.argv[1:] or TRACKS:
        t0 = time.time()
        x, intro = TRACKS[name]()
        write_wav(os.path.join(OUT, 'ippun-' + name + '.wav'), x)
        print(name, '%.3fs' % (len(x) / SR), 'rms %.3f' % np.sqrt(np.mean(x ** 2)), 'render %.1fs' % (time.time() - t0), flush=True)
