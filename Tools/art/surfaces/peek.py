"""Quick lit flat view of a set: whole tile (left) and a 100% crop (right). Output to scratch."""
import os, sys, json
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = (__import__('os').environ.get('UG_SCRATCH','_scratch')+r'\surfaces')


def lit(bc, nm, orm):
    c = (bc / 255.0) ** 2.2
    n = nm / 255.0 * 2 - 1
    n[..., 1] *= -1                                   # DirectX -> up
    L = np.array([-0.75, 0.45, 0.48]); L /= np.linalg.norm(L)
    ao, ro, me = orm[..., 0] / 255, orm[..., 1] / 255, orm[..., 2] / 255
    nl = np.clip((n * L).sum(-1), 0, 1)
    H = L + [0, 0, 1]; H /= np.linalg.norm(H)
    nh = np.clip((n * H).sum(-1), 0, 1)
    a2 = np.maximum(ro, 0.08) ** 4
    D = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2)
    f0 = 0.04 * (1 - me[..., None]) + c * me[..., None]
    env = (0.35 + 0.25 * n[..., 1:2]) * ao[..., None]
    out = c * (1 - me[..., None]) * (nl[..., None] * 2.3 * np.array([1.0, .86, .66]) + env * np.array([.75, .85, 1.0]))
    out += f0 * (np.minimum(D * 0.55, 6) * nl)[..., None] + f0 * me[..., None] * env * 1.2
    out = out / (1 + out * 0.18)
    return np.clip(out, 0, 1) ** (1 / 2.2) * 255


def main(name, crop=1024, cx=1300, cy=1300):
    d = os.path.join(ROOT, 'Art', 'Textures', name)
    ims = [cv2.imread(os.path.join(d, f'{name}_{s}.png'))[..., ::-1].astype(np.float32) for s in ('BC', 'N', 'ORM')]
    a = lit(*[cv2.resize(i, (1024, 1024), interpolation=cv2.INTER_AREA) for i in ims])
    b = lit(*[i[cy:cy + crop, cx:cx + crop] for i in ims])
    b = cv2.resize(b.astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA)
    o = np.concatenate([a, np.zeros((1024, 8, 3)), b], 1)
    o = cv2.resize(o.astype(np.float32), None, fx=0.7, fy=0.7, interpolation=cv2.INTER_AREA)
    p = os.path.join(OUT, f'peek_{name}.jpg')
    cv2.imwrite(p, o[..., ::-1].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(p)


if __name__ == '__main__':
    main(sys.argv[1], *[int(v) for v in sys.argv[2:]])
