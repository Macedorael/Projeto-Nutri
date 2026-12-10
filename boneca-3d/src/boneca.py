"""Boneca estilo "cabeção" (vinil colecionável) inspirada na foto de competição.

Peças para imprimir separadas (FDM) e encaixar:
  cabeca  - cabeça + cabelo, com furo para o pino do pescoço
  corpo   - corpo, pernas, braços, biquíni e pulseiras (fundidos), pinos nos pés
  trofeu  - troféu, com pino que entra no punho direito
  base    - base redonda com "111" em relevo e furos para os pés

O modelo `boneca` mostra tudo montado e colorido, só para visualizar.
Medidas em mm; frente da boneca virada para -Y.

Check: cad model dfm "$ID" --process printing --technology fdm --material pla
"""

import build123d as bd
from cad import model

# ---- medidas principais -------------------------------------------------
BASE_R, BASE_H = 25.0, 6.0
FOLGA = 0.25  # folga radial dos encaixes

HEAD_C = (0.0, 0.0, 75.0)
HEAD_R = (20.0, 18.0, 19.0)
NECK_TOP = 57.5

PELE = "#c68a5e"
AZUL = "#1f3fbf"
PRETO = "#151515"
PRATA = "#c8c8d0"
BRANCO = "#f2f2f2"


# ---- helpers ------------------------------------------------------------
def ellipsoid(center, radii):
    return bd.Pos(*center) * bd.scale(bd.Sphere(1), radii)


def rod(p1, p2, r):
    v = bd.Vector(*p2) - bd.Vector(*p1)
    cyl = bd.Cylinder(r, v.length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return bd.Plane(origin=p1, z_dir=v).location * cyl


def limb(points, radii):
    """Capsulas encadeadas: esferas nas juntas e cilindros entre elas."""
    shape = bd.Pos(*points[0]) * bd.Sphere(radii[0])
    for a, b, r in zip(points, points[1:], radii[1:]):
        shape = shape + rod(a, b, r) + bd.Pos(*b) * bd.Sphere(r)
    return shape


def ring(center, direction, r_major, r_minor):
    return bd.Plane(origin=center, z_dir=direction).location * bd.Torus(r_major, r_minor)


def above(shape, z, size=200):
    return shape & bd.Pos(0, 0, z) * bd.Box(size, size, size, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# ---- poses dos braços (direita dela = -X) -------------------------------
R_ARM = [(-9.5, 0, 50), (-19.5, -2, 44), (-28, -6, 55)]   # braço erguido com troféu
L_ARM = [(9.5, 0, 50), (16.5, 2, 40), (10.8, -1.5, 33)]   # mão na cintura
FIST_R = 3.3
TROPHY_HOLE_R, TROPHY_HOLE_D = 1.6, 4.0


# ---- peças do corpo -----------------------------------------------------
def pieces_skin():
    feet = [ellipsoid((x, -1.5, 8.0), (3.6, 5.2, 2.8)) for x in (-5.2, 5.2)]
    legs = [bd.Pos(x, 0, BASE_H) * bd.Cone(3.3, 5.6, 26, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            for x in (-5.2, 5.2)]
    pelvis = ellipsoid((0, 0, 32), (10, 7, 7))
    torso = bd.scale(bd.Pos(0, 0, 31) * bd.Cone(7.2, 10, 21, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)),
                     (1, 0.7, 1))
    neck = bd.Pos(0, 0, 50) * bd.Cylinder(3.4, NECK_TOP - 50, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    peg = bd.Pos(0, 0, NECK_TOP) * bd.Cylinder(2.5, 6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    arms = [limb(R_ARM, [3.0, 2.7, 2.5]), limb(L_ARM, [3.0, 2.7, 2.5])]
    fists = [bd.Pos(*R_ARM[-1]) * bd.Sphere(FIST_R), bd.Pos(*L_ARM[-1]) * bd.Sphere(FIST_R)]
    foot_pegs = [bd.Pos(x, -0.5, BASE_H - 4) * bd.Cylinder(2.0, 4.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
                 for x in (-5.2, 5.2)]
    body = sum([*legs, pelvis, torso, neck, peg, *arms, *fists], bd.Part()) + sum(feet, bd.Part())
    body = above(body, BASE_H) + sum(foot_pegs, bd.Part())
    return body


def pieces_bikini():
    cups = [ellipsoid((x, -5.6, 46.5), (4.2, 2.6, 3.8)) for x in (-4.4, 4.4)]
    straps = [rod((x, -5.4, 48.6), (sx, -1.5, 55.0), 0.7) for x, sx in ((-4.4, -2.6), (4.4, 2.6))]
    bottom = bd.scale(ellipsoid((0, 0, 32), (10, 7, 7)), 1.0) & bd.Pos(0, 0, 29.5) * bd.Box(30, 30, 5)
    bottom = bd.Pos(0, 0, 0) * bd.scale(bottom, (1.05, 1.07, 1.0))
    return sum([*cups, *straps], bd.Part()) + bottom


def pieces_bracelets():
    out = []
    for arm in (R_ARM, L_ARM):
        elbow, hand = arm[1], arm[2]
        d = bd.Vector(*hand) - bd.Vector(*elbow)
        for t in (0.68, 0.78):
            out.append(ring(lerp(elbow, hand, t), d, 2.6, 0.75))
    return sum(out, bd.Part())


def trophy_hole():
    x, y, z = R_ARM[-1]
    return bd.Pos(x, y, z + FIST_R - TROPHY_HOLE_D) * bd.Cylinder(
        TROPHY_HOLE_R, TROPHY_HOLE_D + 1, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def corpo_shape():
    body = pieces_skin() + pieces_bikini() + pieces_bracelets()
    return body - trophy_hole()


# ---- cabeça ------------------------------------------------------------
def head_skin():
    head = above(ellipsoid(HEAD_C, HEAD_R), NECK_TOP)
    nose = bd.Pos(0, -17.0, 70.5) * bd.Sphere(1.5)
    return head + nose


def head_eyes():
    return sum([rod((x, -14.5, 75), (x, -17.4, 75), 3.0) for x in (-7.5, 7.5)], bd.Part())


def head_mouth():
    smile = bd.Pos(0, -16.6, 69.0) * bd.Rot(90, 0, 0) * bd.Torus(4.5, 0.8)
    return smile & bd.Pos(0, -16.6, 66.0) * bd.Box(14, 8, 6)


def head_hair():
    cap = ellipsoid(HEAD_C, (21.5, 19.5, 20.5))
    face = bd.Pos(0, -20, 70.5) * bd.Box(28, 28, 25)
    cap = above(cap - face, 62)
    back = bd.Pos(0, 12.5, 40) * bd.Box(28, 6, 34, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    back = bd.fillet(back.edges().filter_by(bd.Axis.Z), 2.5)
    return cap + back


def cabeca_shape():
    socket = bd.Pos(0, 0, NECK_TOP - 0.01) * bd.Cylinder(
        2.5 + FOLGA, 6.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return head_skin() + head_eyes() + head_mouth() + head_hair() - socket


# ---- troféu ------------------------------------------------------------
def trofeu_shape():
    x, y, z = R_ARM[-1]
    top = z + FIST_R  # topo do punho
    peg = bd.Pos(x, y, top - (TROPHY_HOLE_D - 0.3)) * bd.Cylinder(
        TROPHY_HOLE_R - FOLGA, TROPHY_HOLE_D - 0.3, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    foot = bd.Pos(x, y, top) * bd.Cylinder(3.0, 3.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    body = bd.Pos(x, y, top + 3) * bd.Cone(1.8, 1.2, 9, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    head = bd.Pos(x, y, top + 13.3) * bd.Sphere(1.6)
    arms = rod((x - 2.5, y, top + 15), (x + 2.5, y, top + 15), 0.6) & bd.Pos(x, y, top + 15) * bd.Box(20, 20, 20)
    arms = rod((x, y, top + 10.5), (x - 2.6, y, top + 15.5), 0.65) + rod((x, y, top + 10.5), (x + 2.6, y, top + 15.5), 0.65)
    return peg + foot + body + head + arms


# ---- base --------------------------------------------------------------
def base_shape():
    disc = bd.Cylinder(BASE_R, BASE_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    disc = bd.fillet(disc.edges().group_by(bd.Axis.Z)[-1], 1.0)
    text = bd.Pos(0, -16, BASE_H) * bd.extrude(bd.Text("111", font_size=9, font="FreeSans", font_style=bd.FontStyle.BOLD), 1.0)
    holes = [bd.Pos(x, -0.5, BASE_H - 4.5) * bd.Cylinder(2.0 + FOLGA, 4.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
             for x in (-5.2, 5.2)]
    return disc + text - sum(holes, bd.Part())


def named(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


@model
def corpo():
    return named(corpo_shape(), "corpo", PELE)


@model
def cabeca():
    return named(cabeca_shape(), "cabeca", PELE)


@model
def trofeu():
    return named(trofeu_shape(), "trofeu", PRATA)


@model
def base():
    return named(base_shape(), "base", PRETO)


@model
def boneca():
    """Montagem colorida, só para visualizar (as peças se sobrepõem)."""
    parts = [
        named(pieces_skin() - trophy_hole(), "pele", PELE),
        named(pieces_bikini(), "biquini", AZUL),
        named(pieces_bracelets(), "pulseiras", BRANCO),
        named(head_skin(), "rosto", PELE),
        named(head_eyes() + head_mouth(), "olhos_boca", PRETO),
        named(head_hair(), "cabelo", PRETO),
        named(trofeu_shape(), "trofeu", PRATA),
        named(base_shape(), "base", "#2a2a2a"),
    ]
    return bd.Compound(children=parts)


@model
def montagem():
    """As 4 peças de impressão montadas, para checar encaixes e colisões."""
    return bd.Compound(children=[corpo().shape, cabeca().shape, trofeu().shape, base().shape])


if __name__ == "__main__":
    corpo()
    cabeca()
    trofeu()
    base()
    boneca()
    montagem()
