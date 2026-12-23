# KYUPPO WORKS オリジナル曲（作曲・編曲・音づくり：すべてこのファイルで）
# 使い方：python3 tracks.py dungeon boss bath focus   （out/ に wav を書く）
import sys, os, time
import numpy as np
from synth import Song, midi, master, write_wav, SR

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)

# コード名 -> 構成音（ルートの MIDI と 音程）
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11),
        'sus4': (0, 5, 7), 'dim': (0, 3, 6), 'm9': (0, 3, 7, 10, 14), 'add9': (0, 4, 7, 14), '6': (0, 4, 7, 9)}


def chord(name, octave=3):
    r = name[0]
    i = 1
    if len(name) > 1 and name[1] in '#b':
        r += name[1]; i = 2
    q = name[i:]
    root = midi(r + str(octave))
    return root, [root + iv for iv in QUAL[q]]


# =====================================================================
# (a) ダンジョン探索：「ほのぐらい 地下の回廊」 D マイナー・100 BPM・32小節（76.8 秒）
#     ピチカートのきざみ＋ハープ＋オーボエ／フルート。ふしぎで、でも先へ進みたくなる感じ
# =====================================================================
def dungeon():
    S = Song(100, 32 * 4)
    prog = ['Dm', 'Dm', 'Bb', 'C', 'Dm', 'Dm', 'Gm', 'A',
            'Dm', 'C', 'Bb', 'A', 'Dm', 'F', 'Gm', 'A',
            'Bb', 'C', 'F', 'Dm', 'Gm', 'C', 'Asus4', 'A',
            'Dm', 'C', 'Bb', 'A', 'Dm', 'F', 'Gm', 'A7']
    for bar, c in enumerate(prog):
        b0 = bar * 4
        root, tones = chord(c, 3)
        sec = bar // 8
        # ピチカートのきざみ（8分）：根音・5度・オクターブ・3度（上）
        third = tones[1]
        pat = [root, root + 7, root + 12, root + 7, third + 12, root + 7, root + 12, root + 7]
        if c == 'Asus4':
            pat = [root, root + 7, root + 12, root + 5 + 12, root + 12, root + 7, root + 5 + 12, root + 7]
        for k, m in enumerate(pat):
            acc = 0.75 if k % 2 == 0 else 0.55
            S.note('pizz', 'pizz', b0 + k * 0.5, 0.4, m, acc)
        # コントラバス（ピチカート）
        for bt, off in ((0, 0), (1.5, 0), (2, 12 if sec % 2 else 0), (3.5, 7)):
            S.note('bass', 'pizz', b0 + bt, 0.5, root - 12 + off, 0.9)
        # 低い弦のパッド（全音符）
        S.note('pad', 'strings', b0, 4.0, root, 0.45 if sec != 2 else 0.6, bright=0.2, att=0.4)
        S.note('pad', 'strings', b0, 4.0, tones[1] + 12 if c not in ('Asus4',) else root + 17, 0.32, bright=0.2, att=0.4)
        S.note('pad', 'strings', b0, 4.0, root + 7 + 12, 0.28, bright=0.2, att=0.4)
        # 打楽器：フレームドラム・タム（セクションで増える）
        S.hit('perc', 'frame', b0, 0.8)
        S.hit('perc', 'frame', b0 + 2.5, 0.45)
        if sec >= 1:
            S.hit('perc', 'frame', b0 + 2, 0.6)
            S.hit('perc', 'tom', b0 + 3.5, 0.35)
            for k in range(16):
                S.hit('shk', 'shaker', b0 + k * 0.25, 0.5 if k % 4 == 0 else 0.28)
        if sec == 3 and bar % 2 == 1:
            S.hit('perc', 'tom', b0 + 3.75, 0.4)
        # セクション C：ハープの上がるアルペジオ（16分）
        if sec == 2:
            arp = [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[1] + 24, tones[2] + 24, tones[0] + 36, tones[2] + 24]
            for k in range(8):
                S.note('harp', 'harp', b0 + k * 0.25, 0.5, arp[k], 0.5)
    # セクション A のチェレスタ（すこしだけ）
    S.line('cel', 'celesta', 4 * 4, 'D6/.5 A5/.5 F5/1 r/2', 0.6)
    S.line('cel', 'celesta', 5 * 4, 'E6/.5 D6/.5 A5/1 r/2', 0.5)
    S.line('cel', 'celesta', 6 * 4, 'G5/.5 Bb5/.5 D6/1 r/2', 0.6)
    S.line('cel', 'celesta', 7 * 4, 'C#6/1 E6/1 A5/2', 0.55)
    # メロディ1（オーボエ）
    mel1 = ('A4/1.5 D5/.5 E5/1 F5/1 '
            'E5/1.5 C5/.5 G4/2 '
            'F4/.5 G4/.5 A4/1 Bb4/1 D5/1 '
            'C#5/2 A4/2 '
            'A4/1.5 D5/.5 E5/1 F5/1 '
            'G5/1 F5/.5 E5/.5 F5/1 C5/1 '
            'D5/1 Bb4/1 G5/1.5 F5/.5 '
            'E5/2 C#5/1 A4/1')
    S.line('lead', 'reed', 8 * 4, mel1, 0.85, legato=0.95, kind='oboe')
    # メロディ2（フルート・高く）
    mel2 = ('F5/1 D5/.5 F5/.5 Bb5/2 '
            'A5/1 G5/.5 A5/.5 C6/1 G5/1 '
            'A5/3 F5/1 '
            'E5/.5 F5/.5 D5/3 '
            'Bb4/1 D5/1 G5/1 A5/.5 Bb5/.5 '
            'A5/1 G5/1 E5/1 C5/1 '
            'D5/2 E5/2 '
            'C#5/2 r/1 E5/.5 G5/.5')
    S.line('lead', 'reed', 16 * 4, mel2, 0.8, legato=0.95, kind='flute')
    S.line('lead2', 'reed', 16 * 4, mel2, 0.35, transpose=-12, legato=0.95, kind='oboe')
    # メロディ1 ふたたび（フルート＋オーボエ）・最後は 頭へ もどる形
    mel1b = ' '.join(mel1.split()[:-7]) + ' D5/1 Bb4/1 C#5/1 E5/1 E5/2 C#5/1 A4/1'
    S.line('lead', 'reed', 24 * 4, mel1b, 0.75, transpose=12, legato=0.95, kind='flute')
    S.line('lead2', 'reed', 24 * 4, mel1b, 0.6, legato=0.95, kind='oboe')
    x = S.mix({'pizz': 0.75, 'bass': 0.8, 'pad': 0.55, 'perc': 0.8, 'shk': 1.6, 'harp': 0.75, 'cel': 1.3, 'lead': 0.95, 'lead2': 0.8},
              {'pizz': 0.25, 'bass': 0.1, 'pad': 0.4, 'perc': 0.25, 'shk': 0.15, 'harp': 0.5, 'cel': 0.6, 'lead': 0.45, 'lead2': 0.45},
              rev_time=2.8, rev_gain=0.45)
    return master(x, drive=1.3), 0.0


# =====================================================================
# (b) ボス戦：「影の王との決戦」 C マイナー・156 BPM・前奏 4小節＋ループ 40小節
#     金管の主題・16分の弦・ティンパニ／太鼓・ドラム。勇ましく、手に汗にぎる感じ
# =====================================================================
def boss():
    INTRO = 4
    S = Song(156, (INTRO + 40) * 4)
    o = INTRO * 4  # ループの頭（拍）
    # ---- 前奏：ティンパニのロール → 金管の一撃 → G で ためる ----
    for k in range(32):
        S.hit('timp', 'timpC', k * 0.25, 0.08 + 0.3 * k / 32)
    S.hit('perc', 'crash', 8, 0.9)
    S.hit('timp', 'taiko', 8, 1.0)
    for bt, d in ((8, 1.0), (9.5, 0.5), (10, 1.5)):
        for m in ('C3', 'G3', 'C4', 'Eb4', 'G4'):
            S.note('brass', 'brass', bt, d, m, 0.9, bright=0.8)
    S.note('lowb', 'lowbrass', 8, 3.5, 'C2', 0.9)
    for k in range(8):
        S.note('str', 'stacc', 12 + k * 0.5, 0.3, midi('G3') + [0, 7, 12, 14, 15, 17, 19, 23][k], 0.6 + k * 0.04)
    for m in ('G2', 'D3', 'G3', 'B3', 'D4'):
        S.note('brass', 'brass', 12, 3.5, m, 0.75, bright=0.5, att=0.4)
    for k in range(16):
        S.hit('drm', 'orchsnare', 12 + k * 0.25, 0.25 + 0.6 * k / 16)
    # ---- 本体（40小節） ----
    prog = ['Cm', 'Cm', 'Ab', 'Bb', 'Cm', 'Cm', 'Db', 'G',          # S1 リフ
            'Cm', 'Ab', 'Fm', 'G', 'Cm', 'Ab', 'Bb', 'G',            # S2 主題
            'Eb', 'Bb', 'Cm', 'Ab', 'Fm', 'Bb', 'Gsus4', 'G',        # S3 主題（高く）
            'Ab', 'Bb', 'Eb', 'Cm', 'Ab', 'Bb', 'Gsus4', 'G',        # S4 勇ましい橋
            'Cm', 'Db', 'Cm', 'Db', 'Ab', 'Bb', 'Bdim', 'G']         # S5 ためて もどる
    for bar, c in enumerate(prog):
        b0 = o + bar * 4
        root, tones = chord(c, 3)
        if root > midi('A3'):
            root -= 12; tones = [t - 12 for t in tones]
        sec = bar // 8
        # ベース（8分・ルートとオクターブ）
        bpat = [0, 0, 12, 0, 0, 12, 0, 7] if c not in ('Bdim',) else [0, 0, 12, 0, 0, 12, 0, 6]
        for k, off in enumerate(bpat):
            S.note('bass', 'bass', b0 + k * 0.5, 0.42, root - 12 + off, 0.95 if k % 2 == 0 else 0.75, bright=0.5)
        # チェロ（8分・ベースのオクターブ上・S1 と S5 だけ リフ）
        if sec in (0, 4):
            for k, off in enumerate([0, 0, 12, 0, 10 if 'm' in c else 7, 0, 7, 12] if c != 'Bdim' else [0, 0, 12, 0, 6, 0, 3, 12]):
                S.note('cello', 'stacc', b0 + k * 0.5, 0.4, root + off, 0.7, bright=0.3)
        # 16分の弦（バイオリン）
        hi = [t + 12 for t in tones[:3]]
        if sec != 3:
            pat = [hi[0], hi[2], hi[1] + 12 if False else hi[1], hi[2], hi[0] + 12, hi[2], hi[1], hi[2]] * 2
            for k, m in enumerate(pat):
                S.note('str', 'stacc', b0 + k * 0.25, 0.2, m, 0.55 if k % 4 else 0.75, bright=0.7)
        else:
            # 橋：長い弦の和音（大きく）
            for m in tones[:3]:
                S.note('legato', 'strings', b0, 4.0, m + 12, 0.6, bright=0.6, att=0.15)
                S.note('legato', 'strings', b0, 4.0, m + 24, 0.45, bright=0.6, att=0.15)
            for m in tones[:3]:
                S.note('choir', 'choir', b0, 4.0, m + 12, 0.7)
        # 金管のきざみ（S1・S5）
        if sec in (0, 4):
            for bt, d, v in ((0, 0.45, 0.9), (1.5, 0.45, 0.75), (3, 0.9, 0.85)):
                for m in tones[:3]:
                    S.note('brass', 'brass', b0 + bt, d, m + 12, v * (0.75 if sec == 4 else 1.0), bright=0.7)
                S.note('lowb', 'lowbrass', b0 + bt, d, root, v * 0.8)
        # 主題の伴奏：金管の和音（長め）
        if sec in (1, 2):
            for m in tones[:3]:
                S.note('brass2', 'brass', b0, 1.8, m + 12, 0.5, bright=0.3, att=0.06)
                S.note('brass2', 'brass', b0 + 2.5, 1.3, m + 12, 0.42, bright=0.3, att=0.06)
            S.note('lowb', 'lowbrass', b0, 3.8, root, 0.6)
        if sec == 3:
            S.note('lowb', 'lowbrass', b0, 3.8, root, 0.7)
        # ドラム
        if sec in (0, 1, 2, 3):
            for k in range(8):
                S.hit('drm', 'hat', b0 + k * 0.5, 0.7 if k % 2 == 0 else 0.45)
            S.hit('drm', 'kick', b0, 1.0); S.hit('drm', 'kick', b0 + 1.5, 0.8); S.hit('drm', 'kick', b0 + 2.5, 0.85)
            S.hit('drm', 'snare', b0 + 1, 0.9); S.hit('drm', 'snare', b0 + 3, 0.95)
            if bar % 4 == 3:
                for k in range(4):
                    S.hit('drm', 'snare', b0 + 3 + k * 0.25, 0.5 + 0.12 * k)
        else:  # S5：太鼓とティンパニで ためる
            S.hit('timp', 'taiko', b0, 1.0); S.hit('timp', 'taiko', b0 + 1.5, 0.7); S.hit('timp', 'taiko', b0 + 2, 0.85)
            S.hit('timp', 'timpC' if root % 12 in (0, 1, 8) else 'timpG', b0 + 3, 0.7)
            S.hit('drm', 'kick', b0, 0.8)
            for k in range(8):
                S.hit('drm', 'hat', b0 + k * 0.5, 0.35)
        if bar % 8 == 0:
            S.hit('perc', 'crash', b0, 0.8)
        if sec in (1, 2, 3) and bar % 2 == 0:
            S.hit('timp', 'taiko', b0, 0.6)
    # S5 の最後：スネアのロールで S1 へ
    for k in range(32):
        S.hit('drm', 'orchsnare', o + 38 * 4 + k * 0.25, 0.2 + 0.7 * k / 32)
    for k in range(8):
        S.hit('timp', 'timpG', o + 39 * 4 + k * 0.5, 0.4 + 0.07 * k)
    # ---- 主題（S2：ホルン → S3：トランペット）----
    th1 = ('G4/1.5 C5/.5 D5/.5 Eb5/1.5 '
           'Eb5/1 D5/.5 C5/.5 Ab4/2 '
           'F4/.5 G4/.5 Ab4/1 C5/1 F5/1 '
           'D5/3 B4/.5 D5/.5 '
           'G4/1.5 C5/.5 D5/.5 Eb5/1 F5/.5 '
           'G5/2 F5/.5 Eb5/.5 C5/1 '
           'D5/1 F5/1 Bb5/1 Ab5/.5 G5/.5 '
           'G5/2.5 F5/.5 D5/.5 B4/.5')
    S.line('lead', 'brass', o + 8 * 4, th1, 0.95, legato=0.92, bright=0.55)
    S.line('lead', 'brass', o + 8 * 4, th1, 0.6, transpose=-12, legato=0.92, bright=0.4)
    th2 = ('Bb5/1.5 G5/.5 Eb5/1 G5/1 '
           'F5/1.5 D5/.5 Bb4/1 D5/1 '
           'Eb5/1 G5/1 C6/1.5 Bb5/.5 '
           'Ab5/2 G5/1 Eb5/1 '
           'F5/1 Ab5/1 C6/1 Ab5/.5 F5/.5 '
           'D6/1.5 C6/.5 Bb5/1 F5/1 '
           'C6/2 Bb5/.5 C6/.5 D6/1 '
           'B5/2 G5/1 D5/1')
    S.line('lead', 'brass', o + 16 * 4, th2, 0.95, legato=0.92, bright=0.85)
    S.line('lead', 'brass', o + 16 * 4, th2, 0.7, transpose=-12, legato=0.92, bright=0.5)
    S.line('lead2', 'strings', o + 16 * 4, th2, 0.5, transpose=12, legato=0.98, bright=0.7, att=0.03)
    # S4：弦とホルンの 勇ましい歌
    th3 = ('C5/2 Eb5/2 D5/2 F5/1 Bb5/1 G5/3 Bb5/1 G5/2 Eb5/2 '
           'Ab5/2 C6/1 Ab5/1 Bb5/2 F5/1 D5/1 C6/3 Bb5/1 B5/4')
    S.line('lead', 'brass', o + 24 * 4, th3, 0.9, legato=0.97, bright=0.7, att=0.08)
    S.line('lead2', 'strings', o + 24 * 4, th3, 0.7, legato=1.0, bright=0.8, att=0.05)
    S.line('lead2', 'strings', o + 24 * 4, th3, 0.5, transpose=-12, legato=1.0, bright=0.5, att=0.05)
    # S5：低い金管の動機（C–Eb–D）を くりかえして高めていく
    for k in range(4):
        b0 = o + (32 + k * 2) * 4
        tr = [0, 1, 0, 1][k]
        S.line('lead', 'brass', b0, 'C4/1.5 Eb4/1.5 D4/1 C4/4' if tr == 0 else 'Db4/1.5 F4/1.5 Eb4/1 Db4/4', 0.75 + 0.05 * k, legato=0.9, bright=0.4)
    S.line('lead', 'brass', o + 36 * 4, 'C5/2 Eb5/2 D5/2 F5/2 F5/2 Ab5/2 G5/4', 0.9, legato=0.95, bright=0.8)
    x = S.mix({'bass': 0.6, 'cello': 0.6, 'str': 0.8, 'legato': 0.55, 'choir': 0.8, 'brass': 0.65, 'brass2': 0.45, 'lowb': 0.6,
               'drm': 0.55, 'timp': 0.5, 'perc': 0.6, 'lead': 0.9, 'lead2': 0.55},
              {'bass': 0.05, 'cello': 0.15, 'str': 0.25, 'legato': 0.4, 'choir': 0.5, 'brass': 0.3, 'brass2': 0.3, 'lowb': 0.15,
               'drm': 0.12, 'timp': 0.35, 'perc': 0.3, 'lead': 0.35, 'lead2': 0.4},
              rev_time=2.2, rev_gain=0.4, wrap_at=INTRO * 4 * 60 / 156)
    return master(x, drive=2.0), INTRO * 4 * 60 / 156


# =====================================================================
# (c) キュッポのおふろ：「あわあわ バスタイム」 F メジャー・126 BPM・32小節（60.95 秒）
#     マリンバ・口笛・ウクレレ風・グロッケン・あわの音。はずむ、明るい
# =====================================================================
def bath():
    S = Song(126, 32 * 4)
    prog = ['F', 'Am', 'Bb', 'C', 'F', 'Am', 'Gm', 'C',
            'Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'Gm7', 'C7',
            'F', 'Am', 'Bb', 'C', 'F', 'Am', 'Gm|C', 'F',
            'Bb', 'C', 'Am', 'Dm', 'Gm', 'C', 'Bb|C', 'C7']
    for bar, cc in enumerate(prog):
        b0 = bar * 4
        sec = bar // 8
        halves = cc.split('|')
        for h, c in enumerate(halves):
            span = 4 / len(halves)
            hb = b0 + h * span
            root, tones = chord(c, 3)
            if root > midi('E3'):
                root -= 12; tones = [t - 12 for t in tones]
            # ウクレレ風：うら拍のきざみ（ちゃっ・ちゃっ）
            for k in range(int(span)):
                for j, m in enumerate(sorted(t + 12 for t in tones[:4])):
                    S.note('uke', 'pluck', hb + k + 0.5 + j * 0.012, 0.3, m, 0.5)
            # はずむベース（1拍目・2.5拍目・3拍目）
            if span == 4:
                pts = ((0, 0, 0.9), (1.5, 7, 0.6), (2, 12, 0.75), (3, 7, 0.7))
            else:
                pts = ((0, 0, 0.9), (1, 7, 0.7))
            for bt, off, v in pts:
                S.note('bass', 'pickbass', hb + bt, 0.45, root - 12 + off + (12 if root < midi('C3') else 0), v)
        # ドラム：やわらかいキック・クラップ・シェイカー
        S.hit('drm', 'softkick', b0, 0.9); S.hit('drm', 'softkick', b0 + 2, 0.8)
        if sec != 1 or bar % 2:
            S.hit('drm', 'clap', b0 + 1, 0.55); S.hit('drm', 'clap', b0 + 3, 0.6)
        for k in range(8):
            S.hit('shk', 'shaker', b0 + k * 0.5, 0.6 if k % 2 else 0.35)
        if bar % 4 == 3:
            S.hit('drm', 'rim', b0 + 3.5, 0.8); S.hit('drm', 'rim', b0 + 3.75, 0.6)
        # あわの音（ときどき）
        if bar % 2 == 1:
            for k, bt in enumerate((2.75, 3.0, 3.25)):
                S.hit('fx', 'bubble', b0 + bt, 0.5 + 0.1 * k)
    melA = ('C5/.5 F5/.5 r/.5 F5/.5 A5/1 G5/.5 F5/.5 '
            'E5/.5 C5/.5 r/.5 E5/.5 A5/1.5 r/.5 '
            'D5/.5 F5/.5 r/.5 Bb5/.5 A5/.5 G5/.5 F5/.5 D5/.5 '
            'E5/1.5 G5/.5 C5/2 '
            'C5/.5 F5/.5 r/.5 F5/.5 A5/1 C6/.5 A5/.5 '
            'G5/.5 E5/.5 r/.5 C5/.5 E5/1 A5/1 ')
    melA1 = melA + 'Bb5/.5 A5/.5 G5/.5 F5/.5 D5/1 E5/1 G5/2 r/1 C5/.5 D5/.5'
    melA2 = melA + 'Bb5/.5 A5/.5 G5/.5 F5/.5 E5/1 G5/1 F5/2 r/2'
    S.line('mar', 'marimba', 0, melA1, 0.85, legato=0.9)
    S.line('mar', 'marimba', 16 * 4, melA2, 0.85, legato=0.9)
    S.line('glk', 'glock', 16 * 4, melA2, 0.5, transpose=12)
    melB = ('F5/1.5 E5/.5 D5/1 A4/1 Bb4/1.5 C5/.5 D5/2 C5/1.5 A4/.5 F4/1 A4/1 G4/3 r/1 '
            'F5/1.5 E5/.5 D5/1 F5/1 A5/1.5 G5/.5 F5/1 D5/1 Bb5/1 A5/1 G5/1 F5/1 E5/2 G5/1 Bb5/1')
    S.line('wh', 'whistle', 8 * 4, melB, 0.8, legato=0.93)
    S.line('mar', 'marimba', 8 * 4, melB, 0.35, transpose=-12, legato=0.9)
    melC = ('D6/.5 C6/.5 Bb5/.5 A5/.5 Bb5/1 F5/1 E5/.5 F5/.5 G5/.5 A5/.5 G5/2 '
            'C6/.5 B5/.5 A5/.5 G5/.5 A5/1 E5/1 F5/.5 G5/.5 A5/.5 Bb5/.5 A5/2 '
            'Bb5/1 G5/1 D5/1 G5/1 C6/1 G5/1 E5/1 C5/1 D5/1 F5/1 E5/1 G5/1 Bb5/1 A5/.5 G5/.5 E5/1 C5/1')
    S.line('mar', 'marimba', 24 * 4, melC, 0.8, legato=0.9)
    S.line('wh', 'whistle', 24 * 4, melC, 0.35, transpose=-12, legato=0.9)
    # キラッ（区切り）
    for bar in (7, 15, 23, 31):
        S.line('glk', 'glock', bar * 4 + 2, 'C6/.25 F6/.25 A6/.25 C7/.25', 0.4)
    x = S.mix({'uke': 0.6, 'bass': 0.6, 'drm': 0.6, 'shk': 1.4, 'fx': 0.8, 'mar': 1.0, 'glk': 0.9, 'wh': 0.8},
              {'uke': 0.15, 'bass': 0.05, 'drm': 0.1, 'shk': 0.1, 'fx': 0.4, 'mar': 0.25, 'glk': 0.4, 'wh': 0.3},
              rev_time=1.6, rev_gain=0.35)
    return master(x, drive=1.4), 0.0


# =====================================================================
# (d) 脳トレ：「しずかな 集中」 A マイナー（エオリアン）・100 BPM・32小節（76.8 秒）
#     エレピの和音・やわらかいマレットの 8分アルペジオ・低いベース・小さな時計のきざみ
# =====================================================================
def focus():
    S = Song(100, 32 * 4)
    A = ['Am9', 'Fmaj7', 'Cmaj7', 'Gadd9']
    B = ['Dm9', 'Am9', 'Fmaj7', 'Esus4', 'Dm9', 'Am9', 'Bbmaj7', 'Esus4']
    prog = A + A + B + A + A + B
    for bar, c in enumerate(prog):
        b0 = bar * 4
        root, tones = chord(c, 3)
        if root > midi('E3'):
            root -= 12; tones = [t - 12 for t in tones]
        sec = bar // 8
        # エレピ：2拍目うらに そっと
        voic = sorted(set(t + 12 for t in tones[1:]))
        for m in voic:
            S.note('ep', 'ep', b0, 1.8, m, 0.45)
            S.note('ep', 'ep', b0 + 2.5, 1.3, m, 0.32)
        # マレットのアルペジオ（8分・上がって下がる）
        up = sorted(t + 24 for t in tones[:4])
        arp = up + up[::-1]
        arp = (arp * 2)[:8]
        if sec >= 1:
            for k, m in enumerate(arp):
                S.note('mal', 'mallet', b0 + k * 0.5, 0.5, m, 0.42 if k % 2 == 0 else 0.3)
        # ベース
        S.note('bass', 'pickbass', b0, 2.5, root - 12, 0.75)
        S.note('bass', 'pickbass', b0 + 2.5, 1.2, root - 12 + (7 if 'sus' not in c else 7), 0.5)
        # パッド
        for m in tones[:3]:
            S.note('pad', 'pad', b0, 4.0, m + 12, 0.5)
        # 時計のきざみ（8分）＋ やわらかいキック
        if sec in (1, 2, 3):
            for k in range(8):
                S.hit('tk', 'tick', b0 + k * 0.5, 0.7 if k % 2 == 0 else 0.4)
            S.hit('drm', 'softkick', b0, 0.6)
            S.hit('drm', 'softkick', b0 + 2.5, 0.35)
            S.hit('drm', 'rim', b0 + 3, 0.5)
    # ベルの しずかな ふし（3つめのまとまりだけ・長い音）
    S.line('bell', 'celesta', 16 * 4, 'r/2 E6/2 D6/2 C6/2 A5/4 r/2 B5/1 C6/1 '
           'B5/4 r/2 E6/2 D6/2 F6/2 E6/4', 0.5)
    S.line('bell', 'celesta', 24 * 4, 'r/2 C6/2 B5/2 G5/2 A5/6 r/2 r/2 G5/2 A5/2 C6/2 B5/4 r/4', 0.45)
    x = S.mix({'ep': 0.8, 'mal': 1.1, 'bass': 0.7, 'pad': 0.5, 'tk': 1.3, 'drm': 0.8, 'bell': 1.4},
              {'ep': 0.35, 'mal': 0.45, 'bass': 0.05, 'pad': 0.5, 'tk': 0.15, 'drm': 0.15, 'bell': 0.6},
              rev_time=3.0, rev_gain=0.45)
    return master(x, drive=1.2), 0.0


TRACKS = {'dungeon': dungeon, 'boss': boss, 'bath': bath, 'focus': focus}

if __name__ == '__main__':
    for name in sys.argv[1:] or TRACKS:
        t0 = time.time()
        x, intro = TRACKS[name]()
        write_wav(os.path.join(OUT, name + '.wav'), x)
        with open(os.path.join(OUT, name + '.txt'), 'w') as f:
            f.write('%.6f %.6f\n' % (len(x) / SR, intro))
        print(name, '%.2fs' % (len(x) / SR), 'intro %.3f' % intro, 'render %.1fs' % (time.time() - t0), flush=True)
