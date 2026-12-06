#!/usr/bin/env python3
"""Karton Live image pipeline v2:
- remove the fake checkerboard (border-connected flood over light pixels)
- sheet: separate the 6 poses as connected alpha components (robust to row overlap)
- crop, detect mouth blob + pupils, estimate head height (chin via row-width collapse)
- compute stage (1280x720) placement: all poses anchored by mouth at (640,408),
  scaled so head height is consistent (HEAD_TARGET stage units)
Outputs: character.png, expr1..6.png, config.json, preview_*.png
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SRC_MAIN = os.path.expanduser('~/workspace/user/media_library/image/Gemini_Generated_Image_n2f955n2f955n2f9.jpeg')
SRC_SHEET = os.path.expanduser('~/workspace/user/media_library/image/Gemini_Generated_Image_gf9hivgf9hivgf9h.jpeg')
OUT = os.path.expanduser('~/workspace/karton-live/assets-src')
os.makedirs(OUT, exist_ok=True)

PASS_MIN = 175
DARK_MAX = 115
HEAD_TARGET = 320.0
MOUTH_STAGE = (640.0, 408.0)
S8 = np.ones((3, 3), int)

def checker_alpha(rgb):
    """Binary alpha (character = True) after removing border-connected light regions + despeckle."""
    light = rgb.min(axis=2) > PASS_MIN
    lab, _ = ndimage.label(light, structure=S8)
    border = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]]))) - {0}
    alpha = ~np.isin(lab, list(border))
    lab2, _ = ndimage.label(alpha, structure=S8)
    if lab2.max() > 0:
        sizes = ndimage.sum(alpha, lab2, range(1, lab2.max() + 1))
        keep = np.zeros(lab2.max() + 1, bool)
        keep[1:] = sizes >= 20
        keep[int(np.argmax(sizes)) + 1] = True
        alpha = keep[lab2]
    return alpha

def feather(alpha_bin):
    a = ndimage.gaussian_filter(alpha_bin.astype(np.float32), 0.7)
    return np.clip(a, 0, 1)

def comps(mask):
    lab, _ = ndimage.label(mask, structure=S8)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl
        area = int((lab[sl] == i).sum())
        w, h = xs.stop - xs.start, ys.stop - ys.start
        out.append(dict(area=area, x0=xs.start, x1=xs.stop, y0=ys.start, y1=ys.stop,
                        w=w, h=h, cx=(xs.start + xs.stop) / 2, cy=(ys.start + ys.stop) / 2,
                        fill=area / (w * h)))
    return out

def detect(rgba):
    rgb = rgba[:, :, :3].astype(int)
    alpha = rgba[:, :, 3] > 128
    H, W = alpha.shape
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    dark = (lum < DARK_MAX) & alpha
    cs = comps(dark)

    # ---- pupils: solid dark dots in the upper face ----
    cand = [c for c in cs if 8 <= c['w'] <= 34 and 8 <= c['h'] <= 34 and c['area'] >= 60
            and c['fill'] >= 0.45 and 0.10 * H <= c['cy'] <= 0.45 * H]
    pupils, best = [], None
    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            a, b = cand[i], cand[j]
            if abs(a['cy'] - b['cy']) <= 16 and abs(a['cx'] - b['cx']) >= 0.08 * W:
                score = min(a['area'], b['area'])
                if best is None or score > best[0]:
                    best = (score, sorted([a, b], key=lambda c: c['cx']))
    if best:
        pupils = [dict(x=round(c['cx'], 1), y=round(c['cy'], 1), r=round((c['w'] + c['h']) / 4, 1)) for c in best[1]]
    elif cand:
        c = max(cand, key=lambda c: c['area'])
        pupils = [dict(x=round(c['cx'], 1), y=round(c['cy'], 1), r=round((c['w'] + c['h']) / 4, 1))]

    # ---- mouth ----
    def mouth_ok(c):
        return 26 <= c['w'] <= 180 and 4 <= c['h'] <= 120 and c['area'] >= 110
    mouth = None
    if pupils:
        pmx = np.mean([p['x'] for p in pupils]); py = np.mean([p['y'] for p in pupils])
        pool = [c for c in cs if mouth_ok(c) and c['cy'] > py + max(24, 0.05 * H) and abs(c['cx'] - pmx) <= 0.17 * W]
    else:
        pool = [c for c in cs if mouth_ok(c) and 0.33 * W <= c['cx'] <= 0.67 * W and 0.35 * H <= c['cy'] <= 0.72 * H]
    if pool:
        mouth = max(pool, key=lambda c: c['area'])

    # ---- head height: chin = bottom of the FACE-WHITE component (+ outline) ----
    white = (lum > 200) & alpha
    wcs = [c for c in comps(white) if c['area'] >= 1500]
    face = None
    if pupils and mouth:
        pmx = np.mean([p['x'] for p in pupils]); py = np.mean([p['y'] for p in pupils])
        inside = [c for c in wcs if c['x0'] - 4 <= pmx <= c['x1'] + 4 and c['y0'] - 4 <= py + 10 <= c['y1'] + 4]
        if inside:
            face = max(inside, key=lambda c: c['area'])
    if face is None and mouth:
        pool = [c for c in wcs if c['x0'] - 4 <= mouth['cx'] <= c['x1'] + 4 and c['cy'] < mouth['cy']]
        if pool:
            face = max(pool, key=lambda c: c['area'])
    if face is None and wcs:
        face = max(wcs, key=lambda c: c['area'])
    top = int(np.argmax(alpha.any(axis=1)))
    chin = int(face['y1'] + 5) if face else None
    head_h = int((chin - top) if chin else 0.58 * H)

    face_rgb = (253, 253, 251)
    if mouth:
        sx = int(mouth['cx'])
        sy = int((pupils[0]['y'] if pupils else mouth['cy'] - 0.3 * head_h) * 0.45 + mouth['cy'] * 0.55)
        patch = rgb[max(0, sy - 14):sy + 14, max(0, sx - 30):sx + 30].reshape(-1, 3)
        light_px = patch[patch.min(axis=1) > 235]
        if len(light_px) > 20:
            face_rgb = tuple(int(v) for v in np.median(light_px, axis=0))

    return dict(W=W, H=H, pupils=pupils,
                mouth=(dict(cx=round(mouth['cx'], 1), cy=round(mouth['cy'], 1),
                            w=mouth['w'], h=mouth['h'], area=mouth['area']) if mouth else None),
                head_h=head_h, chin_y=chin, face_rgb=face_rgb)

def clean_trapped(rgba):
    """Regions enclosed by outline but filled with checkerboard in the source
    (e.g. expr6's forearm): detect two-tone checker comps and repaint them face-white."""
    rgb = rgba[:, :, :3].astype(int)
    alpha = rgba[:, :, 3] > 128
    minch = rgb.min(axis=2)
    whiteish = (minch > 170) & alpha
    lab, _ = ndimage.label(whiteish, structure=S8)
    fixed = 0
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        comp = lab[sl] == i
        if comp.sum() < 800:
            continue
        frac_gray = (minch[sl][comp] < 240).mean()
        if frac_gray > 0.25:
            region = rgba[sl]
            px = region[comp]
            px[:, 0], px[:, 1], px[:, 2] = 253, 253, 251
            region[comp] = px
            rgba[sl] = region
            fixed += int(comp.sum())
    if fixed:
        print('   clean_trapped: repainted %d px' % fixed)
    return rgba

def finalize(rgba_crop, name):
    rgba_crop = clean_trapped(rgba_crop)
    Image.fromarray(rgba_crop, 'RGBA').save(os.path.join(OUT, name + '.png'), optimize=True)
    det = detect(rgba_crop)
    scale = HEAD_TARGET / det['head_h']
    mo = det['mouth']
    ix = MOUTH_STAGE[0] - mo['cx'] * scale
    iy = MOUTH_STAGE[1] - mo['cy'] * scale
    det['scale'] = round(scale, 4)
    det['stage'] = dict(x=round(ix, 1), y=round(iy, 1), w=round(det['W'] * scale, 1), h=round(det['H'] * scale, 1),
                        bottom=round(iy + det['H'] * scale, 1))
    det['mouth_stage'] = dict(x=MOUTH_STAGE[0], y=MOUTH_STAGE[1],
                              w=round(mo['w'] * scale, 1), h=round(mo['h'] * scale, 1),
                              k=round(mo['w'] * scale / 56.0, 3))
    det['patch'] = dict(rx=round(mo['w'] * scale * 0.60 + 12, 1), ry=round(mo['h'] * scale * 0.80 + 10, 1))
    det['pupils_stage'] = [dict(x=round(ix + p['x'] * scale, 1), y=round(iy + p['y'] * scale, 1),
                                r=round(p['r'] * scale, 1)) for p in det['pupils']]
    # preview
    pv = Image.new('RGB', (1280, 720), (243, 217, 184))
    d = ImageDraw.Draw(pv)
    d.rectangle([0, 606, 1280, 720], fill=(169, 116, 63))
    im = Image.fromarray(rgba_crop, 'RGBA').resize((int(det['stage']['w']), int(det['stage']['h'])))
    pv.paste(im, (int(ix), int(iy)), im)
    if det['chin_y']:
        cy_stage = iy + det['chin_y'] * scale
        d.line([ix, cy_stage, ix + det['stage']['w'], cy_stage], fill=(0, 180, 255), width=2)
    d.ellipse([640 - det['patch']['rx'], 408 - det['patch']['ry'], 640 + det['patch']['rx'], 408 + det['patch']['ry']], outline=(255, 0, 255), width=2)
    d.line([626, 408, 654, 408], fill=(255, 0, 0), width=3)
    d.line([640, 394, 640, 422], fill=(255, 0, 0), width=3)
    for p in det['pupils_stage']:
        d.line([p['x'] - 9, p['y'], p['x'] + 9, p['y']], fill=(0, 200, 0), width=3)
        d.line([p['x'], p['y'] - 9, p['x'], p['y'] + 9], fill=(0, 200, 0), width=3)
    pv.save(os.path.join(OUT, 'preview_' + name + '.png'))
    return det

def crop_of(rgb, alpha_bin):
    ys, xs = np.where(alpha_bin)
    m = 8
    y0, y1 = max(0, ys.min() - m), min(alpha_bin.shape[0], ys.max() + m)
    x0, x1 = max(0, xs.min() - m), min(alpha_bin.shape[1], xs.max() + m)
    a = feather(alpha_bin[y0:y1, x0:x1])
    rgba = np.dstack([rgb[y0:y1, x0:x1], (a * 255).astype(np.uint8)]).astype(np.uint8)
    return rgba

def main():
    cfg = {}
    # ---- main image ----
    rgb = np.asarray(Image.open(SRC_MAIN).convert('RGB')).astype(int)
    cfg['main'] = finalize(crop_of(rgb, checker_alpha(rgb)), 'character')

    # ---- sheet: separate poses as connected components ----
    srgb = np.asarray(Image.open(SRC_SHEET).convert('RGB')).astype(int)
    alpha = checker_alpha(srgb)
    lab, _ = ndimage.label(alpha, structure=S8)
    sizes = ndimage.sum(alpha, lab, range(1, lab.max() + 1))
    order = np.argsort(sizes)[::-1]
    chars = sorted(order[:6], key=lambda i: (ndimage.center_of_mass(alpha, lab, i + 1)[0] // 300,
                                             ndimage.center_of_mass(alpha, lab, i + 1)[1]))
    # row-major sort: by row band then x
    cents = {i + 1: ndimage.center_of_mass(alpha, lab, i + 1) for i in chars}
    top_row = sorted([i + 1 for i in chars if cents[i + 1][0] < 384], key=lambda l: cents[l][1])
    bot_row = sorted([i + 1 for i in chars if cents[i + 1][0] >= 384], key=lambda l: cents[l][1])
    pose_labels = top_row + bot_row
    print('pose labels row-major:', pose_labels, 'sizes:', [int(sizes[l - 1]) for l in pose_labels])
    # assign small detached comps (tear drops) to nearest pose bbox within 70px
    assigned = {l: {l} for l in pose_labels}
    bboxes = {}
    for l in pose_labels:
        ys, xs = np.where(lab == l)
        bboxes[l] = (xs.min(), xs.max(), ys.min(), ys.max())
    for i in range(1, lab.max() + 1):
        if i in assigned or sizes[i - 1] < 20:
            continue
        cy, cx = ndimage.center_of_mass(alpha, lab, i)
        best_l, best_d = None, 1e9
        for l in pose_labels:
            x0, x1, y0, y1 = bboxes[l]
            dx = max(x0 - cx, 0, cx - x1); dy = max(y0 - cy, 0, cy - y1)
            d = (dx * dx + dy * dy) ** 0.5
            if d < best_d:
                best_l, best_d = l, d
        if best_d <= 70:
            assigned[best_l].add(i)
    for idx, l in enumerate(pose_labels, 1):
        mask = np.isin(lab, list(assigned[l]))
        cfg['expr%d' % idx] = finalize(crop_of(srgb, mask), 'expr%d' % idx)

    with open(os.path.join(OUT, 'config.json'), 'w') as f:
        json.dump(cfg, f, indent=1, ensure_ascii=False)
    for k, v in cfg.items():
        print(k, 'crop=%dx%d head_h=%s chin=%s scale=%s bottom=%s' % (v['W'], v['H'], v['head_h'], v['chin_y'], v['scale'], v['stage']['bottom']))
        print('   mouth px:', v['mouth'], ' stage w=%.1f k=%s' % (v['mouth_stage']['w'], v['mouth_stage']['k']))
        print('   pupils px:', v['pupils'], ' face_rgb:', v['face_rgb'])

if __name__ == '__main__':
    main()
