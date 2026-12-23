# 脳トレ（あたまのたいそう ②③④）・縛りしりとり・数字 4本 の オリジナル曲
# （作曲・編曲・音づくり：このファイルと synth.py・ippun_tracks.py の 楽器で。サンプル素材なし）
# 使い方：python3 brain_tracks.py [kioku domino hitofude kotoba numa numb]   → out/<name>.wav
#   kioku    ＝「おもいでの へや」   E メジャー 88 BPM 22小節（60.0 秒）  記憶の部屋：オルゴール（セレスタ・グロッケン）・ハープ・やわらかい パッド
#   domino   ＝「ならべて コトン」   G メジャー 96 BPM 24小節（60.0 秒）  計算ドミノ：木の マリンバ・ピチカート・ウッドブロック風の リム
#   hitofude ＝「ひとふでの 風」     D メジャー 88 BPM 22小節（60.0 秒）  一筆書き：琴のような つま弾き（pluck）・笛（フルート）・フレームドラム
#   kotoba   ＝「よるの ことば」     D マイナー 84 BPM 21小節（60.0 秒）  縛りしりとり（大人・ダーク）：ローズ・ウッドベース・ブラシ・ミュートの サックス
#   numa     ＝「ひらめく マッチ」   C メジャー 96 BPM 24小節（60.0 秒）  マッチ棒・テンパズル：ピチカートの きざみ・マリンバ・弦の パッド
#   numb     ＝「たして つないで」   Bb メジャー 104 BPM 26小節（60.0 秒） 足して10・数字つなぎ：つま弾きの 8分・エレピの ふし・シェイカー
# どれも 前奏なしで 頭から切れ目なくループ（曲の余韻を ループの頭に重ねる）
import sys, os, time
import numpy as np
from synth import Song, midi, master, write_wav, SR
from tracks import chord, OUT
import ippun_tracks as IP   # piano・upright・sax を synth.INSTS に 足す


def low(c, top='E3'):
    root, tones = chord(c, 3)
    if root > midi(top):
        root -= 12; tones = [t - 12 for t in tones]
    return root, tones


def beats(text):
    return sum(float(tok.split('/')[1]) for tok in text.split())


def chk(*ts):
    for t in ts: assert abs(beats(t) % 4) < 1e-9, beats(t)


def kioku():
    S = Song(88, 22 * 4)
    prog = ['Emaj7', 'C#m7', 'Amaj7', 'B', 'Emaj7', 'G#m7', 'Amaj7', 'Bsus4',
            'C#m7', 'G#m7', 'Amaj7', 'Emaj7', 'F#m7', 'G#m7', 'Amaj7', 'B',
            'C#m7', 'Amaj7', 'Emaj7', 'B', 'Amaj7', 'Bsus4']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        S.note('bass', 'bass', b0, 3.6, root - 12, 0.5, bright=0.15)
        for m in tones[:4]:
            S.note('pad', 'pad', b0, 4.0, m + 12, 0.36)
        up = sorted(t + 12 for t in tones[:3]) + sorted(t + 24 for t in tones[:3])
        for k, m in enumerate(up + up[-2:0:-1][:2]):   # ハープ：ゆっくり 上がって もどる
            S.note('harp', 'harp', b0 + k * 0.5, 1.6, m, 0.34 - k * 0.02)
        if sec >= 1:
            S.hit('drm', 'softkick', b0, 0.4); S.hit('tk', 'shaker', b0 + 1.5, 0.2); S.hit('tk', 'shaker', b0 + 3.5, 0.2)
        if bar % 4 == 3:   # 思い出の「きらり」
            S.line('bell', 'glock', b0 + 3, 'B6/.5 E7/.5', 0.22)
    A = ('G#5/1.5 B5/.5 D#6/1 B5/1 C#6/2 G#5/1 E5/1 A5/1.5 G#5/.5 E5/1 C#5/1 D#5/3 r/1 '
         'E5/1 G#5/1 B5/1.5 D#6/.5 D#6/2 B5/2 C#6/1.5 B5/.5 A5/1 G#5/1 F#5/3 r/1')
    B = ('E6/1.5 D#6/.5 C#6/1 G#5/1 B5/2 D#5/1 F#5/1 E5/1 A5/1 C#6/1.5 B5/.5 G#5/3 r/1 '
         'F#5/1 A5/1 C#6/1 E6/1 D#6/1.5 C#6/.5 B5/2 C#6/1 B5/1 A5/1 C#6/1 B5/3 r/1')
    A2 = 'G#5/1.5 B5/.5 E6/1 C#6/1 C#6/2 A5/1 E5/1 G#5/1.5 B5/.5 D#6/1 B5/1 F#5/3 r/1 A5/1 C#6/1 E6/1.5 D#6/.5 B5/2 r/2'
    chk(A, B, A2)
    S.line('lead', 'celesta', 0, A, 0.55, legato=0.95)
    S.line('lead2', 'glock', 0, A, 0.12, legato=0.9)
    S.line('lead', 'celesta', 32, B, 0.58, legato=0.95)
    S.line('lead2', 'harp', 32, B, 0.3, transpose=-12)
    S.line('lead', 'celesta', 64, A2, 0.5, legato=0.95)
    x = S.mix({'bass': 0.55, 'pad': 0.5, 'harp': 0.7, 'drm': 0.6, 'tk': 0.7, 'bell': 0.7, 'lead': 1.05, 'lead2': 0.7},
              {'bass': 0.05, 'pad': 0.55, 'harp': 0.5, 'drm': 0.15, 'tk': 0.2, 'bell': 0.7, 'lead': 0.55, 'lead2': 0.5},
              rev_time=3.2, rev_gain=0.5)
    return master(x, drive=1.2), 0.0


def domino():
    S = Song(96, 24 * 4)
    prog = ['G', 'Em7', 'Cmaj7', 'D', 'G', 'Bm7', 'Cmaj7', 'D7',
            'Am7', 'Bm7', 'Cmaj7', 'G', 'Am7', 'Bm7', 'Cmaj7', 'Dsus4',
            'Em7', 'Cmaj7', 'G', 'D', 'Am7', 'Bm7', 'Cmaj7', 'D7']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        for bt, off, v in ((0, 0, 0.8), (2, 7, 0.55), (3, 12, 0.4)):
            S.note('bass', 'pizz', b0 + bt, 0.6, root - 12 + off + (12 if root < midi('C3') else 0), v)
        # ドミノを ならべる 8分の マリンバ（下の 和音）
        tn = sorted(t + 12 for t in tones[:3])
        pat = [tn[0], tn[1], tn[2], tn[1], tn[0] + 12, tn[2], tn[1], tn[2]]
        for k, m in enumerate(pat):
            S.note('mar', 'marimba', b0 + k * 0.5, 0.5, m, 0.3 if k % 2 else 0.4)
        for m in tones[:3]:
            S.note('pad', 'strings', b0, 4.0, m + 12, 0.16, bright=0.2, att=0.6)
        if sec >= 1 or bar >= 4:   # コトン（リム）と やわらかい キック
            S.hit('drm', 'softkick', b0, 0.5); S.hit('drm', 'softkick', b0 + 2.5, 0.3)
            S.hit('rim', 'rim', b0 + 1, 0.3); S.hit('rim', 'rim', b0 + 3, 0.34); S.hit('rim', 'rim', b0 + 3.5, 0.18)
        if bar % 8 == 7:   # ドミノが たおれる タタタ
            for k in range(6): S.hit('rim', 'rim', b0 + 2.5 + k * 0.25, 0.32 - k * 0.04)
    A = ('D5/1 G5/1 B5/1.5 A5/.5 G5/2 E5/1 B4/1 C5/1 E5/1 G5/1 B5/1 A5/3 r/1 '
         'B5/1 D6/1 B5/1.5 G5/.5 F#5/2 D5/2 E5/1 G5/1 C6/1.5 B5/.5 A5/3 r/1')
    B = ('C6/1.5 B5/.5 A5/1 E5/1 D5/1 F#5/1 B5/2 G5/1 E5/1 C5/1 E5/1 D5/3 r/1 '
         'E5/1 A5/1 C6/1 E6/1 D6/1.5 B5/.5 F#5/2 G5/1 B5/1 E6/1.5 D6/.5 D6/3 r/1')
    C = ('B5/1.5 G5/.5 E5/1 G5/1 C6/2 G5/1 E5/1 D5/1 G5/1 B5/1.5 D6/.5 A5/3 r/1 '
         'C6/1 A5/1 E5/1 A5/1 B5/1.5 D6/.5 F#5/2 E5/1 G5/1 C6/1 B5/1 A5/2 F#5/1 D5/1')
    chk(A, B, C)
    S.line('lead', 'ep', 0, A, 0.5, legato=0.9)
    S.line('lead', 'marimba', 32, B, 0.62, legato=0.9, transpose=12)
    S.line('lead2', 'ep', 32, B, 0.28, legato=0.9)
    S.line('lead', 'ep', 64, C, 0.5, legato=0.9)
    S.line('lead2', 'glock', 64, C, 0.13)
    x = S.mix({'bass': 0.6, 'mar': 0.55, 'pad': 0.45, 'drm': 0.6, 'rim': 0.7, 'lead': 1.0, 'lead2': 0.7},
              {'bass': 0.06, 'mar': 0.3, 'pad': 0.5, 'drm': 0.1, 'rim': 0.2, 'lead': 0.4, 'lead2': 0.45},
              rev_time=2.4, rev_gain=0.38)
    return master(x, drive=1.25), 0.0


def hitofude():
    S = Song(88, 22 * 4)
    prog = ['D', 'Bm', 'G', 'A', 'D', 'F#m', 'G', 'Asus4',
            'Bm', 'G', 'D', 'A', 'Em7', 'G', 'Asus4', 'A',
            'Bm', 'G', 'D', 'A', 'Em7', 'Asus4']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        S.note('bass', 'pickbass', b0, 2.8, root - 12, 0.55)
        S.note('bass', 'pickbass', b0 + 3, 0.9, root - 12 + 7, 0.35)
        # 琴のような つま弾き（筆の 流れ：下から 上へ 一息に）
        tn = sorted(t + 12 for t in tones[:3]); tn = tn + [tn[0] + 12, tn[1] + 12]
        for k, m in enumerate(tn):
            S.note('koto', 'pluck', b0 + k * 0.25, 1.2, m, 0.42 - k * 0.04)
        S.note('koto', 'pluck', b0 + 2.5, 1.0, tn[2], 0.26); S.note('koto', 'pluck', b0 + 3, 1.0, tn[3], 0.22)
        for m in tones[:3]:
            S.note('pad', 'strings', b0, 4.0, m + 12, 0.18, bright=0.15, att=0.8)
        if sec >= 1:
            S.hit('drm', 'frame', b0, 0.55); S.hit('drm', 'frame', b0 + 2.5, 0.3); S.hit('tk', 'shaker', b0 + 1, 0.2); S.hit('tk', 'shaker', b0 + 3, 0.2)
    A = ('F#5/1.5 A5/.5 B5/2 A5/1 F#5/1 D5/2 E5/1 F#5/1 B5/1.5 A5/.5 A5/3 r/1 '
         'D6/1.5 B5/.5 A5/1 F#5/1 A5/2 E5/2 D5/1 E5/1 G5/1.5 F#5/.5 E5/3 r/1')
    B = ('B5/1 D6/1 F#6/1.5 E6/.5 D6/2 B5/2 A5/1 F#5/1 A5/1.5 D6/.5 C#6/3 r/1 '
         'B5/1 G5/1 E5/1.5 F#5/.5 G5/1 B5/1 D6/2 E6/1.5 D6/.5 A5/2 A5/3 r/1')
    A2 = 'F#5/1 B5/1 D6/2 B5/1.5 A5/.5 G5/2 F#5/1 A5/1 D6/2 E6/3 r/1 D6/1 B5/1 G5/1 E5/1 E5/2 r/2'
    chk(A, B, A2)
    S.line('lead', 'reed', 0, A, 0.42, legato=0.95, kind='flute')
    S.line('lead', 'reed', 32, B, 0.45, legato=0.95, kind='flute')
    S.line('lead2', 'pluck', 32, B, 0.22, transpose=-12)
    S.line('lead', 'reed', 64, A2, 0.4, legato=0.95, kind='flute')
    x = S.mix({'bass': 0.6, 'koto': 0.75, 'pad': 0.45, 'drm': 0.6, 'tk': 0.6, 'lead': 0.95, 'lead2': 0.6},
              {'bass': 0.05, 'koto': 0.4, 'pad': 0.55, 'drm': 0.15, 'tk': 0.15, 'lead': 0.5, 'lead2': 0.4},
              rev_time=3.0, rev_gain=0.45)
    return master(x, drive=1.2), 0.0


def kotoba():
    S = Song(84, 21 * 4)
    prog = ['Dm9', 'Dm9', 'Bbmaj7', 'A7', 'Dm9', 'Gm7', 'Em7', 'A7',
            'Fmaj7', 'Em7', 'Dm9', 'Bbmaj7', 'Gm7', 'A7', 'Dm9', 'A7',
            'Bbmaj7', 'A7', 'Dm9', 'Gm7', 'A7']
    sw = IP.swing_pos
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        v, root = IP.shell(c)
        for m in v:
            S.note('ep', 'ep', b0, 1.8, m, 0.36)
            if bar % 2: S.note('ep', 'ep', b0 + sw(2.5, 0.64), 1.0, m, 0.24)
        r = root
        while r > midi('Bb2'): r -= 12
        S.note('bass', 'upright', b0, 1.8, r, 0.8)
        S.note('bass', 'upright', b0 + 2, 1.6, r + 7, 0.6)
        if bar >= 2:
            S.add('drm', b0 + 1, IP.brush_tap(0.7)); S.add('drm', b0 + 3, IP.brush_tap(0.8))
            S.add('drm', b0, IP.feather_kick(0.6))
            for k in range(4):
                S.add('hat', b0 + k, IP.ride(0.35 if k % 2 else 0.25))
                S.add('hat', b0 + sw(k + 0.5, 0.64), IP.ride(0.18))
    A = ('r/2 A4/.5 C5/.5 E5/1 F5/1.5 E5/.5 D5/1 r/1 r/.5 D5/.5 F5/.5 A5/.5 A5/2 G5/1 E5/1 C#5/1 r/1 '
         'r/.5 F5/.5 A5/1 C6/1 A5/1 Bb5/1.5 A5/.5 G5/1 D5/1 E5/1 G5/1 B5/1 r/1 A5/2 r/2')
    B = ('C6/1.5 A5/.5 E5/1 r/1 D5/.5 E5/.5 G5/1 B5/1 r/1 A5/1 F5/1 E5/1 D5/1 F5/2 r/2 '
         'r/.5 Bb5/.5 A5/.5 G5/.5 F5/1 D5/1 E5/1 C#5/1 E5/1 G5/1 F5/3 r/1 r/4')
    A2 = 'r/.5 D5/.5 F5/.5 A5/.5 A5/2 G5/1 E5/1 C#5/1 r/1 r/.5 F5/.5 A5/1 C6/1 A5/1 Bb5/1.5 A5/.5 G5/1 D5/1 E5/2 r/2'
    chk(A, B, A2)
    IP.sline(S, 'sax', 'sax', 0, A, 0.42, amt=0.64, mute=True)
    IP.sline(S, 'sax', 'sax', 32, B, 0.45, amt=0.64, mute=True)
    IP.sline(S, 'pno', 'piano', 64, A2, 0.45, amt=0.64)
    x = S.mix({'ep': 0.75, 'bass': 0.8, 'drm': 0.7, 'hat': 0.45, 'sax': 0.9, 'pno': 0.9},
              {'ep': 0.3, 'bass': 0.04, 'drm': 0.1, 'hat': 0.1, 'sax': 0.4, 'pno': 0.35},
              rev_time=2.2, rev_gain=0.34)
    from synth import lp
    return master(lp(x, 6500), drive=1.5), 0.0


def numa():
    S = Song(96, 24 * 4)
    prog = ['Fmaj7', 'G', 'Em7', 'Am', 'Dm7', 'G', 'Cmaj7', 'C',
            'Fmaj7', 'G', 'Am', 'Em7', 'Dm7', 'Em7', 'Fmaj7', 'G',
            'Am', 'Fmaj7', 'C', 'G', 'Dm7', 'Em7', 'Fmaj7', 'G']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        # ピチカートの きざみ（考える 指）
        pat = [root - 12, root, root + 7 - 12, root, root - 12, tones[1], root + 7 - 12, tones[2]]
        for k, m in enumerate(pat):
            S.note('pz', 'pizz', b0 + k * 0.5, 0.45, m + (12 if root < midi('C3') else 0), 0.55 if k % 2 == 0 else 0.38)
        for m in tones[:4]:
            S.note('pad', 'strings', b0, 4.0, m + 12, 0.2, bright=0.3, att=0.4)
        if sec >= 1:
            S.hit('drm', 'softkick', b0, 0.55); S.hit('drm', 'softkick', b0 + 2, 0.4)
            for k in range(4): S.hit('tk', 'shaker', b0 + k + 0.5, 0.26)
        if bar % 4 == 3:   # ひらめきの マッチ（グロッケン）
            S.line('bell', 'glock', b0 + 3, 'G6/.25 C7/.75', 0.2)
    A = ('A5/1 C6/1 E6/1.5 D6/.5 D6/2 B5/1 G5/1 G5/1 B5/1 E6/1 D6/1 C6/3 r/1 '
         'F5/1 A5/1 C6/1.5 D6/.5 B5/2 G5/2 E5/1 G5/1 B5/1.5 C6/.5 C6/3 r/1')
    B = ('C6/1.5 A5/.5 F5/1 A5/1 B5/1 D6/1 G5/2 A5/1 C6/1 E6/2 D6/1.5 B5/.5 G5/2 '
         'F5/1 A5/1 D6/1 C6/1 B5/1.5 G5/.5 E5/2 F5/1 A5/1 C6/1 E6/1 D6/3 r/1')
    C = ('E6/1.5 C6/.5 A5/2 A5/1 C6/1 F6/1.5 E6/.5 E6/2 C6/1 G5/1 D6/3 r/1 '
         'F6/1.5 E6/.5 D6/1 A5/1 G5/1 B5/1 E6/2 C6/1 A5/1 F5/1 A5/1 B5/2 D6/2')
    chk(A, B, C)
    S.line('lead', 'marimba', 0, A, 0.6, legato=0.9)
    S.line('lead', 'marimba', 32, B, 0.6, legato=0.9)
    S.line('lead2', 'reed', 32, B, 0.2, legato=0.95, transpose=-12, kind='flute')
    S.line('lead', 'marimba', 64, C, 0.6, legato=0.9)
    S.line('lead2', 'celesta', 64, C, 0.3)
    x = S.mix({'pz': 0.6, 'pad': 0.45, 'drm': 0.6, 'tk': 0.7, 'bell': 0.7, 'lead': 1.0, 'lead2': 0.6},
              {'pz': 0.2, 'pad': 0.5, 'drm': 0.12, 'tk': 0.15, 'bell': 0.6, 'lead': 0.4, 'lead2': 0.45},
              rev_time=2.5, rev_gain=0.4)
    return master(x, drive=1.25), 0.0


def numb():
    S = Song(104, 26 * 4)
    prog = ['Bb', 'F', 'Gm7', 'Ebmaj7', 'Bb', 'Dm7', 'Ebmaj7', 'F',
            'Cm7', 'Dm7', 'Ebmaj7', 'Bb', 'Cm7', 'Dm7', 'Ebmaj7', 'Fsus4',
            'Gm7', 'Ebmaj7', 'Bb', 'F', 'Cm7', 'Dm7', 'Ebmaj7', 'F',
            'Ebmaj7', 'F']
    for bar, c in enumerate(prog):
        b0 = bar * 4; sec = bar // 8
        root, tones = low(c)
        S.note('bass', 'pickbass', b0, 1.4, root - 12, 0.6)
        S.note('bass', 'pickbass', b0 + 1.5, 0.5, root - 12, 0.35)
        S.note('bass', 'pickbass', b0 + 2, 1.4, root - 12 + 7, 0.45)
        S.note('bass', 'pickbass', b0 + 3.5, 0.5, root, 0.35)
        tn = sorted(t + 12 for t in tones[:3])
        pat = [tn[0], tn[2], tn[1] + 12, tn[2], tn[0] + 12, tn[2], tn[1] + 12, tn[2]]
        for k, m in enumerate(pat):
            S.note('pl', 'pluck', b0 + k * 0.5, 0.6, m, 0.34 if k % 2 == 0 else 0.24)
        for m in tones[:3]:
            S.note('pad', 'pad', b0, 4.0, m + 12, 0.3)
        if sec >= 1 or bar >= 4:
            S.hit('drm', 'softkick', b0, 0.6); S.hit('drm', 'softkick', b0 + 2.5, 0.35); S.hit('drm', 'rim', b0 + 2, 0.25)
            for k in range(8): S.hit('tk', 'shaker', b0 + k * 0.5, 0.3 if k % 2 else 0.15)
    A = ('D5/1 F5/1 Bb5/1.5 A5/.5 A5/2 F5/1 C5/1 D5/1 G5/1 Bb5/1 D6/1 Bb5/3 r/1 '
         'F5/1 Bb5/1 D6/1.5 C6/.5 A5/2 F5/2 G5/1 Bb5/1 Eb6/1.5 D6/.5 C6/3 r/1')
    B = ('Eb6/1.5 D6/.5 C6/1 G5/1 F5/1 A5/1 D6/2 Bb5/1 G5/1 Eb5/1 G5/1 F5/3 r/1 '
         'G5/1 C6/1 Eb6/1 G6/1 F6/1.5 D6/.5 A5/2 Bb5/1 D6/1 G6/1.5 F6/.5 F6/3 r/1')
    C = ('D6/1.5 Bb5/.5 G5/2 G5/1 Bb5/1 Eb6/1.5 D6/.5 D6/2 Bb5/1 F5/1 C6/3 r/1 '
         'Eb6/1 C6/1 G5/1 C6/1 D6/1.5 F6/.5 A5/2 G5/1 Bb5/1 Eb6/1 D6/1 C6/2 A5/2')
    chk(A, B, C)
    S.line('lead', 'ep', 0, A, 0.5, legato=0.9)
    S.line('lead', 'ep', 32, B, 0.5, legato=0.9)
    S.line('lead2', 'glock', 32, B, 0.12)
    S.line('lead', 'mallet', 64, C, 0.55, legato=0.9)
    S.line('lead2', 'ep', 64, C, 0.25, transpose=-12)
    x = S.mix({'bass': 0.6, 'pl': 0.6, 'pad': 0.4, 'drm': 0.6, 'tk': 0.7, 'lead': 1.0, 'lead2': 0.65},
              {'bass': 0.05, 'pl': 0.3, 'pad': 0.5, 'drm': 0.1, 'tk': 0.1, 'lead': 0.4, 'lead2': 0.45},
              rev_time=2.3, rev_gain=0.36)
    return master(x, drive=1.3), 0.0


TRACKS = {'kioku': kioku, 'domino': domino, 'hitofude': hitofude, 'kotoba': kotoba, 'numa': numa, 'numb': numb}

if __name__ == '__main__':
    for name in sys.argv[1:] or TRACKS:
        t0 = time.time()
        x, intro = TRACKS[name]()
        write_wav(os.path.join(OUT, name + '.wav'), x)
        print(name, '%.3fs' % (len(x) / SR), 'rms %.3f' % np.sqrt(np.mean(x ** 2)), 'render %.1fs' % (time.time() - t0), flush=True)
