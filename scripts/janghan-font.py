#!/usr/bin/env python3
"""Subset Noto Serif CJK KR to what the 長恨 edition needs beyond the site's Noto Serif KR web font:
the conjoining Old-Hangul jamo (with the GSUB features that join them) and any character in
src/data/jh/*.json that the fontsource subsets lack. Prints the unicode-range for tokens.css.

Usage: python3 scripts/janghan-font.py <dir with NotoSerifCJKkr-{Regular,Bold}.otf>
Needs: pip install fonttools brotli. Re-run whenever the edition data gains new characters.
"""
import glob, os, subprocess, sys
from fontTools.ttLib import TTFont

SRC = sys.argv[1]
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAMO = 'U+1100-11FF,U+A960-A97F,U+D7B0-D7FF'
text = ''.join(open(f, encoding='utf-8').read() for f in glob.glob(W + '/src/data/jh/*.json'))
have = set()
for f in glob.glob(W + '/node_modules/@fontsource/noto-serif-kr/files/*-400-normal.woff2'):
    have |= set(TTFont(f).getBestCmap())
full = TTFont(f'{SRC}/NotoSerifCJKkr-Regular.otf').getBestCmap()
missing = sorted({c for c in text if ord(c) > 0x2E7F and ord(c) not in have})
assert all(ord(c) in full for c in missing), 'no glyph even in the full font: ' + ''.join(c for c in missing if ord(c) not in full)
uni = JAMO + ''.join(',U+%04X' % ord(c) for c in missing)
for w, n in (('Regular', 400), ('Bold', 700)):
    out = f'{W}/public/fonts/jh-old-hangul-{n}.woff2'
    subprocess.check_call([sys.executable, '-m', 'fontTools.subset', f'{SRC}/NotoSerifCJKkr-{w}.otf', '--unicodes=' + uni,
                           '--layout-features=ccmp,ljmo,vjmo,tjmo,locl', '--flavor=woff2', '--no-hinting', '--desubroutinize', '--output-file=' + out])
    print(out, os.path.getsize(out))
print('unicode-range:', uni.replace(',', ', '))
