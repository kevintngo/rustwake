#!/usr/bin/env python3
import copy
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None

_M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
_Mi = np.linalg.inv(_M)
_WP = np.array([0.95047, 1.0, 1.08883])


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def lin_to_lab(lin):
    with np.errstate(all="ignore"):
        xyz = np.einsum("...j,ij->...i", lin, _M) / _WP
    f = np.where(xyz > 0.008856, np.cbrt(np.maximum(xyz, 0)), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_to_lin(lab):
    fy = (lab[..., 0] + 16) / 116
    fx = fy + lab[..., 1] / 500
    fz = fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787) * _WP
    with np.errstate(all="ignore"):
        return np.einsum("...j,ij->...i", xyz, _Mi)


def rgb8_to_lab(rgb):
    return lin_to_lab(srgb_to_lin(np.asarray(rgb, np.float64) / 255.0))


def lab_to_rgb8(lab):
    return lin_to_srgb(lab_to_lin(np.asarray(lab, np.float64))) * 255.0


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def _hue_w(h, c, w):
    d = np.abs(((h - c + 180) % 360) - 180)
    t = np.clip(1 - d / w, 0, 1)
    return t * t * (3 - 2 * t)


def _angdiff(a, b):
    return ((a - b + 180) % 360) - 180


DEFAULT = dict(
    lo_in=10.0, hi_in=82.0,
    black=7.0, white=94.0,
    contrast=0.10,
    mid=1.0,
    wb_hi=(0.0, 0.0), wb_mid=(0.0, 0.0), wb_sh=(0.0, 0.0),
    wb_keep=0.35,
    cool_keep=0.0,
    lock=0.6,
    rot=[],
    chroma=[],
    sat=1.0,
    shade=(0.0, 0.0, 0.0),
    key=(0.0, 0.0, 0.0),
    deep_chroma=1.0,
    hl=0.0,
    fog=(60.0, -4.0, -12.0), fog_k=0.0,
    fog_lift=0.0,
    smoke=(0.0, 0.0),
    gamut_src=0.0,
    dither=False,
    army=0,
)

BG_BASE = dict(
    wb_keep=0.35, lock=0.55, dither=True,
    rot=[(100, 32, +20.0), (78, 20, +8.0)],
    chroma=[(62, 30, 0.82), (140, 45, 1.12), (205, 45, 1.30), (265, 45, 1.30), (310, 40, 1.22)],
)

ZONE = {
    "A": dict(wb_hi=(-5.0, -30.0), wb_mid=(-7.0, -4.0), wb_sh=(-2.0, -5.0),
              rot=[(100, 34, +8.0), (86, 16, +12.0)],
              chroma=[(45, 22, 0.82), (130, 45, 1.34), (205, 40, 0.86)],
              shade=(-3.0, -4.0, 0.9), key=(2.0, 12.0, 0.3), sat=1.10, mid=1.17,
              fog=(58.0, -10.0, -10.0)),
    "B": dict(wb_hi=(-2.0, -16.0), wb_mid=(-5.0, -14.0), wb_sh=(-3.0, -6.0),
              rot=[(100, 30, +6.0), (150, 30, +8.0)],
              chroma=[(45, 22, 0.80), (190, 45, 1.2), (230, 40, 1.12)],
              shade=(-4.0, -5.0, 0.9), key=(1.0, 12.0, 1.0), sat=1.10, mid=0.9,
              fog=(64.0, -12.0, -14.0)),
    "C": dict(wb_hi=(0.0, -16.0), wb_mid=(6.0, -13.0), wb_sh=(5.0, -2.0),
              chroma=[(55, 30, 0.76), (300, 50, 1.25), (205, 40, 0.88)],
              shade=(6.0, -3.0, 0.9), key=(4.0, 16.0, 0.45), sat=1.06,
              fog=(56.0, 6.0, -12.0)),
    "D": dict(wb_hi=(-6.0, -27.0), wb_mid=(-4.0, -1.0), wb_sh=(1.0, -5.0),
              lock=0.75,
              rot=[(100, 32, -14.0), (78, 20, -8.0),
                   (60, 22, +9.0), (42, 22, +12.0), (25, 16, +6.0)],
              chroma=[(60, 20, 1.0), (76, 16, 1.12), (300, 50, 1.2)],
              shade=(4.0, -11.0, 0.9), key=(2.0, 16.0, 0.4), sat=1.16, mid=1.08,
              fog=(60.0, 6.0, -14.0)),
    "E": dict(wb_hi=(2.0, -20.0), wb_mid=(2.0, -9.0), wb_sh=(3.0, -5.0), lock=0.35,
              rot=[(62, 26, -9.0)],
              chroma=[(330, 40, 1.15), (290, 45, 1.25), (200, 40, 1.22), (55, 22, 0.9)],
              shade=(5.0, -6.0, 0.85), key=(6.0, 8.0, 0.3), sat=1.08,
              fog=(56.0, 12.0, -16.0)),
}

LAYER = {
    "sky":     dict(lo_in=30, hi_in=88, black=26, white=97, contrast=0.04, fog_k=0.0, hl=0.25),
    "clouds":  dict(lo_in=42, hi_in=89, black=38, white=98, contrast=0.06, fog_k=0.0, hl=0.3),
    "horizon": dict(lo_in=40, hi_in=86, black=34, white=96, contrast=0.06, fog_k=0.06),
    "far":     dict(lo_in=20, hi_in=76, black=16, white=90, contrast=0.06, fog_k=0.18, fog_lift=5.0, sat=0.98, hl=0.1),
    "overlay": dict(lo_in=0, hi_in=100, black=0, white=100, contrast=0.0),
    "mid":     dict(lo_in=11, hi_in=74, black=6, white=95, contrast=0.16, fog_k=0.04, fog_lift=1.0, hl=0.3),
    "near":    dict(lo_in=9, hi_in=70, black=4, white=84, contrast=0.16, sat=1.06, deep_chroma=1.1, hl=0.12),
    "ground":  dict(lo_in=12, hi_in=77, black=6, white=94, contrast=0.16, mid=1.06, sat=1.04, hl=0.25),
    "fg":      dict(lo_in=8, hi_in=74, black=4, white=88, contrast=0.12),
    "play":    dict(lo_in=10, hi_in=72, black=5, white=88, contrast=0.14, sat=1.0, fog_k=0.0, hl=0.12),
}

ZONE_LAYER = {
    ("A", "mid"): dict(mid=1.23),
    ("A", "ground"): dict(wb_hi=(-6.0, -40.0), wb_mid=(-6.0, -12.0), rot=[(40, 30, +10.0)], chroma=[(50, 30, 0.8)]),
    ("E", "mid"): dict(lo_in=9, hi_in=74, white=88, mid=1.32, fog_k=0.03, hl=0.14,
                       chroma=[(45, 26, 0.8), (290, 45, 0.8), (322, 36, 0.84)]),
    ("E", "near"): dict(lo_in=9, hi_in=70, white=86, mid=1.28, chroma=[(45, 26, 0.84), (290, 45, 0.82), (322, 36, 0.84)]),
    ("E", "far"): dict(lo_in=14, hi_in=66, black=9, white=58, fog_k=0.1, fog_lift=2.0, hl=0.0),
    ("E", "ground"): dict(lo_in=8, hi_in=80, mid=1.42, white=82, rot=[(335, 28, +22.0)],
                          chroma=[(15, 30, 0.9), (325, 45, 0.5), (285, 40, 0.5)]),
    ("E", "fg"): dict(lo_in=6, hi_in=70),
    ("E", "clouds"): dict(lo_in=34, hi_in=84, black=30, white=97, hl=0.35),
    ("E", "sky"): dict(lo_in=22, hi_in=80, black=20, white=96, hl=0.3),
    ("E", "horizon"): dict(lo_in=14, hi_in=78, black=10, white=95, contrast=0.1, fog_k=0.0),
    ("D", "far"): dict(lo_in=22, hi_in=74, black=18, white=90),
    ("D", "ground"): dict(rot=[(40, 28, +10.0)], wb_hi=(-5.0, -44.0), wb_mid=(-7.0, -9.0), mid=1.26, white=88,
                          contrast=0.2, lock=0.65),
    ("C", "ground"): dict(wb_hi=(0.0, -12.0), wb_mid=(-3.0, -13.0), chroma=[(40, 40, 0.84)], mid=1.08,
                          key=(4.0, 18.0, 0.6)),
    ("B", "far"): dict(lo_in=24, hi_in=76, black=20, white=92),
}

_L2_ZONE = dict(wb_hi=(0.0, 0.0), wb_mid=(0.0, 0.0), wb_sh=(0.0, 0.0), lock=0.6,
                rot=[(78, 20, -8.0), (86, 14, -6.0), (20, 24, +12.0)],
                chroma=[(205, 45, 0.84), (265, 45, 0.84), (310, 40, 0.9)],
                shade=(3.0, -7.0, 0.5), key=(2.0, 6.0, 0.25), sat=1.0, mid=1.0,
                fog=(72.0, -6.0, -16.0))
_L2_TONE = dict(lo_in=3.0, hi_in=97.0, black=3.0, white=97.0, contrast=0.05, mid=1.0, fog_k=0.0, fog_lift=0.0, hl=0.0,
                deep_chroma=1.0)
_L2_LAYER = {
    "sky": dict(),
    "clouds": dict(hl=0.08),
    "horizon": dict(),
    "far": dict(fog_k=0.06, fog_lift=1.0),
    "mid": dict(mid=0.92, contrast=0.12, hl=0.06, fog_k=0.07, fog_lift=1.0, chroma=[(40, 28, 0.9), (300, 35, 0.62)]),
    "near": dict(mid=1.15, contrast=0.06, sat=0.94, chroma=[(40, 28, 0.88)]),
    "play": dict(mid=1.25, contrast=0.04, sat=0.92, chroma=[(40, 28, 0.86)]),
    "ground": dict(mid=1.0, contrast=0.08, sat=0.86, chroma=[(40, 28, 0.9)], rot=[(30, 20, +7.0)]),
    "fg": dict(mid=1.25, contrast=0.04, sat=0.9),
    "overlay": dict(),
}
for _z in ("2A", "2B", "2C", "2D"):
    ZONE[_z] = dict(_L2_ZONE)
    for _l, _d in _L2_LAYER.items():
        ZONE_LAYER[(_z, _l)] = dict(_L2_TONE, **_d)

_L3_ZONE = dict(wb_hi=(0.0, 0.0), wb_mid=(0.0, 0.0), wb_sh=(0.0, 0.0), lock=0.7,
                rot=[(100, 32, -20.0), (78, 20, -8.0)],
                chroma=[(205, 45, 0.80), (265, 45, 0.70), (310, 40, 0.86)],
                shade=(0.0, 0.0, 0.0), key=(0.0, 0.0, 0.0), sat=1.0, mid=1.0,
                fog=(28.0, -6.0, -10.0))
_L3_TONE = dict(lo_in=0.0, hi_in=100.0, black=0.0, white=100.0, contrast=0.0, mid=1.0, fog_k=0.0, fog_lift=0.0, hl=0.0,
                deep_chroma=1.0)
_L3_LAYER = {"sky": dict(), "clouds": dict(), "horizon": dict(), "far": dict(fog_k=0.05), "mid": dict(),
             "near": dict(), "play": dict(), "ground": dict(), "fg": dict(), "overlay": dict()}
for _z in ("3A", "3B", "3C", "3D"):
    ZONE[_z] = dict(_L3_ZONE)
    for _l, _d in _L3_LAYER.items():
        ZONE_LAYER[(_z, _l)] = dict(_L3_TONE, **_d)

NAMES = {
    "sky_day": dict(wb_hi=(-2.0, -22.0), wb_mid=(0.0, -8.0), lock=0.5, chroma=[(300, 50, 1.08)]),
    "clouds_day_a": dict(wb_hi=(-2.0, -24.0), wb_mid=(0.0, -10.0)),
    "clouds_day_b": dict(wb_hi=(-2.0, -24.0), wb_mid=(0.0, -10.0)),
    "sky_gold": dict(wb_hi=(-4.0, -24.0), wb_mid=(-3.0, -8.0), lock=0.8),
    "clouds_gold": dict(wb_hi=(-5.0, -26.0), wb_mid=(-3.0, -10.0), lock=0.8),
    "mid_waterfall": dict(wb_hi=(-2.0, -9.0), wb_mid=(-3.0, -9.0), white=97, hi_in=74),
    "river": dict(wb_hi=(-2.0, -8.0), wb_mid=(-6.0, 0.0), wb_sh=(-4.0, 0.0), key=(1.0, 8.0, 1.0), mid=0.8),
    "mid_river": dict(wb_hi=(-4.0, -20.0), wb_mid=(-4.0, -12.0)),
    "mid_bridge": dict(white=78, black=5, sat=0.8, fog_k=0.12, fog_lift=0.0),
    "mid_watchtower": dict(white=80, black=5, sat=0.84, fog_k=0.10, fog_lift=0.0),
    "mid_stilt_huts": dict(white=84, sat=0.88, fog_k=0.08, fog_lift=0.0),
    "mid_bridge_arch": dict(white=86, sat=0.9, fog_k=0.06, fog_lift=0.0),
    "mid_camp": dict(white=74, black=5, mid=1.14, sat=0.84, fog_k=0.08, fog_lift=0.0),
    "sun": dict(wb_hi=(0.0, -4.0), wb_mid=(0.0, 0.0), lo_in=50, hi_in=94, black=48, white=98, fog_k=0.0),
}
NAMES["l2_mid_quarry"] = dict(fog_k=0.30, fog_lift=4.0, contrast=0.0, sat=0.85)
NAMES["l2_wall"] = NAMES["l2_wall_shade"] = dict(rot=[(35, 22, +9.0)], chroma=[(55, 26, 1.16)])
NAMES["l2_play_bench"] = NAMES["l2_play_cliff"] = dict(rot=[(35, 22, +9.0)], chroma=[(55, 26, 1.18)], contrast=0.14,
                                                       mid=1.10, hl=0.10, sat=1.0)
NAMES["l2_road"] = NAMES["l2_ground_crack"] = dict(rot=[(30, 24, +12.0)], chroma=[(36, 28, 0.72)])
NAMES["l2_mid_hoodoos"] = NAMES["l2_mid_hoodoos_s"] = dict(rot=[(35, 22, +9.0)], chroma=[(55, 26, 1.1)])

KIT_BASE = dict(lo_in=10, hi_in=80, black=7, white=95, contrast=0.10, mid=0.94,
                wb_hi=(-2.0, -18.0), wb_mid=(-1.0, -7.0), wb_sh=(1.0, -5.0), wb_keep=0.45, lock=0.7,
                rot=[(100, 30, +16.0)], chroma=[(62, 28, 0.94), (140, 45, 1.08), (220, 60, 1.15)],
                sat=1.08, shade=(1.0, -4.0, 0.5), key=(2.0, 12.0, 0.25), gamut_src=1.0)
KIT_ZONE = {"A": dict(rot=[(100, 30, +4.0)]), "B": dict(chroma=[(200, 40, 1.1)]),
            "C": dict(chroma=[(55, 30, 0.9)]), "D": dict(wb_hi=(-4.0, -16.0), lock=0.8,
                                                                         rot=[(100, 30, -12.0)]),
            "E": dict(chroma=[(30, 20, 1.04)])}
KIT_OF = {
    "plat.bough": "A", "plat.fungus": "A", "plat.lookout": "A", "block.log": "A",
    "bouncer.canopy": "A", "plat.raft": "B", "plat.plank": "B", "plat.plank_cracked": "B", "block.stub": "B",
    "block.pier": "B", "plat.stair": "C", "plat.scaffold": "C", "plat.slab": "C", "plat.slab_cracked": "C",
    "plat.gantry": "C", "plat.ledge": "C", "block.wall_low": "C", "block.step": "C", "block.fortwall": "C",
    "plat.watchtower": "D", "plat.mast": "D", "block.terrace": "D", "bouncer.tent": "D",
    "plat.lift": "E",
}

CAST_BASE = dict(lo_in=6, hi_in=84, black=5, white=96, contrast=0.08, mid=0.97,
                 wb_hi=(-2.0, -14.0), wb_mid=(-1.0, -5.0), wb_sh=(1.0, -3.0), wb_keep=0.8, lock=0.9,
                 cool_keep=1.0, rot=[], chroma=[], sat=1.04, shade=(1.0, -3.0, 0.5), key=(0.0, 0.0, 0.0),
                 gamut_src=1.0,
                 deep_chroma=1.0)
ROLE = {
    "hero": dict(chroma=[(62, 14, 1.06), (35, 12, 1.05)]),
    "enemy": dict(army=1),
    "boss": dict(lo_in=8, hi_in=86),
    "captive": dict(),
    "fx": dict(lo_in=4, hi_in=92, black=3, white=97, contrast=0.04, wb_hi=(-1.0, -10.0), wb_mid=(-1.0, -8.0),
               wb_sh=(0.0, -4.0), wb_keep=0.95, lock=1.0, rot=[], chroma=[], sat=1.04,
               shade=(0.0, 0.0, 0.0), key=(0.0, 0.0, 0.0), gamut_src=1.0),
    "ui": dict(lo_in=6, hi_in=88, black=5, white=97, contrast=0.06, wb_hi=(-2.0, -18.0), wb_mid=(-1.0, -7.0),
               wb_sh=(0.0, -3.0), wb_keep=0.7, lock=0.85, rot=[(100, 30, +12.0)], chroma=[(220, 60, 1.12)],
               sat=1.05, shade=(0.0, -2.0, 0.3), key=(0.0, 0.0, 0.0), gamut_src=1.0, dither=True),
    "title": dict(lo_in=21, hi_in=84, black=6, white=96, contrast=0.12, mid=1.04, wb_hi=(-3.0, -12.0),
                  wb_mid=(-2.0, -6.0), wb_sh=(2.0, -8.0), wb_keep=0.45, lock=0.85, rot=[],
                  chroma=[(330, 40, 1.12), (290, 45, 1.25), (35, 18, 1.04)], sat=1.04,
                  shade=(5.0, -5.0, 0.8), key=(4.0, 8.0, 0.3), hl=0.25, gamut_src=0.5, dither=True),
}
ROLE["plat"] = KIT_BASE
ROLE["prop"] = dict(KIT_BASE, chroma=[(62, 28, 0.96), (220, 60, 1.12)])
NAMES.update({
    "fx.splash_big": dict(wb_hi=(-1.5, -7.0), wb_mid=(0.0, -2.0), wb_sh=(0.0, 0.0), lock=0.3),
    "fx.splash": dict(wb_hi=(-1.5, -7.0), wb_mid=(0.0, -2.0), wb_sh=(0.0, 0.0), lock=0.3),
    "fx.explosion_ground": dict(smoke=(0.75, 9.0)), "fx.explosion_air": dict(smoke=(0.75, 9.0)),
    "fx.explosion_big": dict(smoke=(0.75, 11.0)), "fx.explosion": dict(smoke=(0.75, 9.0)),
    "fx.smoke": dict(smoke=(0.7, 8.0)),
    "fx.muzzle_shotgun": dict(smoke=(0.7, 6.0)), "fx.muzzle_launcher": dict(smoke=(0.7, 6.0)),
    "block.terrace": dict(wb_hi=(-4.0, -14.0), wb_mid=(-4.0, -13.0), wb_sh=(-2.0, -9.0), wb_keep=1.0,
                          chroma=[(88, 20, 0.82)]),
    "fx.smoke_puff": dict(smoke=(0.7, 6.0)),
    "fx.dust_land": dict(wb_mid=(-1.0, -8.0)), "fx.dust_slide": dict(wb_mid=(-1.0, -8.0)),
})
_VULTURE = dict(rot=[(78, 18, +16.0)], chroma=[(52, 16, 0.75)])
NAMES.update({k: _VULTURE for k in ("vulture.body", "vulture.body.worn", "vulture.doorframe", "vulture.doorframe.worn",
                                    "vulture.bay", "vulture.death", "proj.vbomb", "proj.vbomb.dud")})
_L2_TRUCK = dict(sat=0.8)
NAMES.update({k: _L2_TRUCK for k in ("truck.1", "truck.2", "truck.3", "truck.4", "truck.supply", "truck.wheel")})
_L2_STONE = dict(sat=0.62, mid=1.12)
_L2_TIMBER = dict(sat=0.85, mid=1.06)
NAMES.update({k: _L2_STONE for k in ("l2.ramp", "l2.rock.a", "l2.rock.b", "l2.boulder", "l2.rubble.a", "l2.rubble.b",
                                     "l2.rubble.c", "l2.block")})
NAMES.update({k: _L2_TIMBER for k in ("l2.barricade", "l2.plank.a", "l2.plank.b", "l2.plank.c")})
_L2_MORTAR_WALL = dict(sat=0.8, mid=1.4, white=75)
NAMES.update({"mortar": dict(), "biker": dict(), "proj.mortar": dict(),
              "pillbox": dict(sat=0.8, mid=1.06), "mortar.wall": _L2_MORTAR_WALL, "mortar.step": _L2_MORTAR_WALL})
NAMES["l3.plate"] = dict(chroma=[(60, 45, 0.2)], mid=0.84)
NAMES.update({"sapper": dict(), "diver": dict(), "welder": dict(), "proj.satchel": dict(), "proj.harpoon": dict()})


ARMY_PAINT = "#2b4c82"
ARMY_HULL = (-0.06, 0.70)
ARMY_SHADE_HUE = 10.0
ARMY_LIGHT_K = 1.0
ARMY_SHEEN = (1.0, 1.55, 0.42)
ARMY_DEEP = (0.45, 0.65)

_OK1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                 [0.0883024619, 0.2817188376, 0.6299787005]])
_OK2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                 [0.0259040371, 0.7827717662, -0.8086757660]])
_OK1I, _OK2I = np.linalg.inv(_OK1), np.linalg.inv(_OK2)


def oklab8(rgb):
    with np.errstate(all="ignore"):
        return np.cbrt(srgb_to_lin(np.asarray(rgb, np.float64) / 255.0) @ _OK1.T) @ _OK2.T


def oklab_to8(lab):
    with np.errstate(all="ignore"):
        lin = np.clip(((np.asarray(lab, np.float64) @ _OK2I.T) ** 3) @ _OK1I.T, 0, 1)
    return lin_to_srgb(lin) * 255.0


def hex_lch(hx):
    lab = oklab8([int(hx[i:i + 2], 16) for i in (1, 3, 5)])
    return float(lab[0]), float(np.hypot(lab[1], lab[2])), float(np.degrees(np.arctan2(lab[2], lab[1])) % 360)


def army_target(target=None, hull=False):
    tL, tC, th = hex_lch(target or ARMY_PAINT)
    if hull:
        tL, tC = tL + ARMY_HULL[0], tC * ARMY_HULL[1]
    return tL, tC, th


def army_tone(L, ref_L, C=None, ref_C=None, target=None, hull=False):
    tL, tC, th = army_target(target, hull)
    L = np.asarray(L, np.float64)
    t = L / ref_L
    Ln = np.where(t <= 1, tL * t, tL + (L - ref_L) * ARMY_LIGHT_K)
    s0, s1, sk = ARMY_SHEEN
    d0, dk = ARMY_DEEP
    w = (1 - (1 - sk) * _ss(s0, s1, t)) * (1 - (1 - dk) * (1 - _ss(d0, 1.0, t)))
    Cn = tC * w
    if C is not None:
        Cn = Cn * np.clip(np.asarray(C, np.float64) / ref_C, 0.0, 1.6) ** 0.5
    hn = np.radians(th + ARMY_SHADE_HUE * np.clip((ref_L - L) / 0.15, -0.6, 1.5))
    return np.stack([np.clip(Ln, 0, 0.97), Cn * np.cos(hn), Cn * np.sin(hn)], -1)


ARMY_PAINTED = (-20.0, 25.0, 0.05, 0.002)
ARMY_STEEL_REF = 0.52
ARMY_FACE = (1.5, -0.4, 2.8, 0.12)
ARMY_MIN_PLATE = 0.6
ARMY_UPRIGHT = 0.34
ARMY_REACH = 8.5
ARMY_STRIPE = 0.07
ARMY_HEAD = 5.0
ARMY_SAME = (0.08, 0.008)
ARMY_JAW = (2.0, -0.4, 3.4, 0.5, 0.47)


def army_lenses(a):
    r, g, b, al = [a[:, :, i].astype(np.int32) for i in range(4)]
    m = (al > 200) & (g > 120) & (g - r > 22) & (g >= b - 12) & (b > 90)
    m = ndimage.binary_opening(m, structure=np.ones((3, 3)))
    if m.sum() < 30:
        return None
    lab, n = ndimage.label(m)
    ar = ndimage.sum(m, lab, range(1, n + 1))
    keep = [k + 1 for k in np.argsort(ar)[::-1][:2] if ar[k] >= 0.25 * ar.max()]
    ys, xs = np.nonzero(np.isin(lab, keep))
    y2, x2 = np.nonzero(lab == 1 + int(np.argmax(ar)))
    return dict(gx=float(xs.mean()), gy=float(ys.mean()), lh=float(max(y2.max() - y2.min(), x2.max() - x2.min()) + 1))


def army_glow(a):
    r, g, b = [a[:, :, i].astype(np.int32) for i in range(3)]
    lens = (a[:, :, 3] > 128) & (g > 80) & (g - r > 22) & (g >= b - 12) & (b > 60)
    return ndimage.binary_dilation(ndimage.binary_fill_holes(lens), iterations=2)


def army_plates(a, lh=None, jaw=False):
    lab8 = oklab8(a[:, :, :3])
    L, C = lab8[..., 0], np.hypot(lab8[..., 1], lab8[..., 2])
    op = a[:, :, 3] > 128
    paint = op & (L > 0.40) & (L < 0.80) & (C < 0.045)
    white = op & (L >= 0.78) & (C < 0.075)
    g = army_lenses(a)
    ys = np.nonzero(op.any(1))[0]
    lh = lh or 0.04 * max(1, (ys.max() - ys.min() + 1) if len(ys) else 1)
    gs = max(g["lh"], lh) if g else lh
    white = white & ~army_glow(a)
    reg = paint | white
    lab, n = ndimage.label(reg)
    if not n:
        return lab, [], paint, white
    wl, wn = ndimage.label(white)
    stripe = np.isin(wl, 1 + np.nonzero(ndimage.sum(white, wl, range(1, wn + 1)) >= ARMY_STRIPE * gs ** 2)[0])
    idx = np.arange(1, n + 1)
    area = ndimage.sum(reg, lab, idx)
    wa = ndimage.sum(stripe, lab, idx)
    pa = ndimage.sum(paint, lab, idx)
    objs = ndimage.find_objects(lab)
    thin = np.array([min(s[0].stop - s[0].start, s[1].stop - s[1].start) for s in objs], float)
    base = (pa >= 0.3 * area) & (area >= 0.002 * op.sum()) & (thin >= 1.2 * lh)
    small = np.zeros_like(base)
    if g:
        small = base & (area < ARMY_MIN_PLATE * gs ** 2) & (wa < ARMY_FACE[3] * area)
        base &= ~small
    ok = base & (wa >= 0.05 * area)
    pad = max(6, int(round(0.25 * lh)), int(round(0.012 * op.shape[0])))
    for k in np.nonzero(base & ~ok)[0]:
        sy, sx = objs[k]
        y0, y1, x0, x1 = max(0, sy.start - pad), sy.stop + pad, max(0, sx.start - pad), sx.stop + pad
        near = ndimage.binary_dilation(lab[y0:y1, x0:x1] == k + 1, iterations=pad)
        ok[k] = (stripe[y0:y1, x0:x1] & near).sum() >= 0.05 * area[k]
    fx, f0, f1, fa, fl = ARMY_JAW
    for k in (np.nonzero((pa >= 0.3 * area) & ~ok)[0] if jaw and g else []):
        sy, sx = objs[k]
        cx, cy = (sx.start + sx.stop) / 2, (sy.start + sy.stop) / 2
        if abs(cx - g["gx"]) <= fx * gs and f0 * gs <= cy - g["gy"] <= f1 * gs and area[k] >= fa * gs ** 2:
            sl = (lab[sy, sx] == k + 1) & paint[sy, sx]
            ok[k] = float(np.median(L[sy, sx][sl])) >= fl
    cen = {k: ndimage.center_of_mass(lab[objs[k]] == k + 1) for k in np.nonzero(ok)[0]}
    cen = {k: (objs[k][0].start + cy, objs[k][1].start + cx) for k, (cy, cx) in cen.items()}
    ref = (g["gy"], g["gx"]) if g else (cen[max(cen, key=lambda k: area[k])] if cen else None)
    for k in cen:
        if np.hypot(cen[k][0] - ref[0], cen[k][1] - ref[1]) > ARMY_REACH * gs:
            ok[k] = False
    tone = {}
    def _tone(k):
        if k not in tone:
            sy, sx = objs[k]
            sl = (lab[sy, sx] == k + 1) & paint[sy, sx]
            tone[k] = (float(np.median(L[sy, sx][sl])), float(np.median(C[sy, sx][sl]))) if sl.any() else (0.0, 1.0)
        return tone[k]
    kept = set(idx[ok].tolist())
    cand = (pa >= 0.3 * area) & (area >= 0.002 * op.sum()) & (thin >= 0.8 * lh)
    for k in np.nonzero(cand & ~ok)[0] if ref is not None else []:
        sy, sx = objs[k]
        py, px = np.nonzero(lab[sy, sx] == k + 1)
        if np.hypot(sy.start + py - ref[0], sx.start + px - ref[1]).min() > ARMY_HEAD * gs:
            continue
        y0, y1, x0, x1 = max(0, sy.start - 3), sy.stop + 3, max(0, sx.start - 3), sx.stop + 3
        sub = lab[y0:y1, x0:x1]
        for j in kept & set(np.unique(sub[ndimage.binary_dilation(sub == k + 1, iterations=3)]).tolist()):
            (l0, c0), (l1, c1) = _tone(k), _tone(j - 1)
            if abs(l0 - l1) <= ARMY_SAME[0] and c0 <= c1 + ARMY_SAME[1]:
                ok[k] = True
                break
    if g and not jaw and len(ys) and g["gy"] - ys.min() <= ARMY_UPRIGHT * (ys.max() - ys.min() + 1):
        fx, f0, f1, fw = ARMY_FACE
        for k in np.nonzero(ok)[0]:
            sy, sx = objs[k]
            cx = (sx.start + sx.stop) / 2
            if (abs(cx - g["gx"]) <= fx * gs and sy.start >= g["gy"] + f0 * gs
                    and sy.stop <= g["gy"] + f1 * gs and wa[k] < fw * area[k]):
                ok[k] = False
    return lab, list(idx[ok]), paint, white


def army_steel_mask(a, lh=None, jaw=False):
    lab, keep, paint, white = army_plates(a, lh, jaw)
    kept = np.isin(lab, keep)
    m = kept & paint
    if not m.any():
        return np.zeros(a.shape[:2])
    lab8 = oklab8(a[:, :, :3])
    L, C = lab8[..., 0], np.hypot(lab8[..., 1], lab8[..., 2])
    dark = (a[:, :, 3] > 128) & (L > 0.2) & (L <= 0.40) & (C < 0.045)
    dl, _dn = ndimage.label(dark)
    touching = set(np.unique(dl[ndimage.binary_dilation(kept, iterations=2) & dark]).tolist()) - {0}
    pboxes = [(o[1].start - 4, o[0].start - 4, o[1].stop + 4, o[0].stop + 4)
              for k, o in enumerate(ndimage.find_objects(lab)) if (k + 1) in keep]
    dobj = ndimage.find_objects(dl)
    add = [d for d in touching if any(dobj[d - 1][1].start >= x0 and dobj[d - 1][1].stop <= x1 and
                                      dobj[d - 1][0].start >= y0 and dobj[d - 1][0].stop <= y1
                                      for x0, y0, x1, y1 in pboxes)]
    if add:
        shade = np.isin(dl, add)
        m = m | shade
        paint = paint | shade
    near = ndimage.binary_dilation(m, iterations=1) & paint & ~white
    return np.clip(ndimage.gaussian_filter((m | near).astype(np.float64), 0.6) * (paint | near) * ~army_glow(a), 0, 1)


def army_paint(a, m, ref_L, C_ref=None, hull=False):
    a = np.asarray(a)
    lab = oklab8(a[:, :, :3])
    C = np.hypot(lab[..., 1], lab[..., 2]) if C_ref else None
    new = army_tone(lab[..., 0], ref_L, C, C_ref, hull=hull)
    out = lab + (new - lab) * np.asarray(m, np.float64)[..., None]
    res = a.copy()
    res[..., :3] = np.clip(oklab_to8(out) + 0.5, 0, 255).astype(np.uint8)
    return res


def army_painted(a):
    op = a[:, :, 3] > 128
    if not op.any():
        return False
    lab = oklab8(a[:, :, :3][op])
    th = hex_lch(ARMY_PAINT)[2]
    d = (np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) - th + 180) % 360 - 180
    lo, hi, c0, share = ARMY_PAINTED
    return float(((d >= lo) & (d <= hi) & (np.hypot(lab[:, 1], lab[:, 2]) >= c0)).mean()) >= share


def army_steel(arr, ref_L=None, jaw=False):
    if arr.shape[-1] != 4:
        return arr
    ys, xs = np.nonzero(arr[:, :, 3] > 24)
    if not len(xs):
        return arr
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = arr[y0:y1, x0:x1]
    if army_painted(sub) or army_lenses(sub) is None:
        return arr
    m = army_steel_mask(sub, jaw=jaw)
    if not (m > 0.02).any():
        return arr
    out = arr.copy()
    out[y0:y1, x0:x1] = army_paint(sub, m, ref_L or ARMY_STEEL_REF)
    return out


def army_on(role, name=None):
    return int(params(role, name=name).get("army", 0))


NAMES["vulture.cmdr"] = dict(NAMES.get("vulture.cmdr", {}), army=1)
NAMES["heavy"] = dict(NAMES.get("heavy", {}), army=2)


ROLES = ("bg", "plat", "prop", "fx", "hero", "enemy", "boss", "captive", "ui", "title")
LAYERS = tuple(LAYER)


def _norm_name(name):
    if not name:
        return None
    n = os.path.splitext(os.path.basename(str(name)))[0]
    for pre in ("plat", "block", "bouncer", "prop", "fx", "ui", "pickup", "proj", "debris"):
        if n.startswith(pre + "_"):
            n = pre + "." + n[len(pre) + 1:]
            break
    if n.endswith("_v2") or n.endswith("_in"):
        n = n.rsplit("_", 1)[0]
    return n


def _merge(p, q):
    for k, v in q.items():
        if k in ("rot", "chroma"):
            p[k] = list(p[k]) + list(v)
        elif k == "sat":
            p[k] = p[k] * v
        else:
            p[k] = v
    return p


def params(role, zone=None, layer=None, name=None):
    if role not in ROLES:
        raise ValueError(f"gradelib: unknown role {role!r} (one of {ROLES})")
    n = _norm_name(name)
    p = copy.deepcopy(DEFAULT)
    if role == "bg":
        z = str(zone).upper() if zone and str(zone).upper() in ZONE else (zone or "A")[0].upper()
        _merge(p, BG_BASE)
        _merge(p, ZONE.get(z, {}))
        if layer in LAYER:
            _merge(p, LAYER[layer])
        _merge(p, ZONE_LAYER.get((z, layer), {}))
    elif role in ("plat", "prop"):
        z = (zone or KIT_OF.get(n or "", "") or "")[:1].upper()
        _merge(p, ROLE[role])
        if z in KIT_ZONE:
            _merge(p, KIT_ZONE[z])
    else:
        if role in ("hero", "enemy", "boss", "captive"):
            _merge(p, CAST_BASE)
        _merge(p, ROLE[role])
    if n in NAMES:
        _merge(p, NAMES[n])
    if name and name in NAMES and name != n:
        _merge(p, NAMES[name])
    return p


def transform_lab(lab, p):
    L, a, b = lab[..., 0].copy(), lab[..., 1].copy(), lab[..., 2].copy()
    C0 = np.hypot(a, b)
    h0 = np.degrees(np.arctan2(b, a)) % 360
    lo, hi = p["lo_in"], p["hi_in"]
    t = (L - lo) / max(1e-3, hi - lo)
    tc = np.clip(t, 0, 1)
    w_hi = _ss(0.45, 0.95, tc)
    w_sh = 1 - _ss(0.05, 0.45, tc)
    w_mid = np.clip(1 - w_hi - w_sh, 0, 1)
    keep = 1 - p["wb_keep"] * _ss(10, 55, C0)
    keep = keep * (1 - p["cool_keep"] * _hue_w(h0, 262, 50) * _ss(3, 9, C0))
    da = (p["wb_hi"][0] * w_hi + p["wb_mid"][0] * w_mid + p["wb_sh"][0] * w_sh) * keep
    db = (p["wb_hi"][1] * w_hi + p["wb_mid"][1] * w_mid + p["wb_sh"][1] * w_sh) * keep
    a1, b1 = a + da, b + db
    C1 = np.hypot(a1, b1)
    h1 = np.degrees(np.arctan2(b1, a1)) % 360
    warm = _ss(14, 26, h0) * (1 - _ss(76, 90, h0)) * _ss(12, 30, C0) * p["lock"]
    h = h1 + _angdiff(h0, h1) * warm
    C = C1
    cw = _ss(4, 14, C)
    dh = np.zeros_like(h)
    for c, w, d in p["rot"]:
        dh += _hue_w(h, c, w) * d
    h = h + dh * cw
    k = np.ones_like(C)
    for c, w, f in p["chroma"]:
        k *= 1 + (f - 1) * _hue_w(h, c, w) * cw
    C = C * k * p["sat"]
    B, W = p["black"], p["white"]
    s = p["contrast"]
    g = p["mid"]

    def curve(x):
        x = np.clip(x, 0, 1) ** g
        return x - s * np.sin(2 * np.pi * x) / (2 * np.pi)

    eps = 1e-3
    s0 = (curve(np.array(eps)) - curve(np.array(0.0))) / eps * (W - B)
    s1 = (curve(np.array(1.0)) - curve(np.array(1 - eps))) / eps * (W - B)
    s0 = float(max(s0, 1e-3))
    s1 = float(max(s1, 1e-3))
    L2 = B + (W - B) * curve(t)
    below = t < 0
    if B > 0:
        L2 = np.where(below, B * np.exp(np.minimum(t, 0) * s0 / B), L2)
    above = t > 1
    room = max(100.0 - W, 0.5)
    L2 = np.where(above, 100.0 - room * np.exp(-np.maximum(t - 1, 0) * s1 / room), L2)
    gL = np.clip(L2 / np.maximum(L, 1.0), 0.6, 1.6) ** 0.45
    C = C * gL
    if p["hl"]:
        L2 = L2 + p["hl"] * _ss(55, 88, L2) * (100 - L2)
    deep = 1 + (p["deep_chroma"] - 1) * (1 - _ss(8, 22, L2))
    C = C * deep
    hr = np.radians(h)
    a2, b2 = C * np.cos(hr), C * np.sin(hr)
    sa, sb, sk = p["shade"]
    ka, kb, kk = p["key"]
    ws = (1 - _ss(12, 45, L2)) * sk
    wk = _ss(55, 90, L2) * kk * (1 - _ss(12, 40, C))
    a2 = a2 + sa * ws + ka * wk
    b2 = b2 + sb * ws + kb * wk
    sg, sd = p["smoke"]
    if sg or sd:
        wsm = (1 - _ss(18, 30, C0)) * (1 - _ss(84, 93, L)) * (1 - _ss(82, 96, h0) * _ss(8, 16, C0))
        L2 = L2 - sd * wsm * _ss(30, 60, L2)
        a2 = a2 + (1.0 - a2) * sg * wsm
        b2 = b2 + (4.0 - b2) * sg * wsm
    fk = p["fog_k"]
    if fk > 0:
        fL, fa, fb = p["fog"]
        lift = p["fog_lift"] * (1 - _ss(10, 50, L2))
        L2 = L2 + (fL - L2) * fk * 0.6 + lift
        a2 = a2 + (fa - a2) * fk
        b2 = b2 + (fb - b2) * fk
    return np.stack([np.clip(L2, 0, 100), a2, b2], -1)


def gamut_map(lab, src=None, k=0.0):
    lab = np.array(lab, dtype=np.float64, copy=True)
    lin = lab_to_lin(lab)
    bad = ((lin < -1e-4) | (lin > 1 + 1e-4)).any(-1)
    if bad.any() and src is not None and k > 0:
        tg, sr = lab[bad], src[bad]
        lo = np.zeros(len(tg))
        hi = np.ones(len(tg))
        for _ in range(14):
            m = (lo + hi) / 2
            li = lab_to_lin(sr + (tg - sr) * m[:, None])
            ok = ((li >= -1e-4) & (li <= 1 + 1e-4)).all(-1)
            lo = np.where(ok, m, lo)
            hi = np.where(ok, hi, m)
        lab[bad] = tg + (sr + (tg - sr) * lo[:, None] - tg) * k
        lin = lab_to_lin(lab)
        bad = ((lin < -1e-4) | (lin > 1 + 1e-4)).any(-1)
    if bad.any():
        sub = lab[bad]
        lo = np.zeros(len(sub))
        hi = np.ones(len(sub))
        for _ in range(14):
            m = (lo + hi) / 2
            t = sub.copy()
            t[:, 1:] *= m[:, None]
            li = lab_to_lin(t)
            ok = ((li >= -1e-4) & (li <= 1 + 1e-4)).all(-1)
            lo = np.where(ok, m, lo)
            hi = np.where(ok, hi, m)
        t = sub.copy()
        t[:, 1:] *= lo[:, None]
        lin[bad] = lab_to_lin(t)
    return np.clip(lin, 0, 1)


_CACHE = {}


def _key(p):
    return hashlib.sha1(json.dumps(p, sort_keys=True, default=list).encode()).hexdigest()


def eval_colours(rgb, p, chunk=1 << 19):
    out = np.empty((len(rgb), 3), np.float32)
    for s in range(0, len(rgb), chunk):
        lab = rgb8_to_lab(rgb[s:s + chunk])
        out[s:s + chunk] = lin_to_srgb(gamut_map(transform_lab(lab, p), lab, p["gamut_src"])) * 255.0
    return out


def apply_exact(rgb, p):
    packed = (rgb[:, 0].astype(np.uint32) << 16) | (rgb[:, 1].astype(np.uint32) << 8) | rgb[:, 2].astype(np.uint32)
    present = np.zeros(1 << 24, bool)
    present[packed] = True
    uniq = np.flatnonzero(present).astype(np.uint32)
    k = _key(p)
    memo = _CACHE.setdefault(k, {})
    if len(_CACHE) > 64:
        _CACHE.clear()
        memo = _CACHE.setdefault(k, {})
    if len(uniq) <= 4096:
        todo = [c for c in uniq.tolist() if c not in memo]
        if todo:
            t = np.asarray(todo, np.uint32)
            cols = np.stack([(t >> 16) & 255, (t >> 8) & 255, t & 255], -1).astype(np.uint8)
            for c, v in zip(todo, eval_colours(cols, p)):
                memo[c] = v
        vals = np.stack([memo[c] for c in uniq.tolist()]).astype(np.float32)
    else:
        cols = np.stack([(uniq >> 16) & 255, (uniq >> 8) & 255, uniq & 255], -1).astype(np.uint8)
        vals = eval_colours(cols, p)
    idx = np.zeros(1 << 24, np.int32)
    idx[uniq] = np.arange(len(uniq), dtype=np.int32)
    return vals[idx[packed]]


def _dither(h, w):
    y = np.arange(h, dtype=np.uint32)[:, None]
    x = np.arange(w, dtype=np.uint32)[None, :]
    v = (x * np.uint32(73856093)) ^ (y * np.uint32(19349663))
    v = (v ^ (v >> np.uint32(13))) * np.uint32(1274126177)
    v = v ^ (v >> np.uint32(16))
    return (v & np.uint32(0xFFFF)).astype(np.float32) / 65535.0 - 0.5


def grade_array(arr, p):
    h, w = arr.shape[:2]
    rgb = arr[..., :3].reshape(-1, 3)
    out = apply_exact(rgb, p)
    if arr.shape[-1] == 4:
        al = arr[..., 3].reshape(-1)
        edge = (al > 0) & (al < 128)
        if edge.any():
            src = rgb[edge].astype(np.float64)
            lab_s = rgb8_to_lab(src)
            lab_o = rgb8_to_lab(out[edge].astype(np.float64))
            cs = np.hypot(lab_s[:, 1], lab_s[:, 2])
            co = np.hypot(lab_o[:, 1], lab_o[:, 2])
            k = np.minimum(1.0, (cs + 2.0) / np.maximum(co, 1e-6))
            lab_o[:, 1:] *= k[:, None]
            out[edge] = (lin_to_srgb(gamut_map(lab_o)) * 255.0).astype(np.float32)
    if p.get("dither"):
        out = out.reshape(h, w, 3) + _dither(h, w)[..., None]
        out = out.reshape(-1, 3)
    res = arr.copy()
    res[..., :3] = np.clip(out + 0.5, 0, 255).astype(np.uint8).reshape(h, w, 3)
    return res


def grade(img, role, zone=None, layer=None, name=None):
    p = params(role, zone, layer, name)
    mode = img.mode
    if mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")
        mode = "RGBA"
    arr = np.asarray(img)
    if p["army"] and role != "enemy" and mode == "RGBA":
        arr = army_steel(arr, jaw=p["army"] == 2)
    return Image.fromarray(grade_array(arr, p), mode)


def grade_rgb(rgb, role, zone=None, layer=None, name=None):
    p = params(role, zone, layer, name)
    a = np.asarray(rgb, np.uint8)
    sh = a.shape
    return np.clip(apply_exact(a.reshape(-1, 3), p) + 0.5, 0, 255).astype(np.uint8).reshape(sh)


def _table():
    rows = []
    for z in "ABCDE":
        for layer in LAYERS:
            rows.append((f"bg {z} {layer}", params("bg", z, layer)))
    for r in ROLES:
        if r != "bg":
            rows.append((r, params(r)))
    keys = ["lo_in", "hi_in", "black", "white", "contrast", "mid", "wb_hi", "wb_mid", "wb_sh", "wb_keep", "lock",
            "sat", "shade", "key", "fog_k"]
    for label, p in rows:
        print(f"{label:16s} " + "  ".join(f"{k}={p[k]}" for k in keys))


if __name__ == "__main__":
    if "--table" in sys.argv:
        _table()
    elif len(sys.argv) >= 4:
        src, dst, role = sys.argv[1:4]
        rest = sys.argv[4:] + [None] * 3
        im = Image.open(src)
        grade(im.convert("RGBA") if im.mode not in ("RGB", "RGBA") else im, role, rest[0], rest[1], rest[2]).save(dst)
    else:
        print("usage: python3 tools/gradelib.py --table | IN OUT role [zone] [layer] [name]")
