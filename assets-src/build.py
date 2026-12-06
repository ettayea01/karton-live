#!/usr/bin/env python3
"""Assemble the upgraded index.html: user's character images + expression system."""
import base64, json, os, re, sys

ROOT = os.path.expanduser('~/workspace/karton-live')
SRC = os.path.join(ROOT, 'assets-src')
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
cfg = json.load(open(os.path.join(SRC, 'config.json')))

def b64(path):
    return 'data:image/png;base64,' + base64.b64encode(open(path, 'rb').read()).decode()

def rep(old, new, cnt=1):
    global html
    assert html.count(old) == cnt, 'anchor count %d != %d for: %s' % (html.count(old), cnt, old[:70])
    html = html.replace(old, new)

# ---------- 1. CSS for expression buttons ----------
rep('  .hidden { display: none !important; }',
    '  .btn.expr { padding: 8px 14px; min-height: 40px; font-size: 0.92rem; }\n'
    '  .btn.expr.sel { background: #111827; color: #fff; }\n'
    '  .hidden { display: none !important; }')

# ---------- 2. face patch gradient ----------
rep('    </defs>',
    '      <radialGradient id="facePatchGrad" cx="0.5" cy="0.5" r="0.5">\n'
    '        <stop offset="0" stop-color="#FDFDFB" stop-opacity="1"/>\n'
    '        <stop offset="0.72" stop-color="#FDFDFB" stop-opacity="1"/>\n'
    '        <stop offset="1" stop-color="#FDFDFB" stop-opacity="0"/>\n'
    '      </radialGradient>\n'
    '    </defs>')

# ---------- 3. character group: image + overlays ----------
i0 = html.index('    <!-- ======== CHARACTER ======== -->')
i1 = html.index('    <!-- ======== DESK ======== -->')
new_char = '''    <!-- ======== CHARACTER (user's own image + mouth/blink overlays) ======== -->
    <g id="charGroup">
      <g id="headGroup">
        <image id="charImg" x="0" y="0" width="10" height="10" href=""/>
        <ellipse id="mouthPatch" cx="640" cy="408" rx="60" ry="40" fill="url(#facePatchGrad)"/>
        <g id="mouth" transform="translate(640,408)">
          <path id="mouthOuter" d="M-23 0 Q0 6 23 0" fill="none" stroke="#141414" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
          <ellipse id="tongue" cx="0" cy="20" rx="13" ry="7" fill="#C9C9C9" style="display:none"/>
          <path id="teethL" d="" fill="#FFFFFF" stroke="#141414" stroke-width="1.6"/>
          <path id="teethU" d="" fill="#FFFFFF" stroke="#141414" stroke-width="1.6"/>
        </g>
        <g id="lidL" style="display:none"></g>
        <g id="lidR" style="display:none"></g>
      </g>
    </g>

'''
html = html[:i0] + new_char + html[i1:]

# ---------- 4. drop the old drawn forearms (belonged to the old character) ----------
i0 = html.index('    <!-- forearms resting on the desk, hands toward the front edge -->')
i1 = html.index('    <!-- microphone (left of desk) -->')
html = html[:i0] + html[i1:]

# ---------- 5. expression buttons row ----------
rep('    <button class="btn on hidden" id="btnStopRec" type="button">⏹ وقف</button>\n  </div>',
    '    <button class="btn on hidden" id="btnStopRec" type="button">⏹ وقف</button>\n  </div>\n'
    '  <div class="controls" id="exprRow">\n'
    '    <button class="btn alt expr sel" id="btnExpr0" type="button">عادي</button>\n'
    '    <button class="btn alt expr" id="btnExpr1" type="button">حزين</button>\n'
    '    <button class="btn alt expr" id="btnExpr2" type="button">كيبكي</button>\n'
    '    <button class="btn alt expr" id="btnExpr3" type="button">مصدوم</button>\n'
    '    <button class="btn alt expr" id="btnExpr4" type="button">قلقان</button>\n'
    '    <button class="btn alt expr" id="btnExpr5" type="button">تعبان</button>\n'
    '    <button class="btn alt expr" id="btnExpr6" type="button">كيمسح دمعة</button>\n'
    '  </div>')

# ---------- 6. hand-drawn B&W mouth shapes ----------
new_shapes = '''  var SHAPES = {
    closed: { outer: 'M-23 0 Q0 6 23 0', fill: 'none', stroke: '#141414', teethU: '', teethL: '', tongue: false },
    A: { outer: 'M-22 -18 Q0 -25 22 -18 Q28 5 17 26 Q0 35 -17 26 Q-28 5 -22 -18 Z', fill: '#161616', stroke: '#161616',
         teethU: 'M-22 -18 Q0 -25 22 -18 L19 -6 Q0 -13 -19 -6 Z', teethL: 'M-12 25 Q0 30 12 25 L10 18 Q0 23 -10 18 Z', tongue: true },
    E: { outer: 'M-32 -8 Q0 -15 32 -8 Q34 5 0 11 Q-34 5 -32 -8 Z', fill: '#161616', stroke: '#161616',
         teethU: 'M-32 -8 Q0 -15 32 -8 L30 1 Q0 -5 -30 1 Z', teethL: '', tongue: false },
    I: { outer: 'M-35 -4 Q0 -9 35 -4 Q36 4 0 8 Q-36 4 -35 -4 Z', fill: '#161616', stroke: '#161616',
         teethU: 'M-35 -4 Q0 -9 35 -4 L35 2 Q0 -3 -35 2 Z', teethL: '', tongue: false },
    O: { outer: 'M-14 0 C-15 -10 -8 -17 0 -17 C8 -17 15 -10 14 0 C15 10 8 17 0 17 C-8 17 -15 10 -14 0 Z', fill: '#161616', stroke: '#161616',
         teethU: '', teethL: '', tongue: true },
    U: { outer: 'M-8 0 C-8 -6 -4 -9 0 -9 C4 -9 8 -6 8 0 C8 6 4 9 0 9 C-4 9 -8 6 -8 0 Z', fill: '#161616', stroke: '#161616',
         teethU: '', teethL: '', tongue: false },
    F: { outer: 'M-20 -5 Q0 -10 20 -5 Q21 6 0 10 Q-21 6 -20 -5 Z', fill: '#161616', stroke: '#161616',
         teethU: 'M-20 -5 Q0 -10 20 -5 L20 3 Q0 0 -20 3 Z', teethL: '', tongue: false }
  };'''
html, n = re.subn(r'  var SHAPES = \{.*?\n  \};', lambda m: new_shapes, html, count=1, flags=re.S)
assert n == 1, 'SHAPES block not replaced'

# ---------- 7. setMouth: per-expression anchor/scale + closed-shape override ----------
new_setmouth = '''  function setMouth(v, vol) {
    if (v !== shownViseme) {
      shownViseme = v;
      var s = SHAPES[v] || SHAPES.closed;
      var outerD = s.outer;
      if (v === 'closed' && EXPRS[curExpr].closedD) outerD = EXPRS[curExpr].closedD;
      outerEl.setAttribute('d', outerD);
      outerEl.setAttribute('fill', s.fill);
      outerEl.setAttribute('stroke', s.stroke);
      teethUEl.setAttribute('d', s.teethU);
      teethLEl.setAttribute('d', s.teethL);
      tongueEl.style.display = s.tongue ? '' : 'none';
      if (v === 'O') { tongueEl.setAttribute('cy', 9); tongueEl.setAttribute('rx', 7); tongueEl.setAttribute('ry', 4); }
      else { tongueEl.setAttribute('cy', 20); tongueEl.setAttribute('rx', 13); tongueEl.setAttribute('ry', 7); }
    }
    var sc = v === 'closed' ? 1 : 0.62 + 0.5 * Math.min(1, vol);
    mouthEl.setAttribute('transform', 'translate(' + mouthBase.x + ',' + mouthBase.y + ') scale(' + mouthBase.k + ',' + (mouthBase.k * sc).toFixed(3) + ')');
  }'''
html, n = re.subn(r'  function setMouth\(v, vol\) \{.*?\n  \}(?=\n\n  /\* ---------- audio engine)',
                  lambda m: new_setmouth, html, count=1, flags=re.S)
assert n == 1, 'setMouth not replaced'

# ---------- 8. EXPRS config + switching ----------
def entry(key, png, closed_d, use_pupils):
    c = cfg[key]
    lids = []
    if use_pupils:
        for p in c['pupils_stage']:
            lids.append(dict(x=p['x'], y=p['y'], rx=round(p['r'] * 2.0 + 4, 1), ry=round(p['r'] * 1.4 + 3, 1)))
    return dict(img=b64(os.path.join(SRC, png)), x=c['stage']['x'], y=c['stage']['y'],
                w=c['stage']['w'], h=c['stage']['h'], mx=c['mouth_stage']['x'], my=c['mouth_stage']['y'],
                k=c['mouth_stage']['k'], patchRx=c['patch']['rx'], patchRy=c['patch']['ry'],
                lids=lids, closedD=closed_d)

FROWN = 'M-23 6 Q0 -10 23 6'
WAVY = 'M-24 0 Q-16 -7 -8 0 Q0 7 8 0 Q16 -7 24 0'
exprs = [
    entry('main', 'character.png', None, True),
    entry('expr1', 'expr1.png', FROWN, True),
    entry('expr2', 'expr2.png', None, False),   # eyes closed crying: no blink
    entry('expr3', 'expr3.png', None, True),
    entry('expr4', 'expr4.png', None, True),
    entry('expr5', 'expr5.png', WAVY, False),   # half-closed eyes: no blink overlay
    entry('expr6', 'expr6.png', None, True),    # one visible pupil (other eye is under his hand)
]
exprs_js = '  var EXPRS = ' + json.dumps(exprs, ensure_ascii=False) + ';\n'
switch_js = '''
  var curExpr = 0, mouthBase = { x: 640, y: 408, k: 1 }, lidPivots = [];
  var charImg = $('charImg'), patchEl = $('mouthPatch');
  function lidContent(p) {
    return '<ellipse cx="' + p.x + '" cy="' + p.y + '" rx="' + p.rx + '" ry="' + p.ry + '" fill="#FDFDFB"/>' +
      '<path d="M' + (p.x - p.rx * 0.78).toFixed(1) + ' ' + p.y + ' Q' + p.x + ' ' + (p.y + p.ry * 1.05).toFixed(1) + ' ' + (p.x + p.rx * 0.78).toFixed(1) + ' ' + p.y + '" fill="none" stroke="#141414" stroke-width="3.4" stroke-linecap="round"/>';
  }
  function setExpression(i) {
    curExpr = i;
    var e = EXPRS[i];
    charImg.setAttribute('href', e.img);
    charImg.setAttribute('x', e.x); charImg.setAttribute('y', e.y);
    charImg.setAttribute('width', e.w); charImg.setAttribute('height', e.h);
    patchEl.setAttribute('cx', e.mx); patchEl.setAttribute('cy', e.my);
    patchEl.setAttribute('rx', e.patchRx); patchEl.setAttribute('ry', e.patchRy);
    mouthBase = { x: e.mx, y: e.my, k: e.k };
    shownViseme = '';
    lidPivots = e.lids || [];
    var gL = $('lidL'), gR = $('lidR');
    gL.style.display = lidPivots.length > 0 ? '' : 'none';
    gR.style.display = lidPivots.length > 1 ? '' : 'none';
    if (lidPivots.length > 0) gL.innerHTML = lidContent(lidPivots[0]);
    if (lidPivots.length > 1) gR.innerHTML = lidContent(lidPivots[1]);
    for (var b = 0; b < 7; b++) $('btnExpr' + b).classList.toggle('sel', b === i);
  }
  for (var eb = 0; eb < 7; eb++) (function (idx) {
    $('btnExpr' + idx).addEventListener('click', function () { setExpression(idx); });
  })(eb);
  setExpression(0);
'''
rep('\n  /* ---------- audio engine ---------- */', '\n' + exprs_js + switch_js + '\n  /* ---------- audio engine ---------- */')

# ---------- 9. blink: per-expression pivots ----------
rep("""  function lidScale(path, cx, s) {
    path.setAttribute('transform', 'translate(' + cx + ' 277) scale(1 ' + s.toFixed(3) + ') translate(' + (-cx) + ' -277)');
  }""",
    """  function lidScale(el, cx, cy, s) {
    el.setAttribute('transform', 'translate(' + cx + ' ' + cy + ') scale(1 ' + s.toFixed(3) + ') translate(' + (-cx) + ' ' + (-cy) + ')');
  }""")
rep("""    lidScale(lidL, 600, lidS);
    lidScale(lidR, 680, lidS);""",
    """    var lidVis = blinkStart >= 0;
    if (lidPivots.length > 0) { lidL.style.display = lidVis ? '' : 'none'; if (lidVis) lidScale(lidL, lidPivots[0].x, lidPivots[0].y, lidS); }
    if (lidPivots.length > 1) { lidR.style.display = lidVis ? '' : 'none'; if (lidVis) lidScale(lidR, lidPivots[1].x, lidPivots[1].y, lidS); }""")

rep("      else lidS = 0.02 + 0.98 * Math.sin(Math.PI * p);",
    "      else lidS = Math.max(0.06, Math.sin(Math.PI * p));")

rep("""  var recorder = null, recChunks = [], recRAF = 0, recImgBusy = false;""",
    """  var recorder = null, recChunks = [], recRAF = 0, recImgBusy = false, recMime = 'video/webm';""")
rep("""      var rec = null;
      try { rec = new MediaRecorder(stream, { mimeType: 'video/webm' }); }
      catch (e) { rec = new MediaRecorder(stream); }""",
    """      var rec = null;
      recMime = 'video/webm';
      var cands = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp9,opus', 'video/webm'];
      for (var ci = 0; ci < cands.length; ci++) {
        if (window.MediaRecorder && MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(cands[ci])) { recMime = cands[ci]; break; }
      }
      try { rec = new MediaRecorder(stream, { mimeType: recMime }); }
      catch (e) { rec = new MediaRecorder(stream); recMime = rec.mimeType || recMime; }""")
rep("""      var blob = new Blob(recChunks, { type: 'video/webm' });""",
    """      var isMp4 = recMime.indexOf('mp4') >= 0;
      var blob = new Blob(recChunks, { type: recMime.split(';')[0] });""")
rep("""      a.download = 'karton.webm';""",
    """      a.download = isMp4 ? 'karton.mp4' : 'karton.webm';""")
rep("""      setStatus('تحمل التسجيل');""",
    """      setStatus(isMp4 ? 'تحمل التسجيل (MP4)' : 'تحمل التسجيل (WebM)');""")

open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html written:', len(html.encode('utf-8')), 'bytes')
