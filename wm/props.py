"""Line-art props (white outline icons) so every scene can SHOW what the line is about.

draw(d, name, x, y, size, a=1.0, fill_bg=True)  -> draws icon `name` centered at (x, y), ~size px wide.
NAMES lists every available prop. Coordinates inside each icon are in units of -0.5..0.5 of `size`.
"""
import math
from PIL import ImageFont

WHITE = (245, 245, 245)
BLACK = (0, 0, 0)
_INTER = '/usr/share/fonts/opentype/inter/InterDisplay-{}.otf'
_fc = {}


def _font(sz, w='Black'):
    k = (int(sz), w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(_INTER.format(w), max(int(sz), 4))
    return _fc[k]


class P:
    def __init__(self, d, x, y, s, a, bg=True):
        self.d, self.x, self.y, self.s = d, x, y, s
        self.c = WHITE + (int(255 * a),)
        self.f = (0, 0, 0, int(255 * a)) if bg else None
        self.w = max(3, int(s * 0.04))

    def p(self, u, v):
        return (self.x + u * self.s, self.y + v * self.s)

    def line(self, *pts, w=None):
        self.d.line([self.p(*q) for q in pts], fill=self.c, width=w or self.w, joint='curve')

    def rect(self, u0, v0, u1, v1, r=0.0, fill=None):
        f = self.c if fill == 'w' else self.f
        self.d.rounded_rectangle([*self.p(u0, v0), *self.p(u1, v1)], radius=int(r * self.s), outline=self.c, width=self.w, fill=f)

    def ell(self, u0, v0, u1, v1, fill=None):
        f = self.c if fill == 'w' else self.f
        self.d.ellipse([*self.p(u0, v0), *self.p(u1, v1)], outline=self.c, width=self.w, fill=f)

    def poly(self, *pts, fill=None):
        f = self.c if fill == 'w' else self.f
        self.d.polygon([self.p(*q) for q in pts], outline=self.c, fill=f, width=self.w)

    def arc(self, u0, v0, u1, v1, a0, a1):
        self.d.arc([*self.p(u0, v0), *self.p(u1, v1)], a0, a1, fill=self.c, width=self.w)

    def text(self, u, v, s, k=0.22, w='Black', inv=False):
        col = (0, 0, 0, self.c[3]) if inv else self.c
        self.d.text(self.p(u, v), s, font=_font(self.s * k, w), fill=col, anchor='mm')


def phone(g):
    g.rect(-0.25, -0.5, 0.25, 0.5, 0.08); g.line((-0.07, -0.42), (0.07, -0.42)); g.ell(-0.04, 0.36, 0.04, 0.44)


def car(g):
    g.poly((-0.5, 0.12), (-0.42, -0.04), (-0.24, -0.08), (-0.12, -0.28), (0.18, -0.28), (0.32, -0.08), (0.48, -0.02), (0.5, 0.12))
    g.line((-0.06, -0.26), (-0.06, -0.08)); g.line((-0.2, -0.08), (0.3, -0.08))
    g.ell(-0.36, 0.02, -0.16, 0.22); g.ell(0.16, 0.02, 0.36, 0.22)


def hoodie(g):
    g.poly((-0.18, -0.4), (-0.46, -0.22), (-0.5, 0.2), (-0.34, 0.22), (-0.32, 0.45), (0.32, 0.45), (0.34, 0.22), (0.5, 0.2), (0.46, -0.22), (0.18, -0.4))
    g.arc(-0.2, -0.5, 0.2, -0.16, 0, 180); g.line((-0.05, -0.2), (-0.05, 0.02)); g.line((0.05, -0.2), (0.05, 0.02))
    g.rect(-0.2, 0.12, 0.2, 0.32, 0.04)


def shoe(g):
    g.poly((-0.5, 0.18), (-0.5, -0.1), (-0.3, -0.2), (-0.1, -0.06), (0.25, 0.0), (0.46, 0.06), (0.5, 0.18))
    g.line((-0.5, 0.26), (0.5, 0.26), w=g.w * 2); g.line((-0.22, -0.12), (-0.12, -0.02)); g.line((-0.3, -0.06), (-0.2, 0.04))


def card(g):
    g.rect(-0.5, -0.32, 0.5, 0.32, 0.06); g.rect(-0.5, -0.18, 0.5, -0.06, 0, fill='w'); g.rect(-0.38, 0.02, -0.18, 0.16, 0.02)
    g.line((0.1, 0.2), (0.38, 0.2))


def cash(g):
    for k in range(3):
        o = 0.06 * k
        g.rect(-0.5 + o, -0.2 - o, 0.4 + o, 0.22 - o, 0.03)
    g.ell(-0.13 + 0.12, -0.12 - 0.12, 0.13 + 0.12, 0.14 - 0.12); g.text(0.12, -0.11, '$', 0.2)


def coin(g):
    g.ell(-0.45, -0.45, 0.45, 0.45); g.ell(-0.33, -0.33, 0.33, 0.33); g.text(0, 0, '$', 0.42)


def moneybag(g):
    g.poly((-0.12, -0.3), (-0.42, 0.05), (-0.4, 0.42), (0.4, 0.42), (0.42, 0.05), (0.12, -0.3))
    g.poly((-0.16, -0.48), (0.16, -0.48), (0.08, -0.3), (-0.08, -0.3)); g.text(0, 0.1, '$', 0.4)


def paycheck(g):
    g.rect(-0.5, -0.28, 0.5, 0.28, 0.03); g.text(-0.2, -0.12, 'PAY', 0.14, 'Bold'); g.line((0.05, -0.12), (0.4, -0.12))
    g.line((-0.4, 0.05), (0.15, 0.05)); g.rect(0.2, -0.02, 0.42, 0.12, 0.02); g.line((-0.4, 0.18), (0.4, 0.18))


def receipt(g):
    pts = [(-0.3, -0.5), (0.3, -0.5), (0.3, 0.45)]
    for k in range(6):
        pts.append((0.3 - 0.1 * (k + 0.5), 0.5 if k % 2 == 0 else 0.42))
    pts.append((-0.3, 0.45))
    g.poly(*pts)
    for v in (-0.34, -0.2, -0.06, 0.08):
        g.line((-0.18, v), (0.18, v))
    g.line((-0.18, 0.26), (0.18, 0.26), w=g.w * 2)


def bank(g):
    g.poly((-0.5, -0.18), (0, -0.48), (0.5, -0.18)); g.line((-0.46, -0.12), (0.46, -0.12))
    for u in (-0.34, -0.12, 0.12, 0.34):
        g.line((u, -0.08), (u, 0.3))
    g.rect(-0.5, 0.34, 0.5, 0.44); g.text(0, -0.28, '$', 0.16)


def house(g):
    g.poly((-0.48, -0.02), (0, -0.46), (0.48, -0.02)); g.rect(-0.38, -0.06, 0.38, 0.44); g.rect(-0.1, 0.12, 0.1, 0.44)
    g.rect(0.16, 0.04, 0.3, 0.18)


def laptop(g):
    g.rect(-0.38, -0.36, 0.38, 0.16, 0.03); g.poly((-0.5, 0.22), (0.5, 0.22), (0.44, 0.32), (-0.44, 0.32))
    g.line((-0.22, -0.16), (-0.1, -0.06), (0.04, -0.2), (0.2, -0.24))


def coffee(g):
    g.poly((-0.3, -0.25), (0.3, -0.25), (0.22, 0.45), (-0.22, 0.45)); g.rect(-0.34, -0.36, 0.34, -0.25, 0.03)
    g.line((-0.27, 0.02), (0.27, 0.02)); g.line((-0.25, 0.2), (0.24, 0.2))


def controller(g):
    g.rect(-0.5, -0.22, 0.5, 0.26, 0.22); g.line((-0.32, 0.02), (-0.14, 0.02)); g.line((-0.23, -0.07), (-0.23, 0.11))
    g.ell(0.14, -0.06, 0.22, 0.02, fill='w'); g.ell(0.26, 0.04, 0.34, 0.12, fill='w')


def dumbbell(g):
    g.line((-0.3, 0), (0.3, 0), w=g.w * 2)
    for s in (-1, 1):
        g.rect(s * 0.3 - 0.06, -0.28, s * 0.3 + 0.06, 0.28, 0.03); g.rect(s * 0.44 - 0.05, -0.18, s * 0.44 + 0.05, 0.18, 0.03)


def gradcap(g):
    g.poly((-0.5, -0.12), (0, -0.36), (0.5, -0.12), (0, 0.12)); g.poly((-0.28, 0.0), (-0.28, 0.24), (0.28, 0.24), (0.28, 0.0))
    g.line((0.4, -0.08), (0.4, 0.28)); g.ell(0.36, 0.28, 0.44, 0.36, fill='w')


def briefcase(g):
    g.rect(-0.48, -0.2, 0.48, 0.38, 0.05); g.rect(-0.14, -0.34, 0.14, -0.2, 0.03); g.line((-0.48, 0.04), (0.48, 0.04))
    g.rect(-0.06, -0.01, 0.06, 0.09)


def wallet(g):
    g.rect(-0.48, -0.3, 0.42, 0.34, 0.06); g.rect(0.12, -0.08, 0.5, 0.14, 0.04); g.ell(0.2, -0.01, 0.28, 0.07, fill='w')
    g.line((-0.4, -0.3), (0.3, -0.44))


def bag(g):
    g.poly((-0.38, -0.2), (0.38, -0.2), (0.44, 0.46), (-0.44, 0.46)); g.arc(-0.18, -0.44, 0.18, 0.0, 180, 360)


def piggy(g):
    g.ell(-0.44, -0.28, 0.36, 0.3); g.ell(0.28, -0.08, 0.48, 0.1); g.poly((-0.2, -0.26), (-0.12, -0.42), (-0.02, -0.28))
    g.line((-0.3, 0.26), (-0.3, 0.42)); g.line((0.16, 0.26), (0.16, 0.42)); g.rect(-0.12, -0.24, 0.1, -0.19, 0, fill='w')
    g.ell(0.06, -0.12, 0.12, -0.06, fill='w')


def trophy(g):
    g.poly((-0.3, -0.42), (0.3, -0.42), (0.24, -0.02), (0, 0.12), (-0.24, -0.02)); g.arc(-0.48, -0.38, -0.14, -0.04, 90, 270)
    g.arc(0.14, -0.38, 0.48, -0.04, 270, 90); g.line((0, 0.12), (0, 0.3)); g.rect(-0.24, 0.3, 0.24, 0.44)


def crown(g):
    g.poly((-0.46, 0.26), (-0.46, -0.24), (-0.22, 0.02), (0, -0.36), (0.22, 0.02), (0.46, -0.24), (0.46, 0.26)); g.line((-0.46, 0.38), (0.46, 0.38))


def clock(g):
    g.ell(-0.46, -0.46, 0.46, 0.46); g.line((0, 0), (0, -0.28)); g.line((0, 0), (0.2, 0.1))


def lock(g):
    g.arc(-0.24, -0.5, 0.24, 0.0, 180, 360); g.line((-0.24, -0.25), (-0.24, -0.06)); g.line((0.24, -0.25), (0.24, -0.06))
    g.rect(-0.36, -0.06, 0.36, 0.46, 0.05); g.ell(-0.05, 0.12, 0.05, 0.22, fill='w')


def chartup(g):
    g.line((-0.46, -0.46), (-0.46, 0.44), (0.48, 0.44)); g.line((-0.36, 0.28), (-0.12, 0.06), (0.06, 0.16), (0.4, -0.32))
    g.poly((0.4, -0.32), (0.26, -0.3), (0.38, -0.18), fill='w')


def chartdown(g):
    g.line((-0.46, -0.46), (-0.46, 0.44), (0.48, 0.44)); g.line((-0.36, -0.3), (-0.12, -0.06), (0.06, -0.16), (0.4, 0.3))
    g.poly((0.4, 0.3), (0.26, 0.28), (0.38, 0.16), fill='w')


def airfryer(g):
    g.rect(-0.36, -0.46, 0.36, 0.46, 0.14); g.rect(-0.26, 0.02, 0.26, 0.34, 0.05); g.line((-0.1, 0.18), (0.1, 0.18), w=g.w * 2)
    g.ell(-0.08, -0.32, 0.08, -0.16)


def ticket(g):
    g.poly((-0.5, -0.24), (0.5, -0.24), (0.5, -0.06), (0.42, 0.0), (0.5, 0.06), (0.5, 0.24), (-0.5, 0.24), (-0.5, 0.06), (-0.42, 0.0), (-0.5, -0.06))
    g.line((0.18, -0.2), (0.18, 0.2)); g.text(-0.14, 0, 'VIP', 0.16)


def food(g):
    g.poly((-0.34, -0.14), (0.34, -0.14), (0.4, 0.44), (-0.4, 0.44)); g.arc(-0.16, -0.36, 0.16, -0.04, 180, 360)
    g.ell(-0.12, 0.06, 0.12, 0.3)


def fire(g):
    g.poly((0, -0.48), (0.2, -0.2), (0.34, -0.32), (0.4, 0.06), (0.3, 0.32), (0, 0.46), (-0.3, 0.32), (-0.4, 0.06), (-0.26, -0.18), (-0.12, -0.06))


def bulb(g):
    g.ell(-0.32, -0.48, 0.32, 0.14); g.rect(-0.14, 0.14, 0.14, 0.34); g.line((-0.14, 0.24), (0.14, 0.24)); g.line((-0.08, 0.42), (0.08, 0.42))


def target(g):
    for r in (0.46, 0.3, 0.14):
        g.ell(-r, -r, r, r)
    g.line((0.04, -0.04), (0.48, -0.48)); g.line((0.48, -0.48), (0.48, -0.32)); g.line((0.48, -0.48), (0.32, -0.48))


def key(g):
    g.ell(-0.48, -0.18, -0.12, 0.18); g.line((-0.12, 0), (0.46, 0)); g.line((0.3, 0), (0.3, 0.16)); g.line((0.42, 0), (0.42, 0.12))


def calculator(g):
    g.rect(-0.32, -0.48, 0.32, 0.48, 0.05); g.rect(-0.22, -0.38, 0.22, -0.16)
    for i in range(3):
        for j in range(3):
            u, v = -0.16 + 0.16 * i, -0.04 + 0.15 * j
            g.rect(u - 0.05, v - 0.05, u + 0.05, v + 0.05, 0.01)


def hourglass(g):
    g.line((-0.3, -0.46), (0.3, -0.46)); g.line((-0.3, 0.46), (0.3, 0.46))
    g.poly((-0.24, -0.46), (0.24, -0.46), (0.04, 0), (0.24, 0.46), (-0.24, 0.46), (-0.04, 0))
    g.poly((-0.14, 0.4), (0.14, 0.4), (0, 0.22), fill='w')


def rocket(g):
    g.poly((0, -0.5), (0.16, -0.24), (0.16, 0.22), (-0.16, 0.22), (-0.16, -0.24)); g.ell(-0.07, -0.18, 0.07, -0.04)
    g.poly((-0.16, 0.04), (-0.32, 0.3), (-0.16, 0.22)); g.poly((0.16, 0.04), (0.32, 0.3), (0.16, 0.22))
    g.poly((-0.08, 0.26), (0.08, 0.26), (0, 0.48))


def chain(g):
    for k, u in enumerate((-0.32, 0.0, 0.32)):
        if k % 2 == 0:
            g.ell(u - 0.2, -0.13, u + 0.2, 0.13)
        else:
            g.ell(u - 0.2, -0.08, u + 0.2, 0.08)


def magnifier(g):
    g.ell(-0.42, -0.42, 0.14, 0.14); g.line((0.1, 0.1), (0.44, 0.44), w=g.w * 2)


def gift(g):
    g.rect(-0.42, -0.1, 0.42, 0.44); g.rect(-0.48, -0.26, 0.48, -0.1); g.line((0, -0.26), (0, 0.44))
    g.arc(-0.26, -0.46, 0.0, -0.22, 180, 360); g.arc(0.0, -0.46, 0.26, -0.22, 180, 360)


def school(g):
    g.poly((-0.48, -0.1), (0, -0.4), (0.48, -0.1)); g.rect(-0.42, -0.1, 0.42, 0.44); g.rect(-0.1, 0.18, 0.1, 0.44)
    g.line((0, -0.4), (0, -0.52)); g.poly((0, -0.52), (0.14, -0.48), (0, -0.44), fill='w')
    for u in (-0.3, 0.2):
        g.rect(u, 0.0, u + 0.1, 0.12)


def tax(g):
    g.rect(-0.36, -0.46, 0.36, 0.46, 0.03); g.text(0, -0.24, 'TAX', 0.2); g.line((-0.22, 0.0), (0.22, 0.0))
    g.line((-0.22, 0.14), (0.22, 0.14)); g.text(0, 0.32, '%', 0.2)


def scissors(g):
    g.ell(-0.48, 0.1, -0.2, 0.38); g.ell(-0.48, -0.38, -0.2, -0.1); g.line((-0.24, 0.16), (0.46, -0.22)); g.line((-0.24, -0.16), (0.46, 0.22))


def bell(g):
    g.poly((-0.34, 0.24), (-0.26, -0.1), (-0.14, -0.32), (0.14, -0.32), (0.26, -0.1), (0.34, 0.24))
    g.line((-0.42, 0.26), (0.42, 0.26)); g.ell(-0.07, 0.3, 0.07, 0.44, fill='w'); g.ell(-0.05, -0.44, 0.05, -0.34)


def skull(g):
    g.ell(-0.38, -0.46, 0.38, 0.22); g.rect(-0.2, 0.14, 0.2, 0.4, 0.04); g.ell(-0.24, -0.2, -0.06, -0.02, fill='w')
    g.ell(0.06, -0.2, 0.24, -0.02, fill='w'); g.line((-0.07, 0.24), (-0.07, 0.4)); g.line((0.07, 0.24), (0.07, 0.4))


def brain(g):
    g.ell(-0.46, -0.34, 0.06, 0.2); g.ell(-0.06, -0.34, 0.46, 0.2); g.line((0, -0.32), (0, 0.18))
    g.arc(-0.34, -0.2, -0.1, 0.04, 180, 360); g.arc(0.1, -0.08, 0.34, 0.16, 0, 180); g.line((-0.08, 0.18), (-0.08, 0.4))


def scaleicon(g):
    g.line((0, -0.4), (0, 0.4)); g.line((-0.24, 0.4), (0.24, 0.4)); g.line((-0.42, -0.28), (0.42, -0.28))
    g.arc(-0.56, -0.2, -0.28, 0.06, 0, 180); g.arc(0.28, -0.2, 0.56, 0.06, 0, 180)


def chat(g):
    g.rect(-0.48, -0.34, 0.48, 0.2, 0.1); g.poly((-0.24, 0.2), (-0.3, 0.42), (-0.04, 0.2))
    for u in (-0.2, 0, 0.2):
        g.ell(u - 0.04, -0.11, u + 0.04, -0.03, fill='w')


def mail(g):
    g.rect(-0.48, -0.3, 0.48, 0.3, 0.03); g.line((-0.48, -0.3), (0, 0.06), (0.48, -0.3))



def test(g):
    g.rect(-0.36, -0.48, 0.36, 0.48, 0.03); g.text(0.12, -0.3, 'A+', 0.24)
    for v in (-0.04, 0.14, 0.32):
        g.line((-0.26, v - 0.04), (-0.2, v + 0.02), (-0.1, v - 0.08)); g.line((-0.02, v), (0.24, v))


ICONS = {f.__name__: f for f in (test, phone, car, hoodie, shoe, card, cash, coin, moneybag, paycheck, receipt, bank, house, laptop,
                                  coffee, controller, dumbbell, gradcap, briefcase, wallet, bag, piggy, trophy, crown, clock,
                                  lock, chartup, chartdown, airfryer, ticket, food, fire, bulb, target, key, calculator,
                                  hourglass, rocket, chain, magnifier, gift, school, tax, scissors, bell, skull, brain,
                                  scaleicon, chat, mail)}
NAMES = sorted(ICONS)


def draw(d, name, x, y, size, a=1.0, bg=True):
    ICONS[name](P(d, x, y, size, a, bg))
