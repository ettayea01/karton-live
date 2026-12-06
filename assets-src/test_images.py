#!/usr/bin/env python3
"""Processing assertions for the character/expression PNGs + built HTML config."""
import json, os, re, sys
import numpy as np
from PIL import Image

SRC = os.path.expanduser('~/workspace/karton-live/assets-src')
ROOT = os.path.expanduser('~/workspace/karton-live')
cfg = json.load(open(os.path.join(SRC, 'config.json')))
fails = []

def check(cond, msg):
    print(('  OK  ' if cond else ' FAIL ') + msg)
    if not cond:
        fails.append(msg)

expect_pupils = {'main': 2, 'expr1': 2, 'expr2': 0, 'expr3': 2, 'expr4': 2, 'expr5': 2, 'expr6': 1}
files = {'main': 'character.png', 'expr1': 'expr1.png', 'expr2': 'expr2.png', 'expr3': 'expr3.png',
         'expr4': 'expr4.png', 'expr5': 'expr5.png', 'expr6': 'expr6.png'}
for key, fn in files.items():
    im = Image.open(os.path.join(SRC, fn))
    a = np.asarray(im)
    c = cfg[key]
    print(key, fn, im.size)
    check(im.mode == 'RGBA' and a.shape[2] == 4, 'has alpha channel')
    corners = [a[0, 0, 3], a[0, -1, 3], a[-1, 0, 3], a[-1, -1, 3]]
    check(max(corners) < 10, 'corners transparent %s' % corners)
    mo = c['mouth']
    check(mo is not None, 'mouth detected')
    fx, fy = int(mo['cx']), int(mo['cy'] - 40)
    check(a[fy, fx, 3] > 200, 'face-centre pixel opaque (alpha=%d at %d,%d)' % (a[fy, fx, 3], fx, fy))
    check(len(c['pupils']) == expect_pupils[key],
          'pupils detected = %d (expected %d)' % (len(c['pupils']), expect_pupils[key]))
    check(0 < c['stage']['x'] < 1280 and c['stage']['bottom'] > 606,
          'stage placement sane (x=%.0f bottom=%.0f, desk line 606)' % (c['stage']['x'], c['stage']['bottom']))

# built HTML: EXPRS lids per expression (expr2 closed eyes + expr5 half-closed => blink off)
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
m = re.search(r'var EXPRS = (\[.*?\]);\n', html, re.S)
check(m is not None, 'EXPRS config present in built HTML')
if m:
    exprs = json.loads(m.group(1))
    check(len(exprs) == 7, 'EXPRS has 7 entries')
    lids = [len(e['lids']) for e in exprs]
    check(lids == [2, 2, 0, 2, 2, 0, 1], 'lids per expression = %s (expected [2,2,0,2,2,0,1])' % lids)
    check(all(e['img'].startswith('data:image/png;base64,') for e in exprs), 'all images embedded as data URIs')
    check(all(abs(e['mx'] - 640) < 0.01 and abs(e['my'] - 408) < 0.01 for e in exprs), 'all mouths anchored at (640,408)')
    check(exprs[1]['closedD'] is not None and exprs[5]['closedD'] is not None, 'frown/wavy closed shapes set for expr1/expr5')
check('moulguide' not in html.lower(), 'no "moulguide" string in built HTML')
check('F7DCBE' not in html, 'old drawn character colours fully removed')

print('RESULT:', 'ALL PASS' if not fails else '%d FAILURES' % len(fails))
sys.exit(1 if fails else 0)
