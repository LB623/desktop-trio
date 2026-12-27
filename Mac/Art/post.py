"""Shared paper, glints and eye highlights for the two postal couriers."""
from dataclasses import fields
from math import sin, pi
import ink as p
from performance import ease, mix

INK = '211837'


def blend(start, finish, t):
    return type(start)(*(mix(getattr(start, k.name), getattr(finish, k.name), t)
                         for k in fields(start)))


def eye(x, y, gaze, up, blink, smile, iris, glint):
    p.move(x, y)
    if blink < .83:
        p.move(0, 1.4*blink, 0, 1, 1-.93*blink)
        p.oval('fffbee', 0, 0, 5.48, 6.31, 1.22, INK)
        p.move(gaze*1.22, -up*1.13)
        p.oval(INK, 0, .06, 4.71, 5.79)
        p.poly(iris, -4.11, 1.01, (-3.7, 5.75, 3.41, 6.84, 4.15, 1.29),
               (1.91, 3.35, -1.9, 3.17, -4.11, 1.01))
        p.oval(glint, .31, 4.07, 1.86, .78)
        p.oval('ffffff', -1.49, -2.36, 1.96, 1.87)
        p.box('fff7de', 1.04, -.19, 1.74, 1.56)
        p.end()
        p.end()
    if blink > .62:
        arch = (3.9-8*smile)*ease((blink-.65)/.34)
        p.line(INK, 1.94*ease((blink-.62)/.2), -4.77, 1.13, (-2, 1+arch, 2, 1+arch, 4.83, 1.11))
    p.end()


def glint(x, y, scale):
    if scale < .09:
        return
    p.move(x, y, 0, scale, scale)
    p.poly('ffc533', 0, -4.94, (1.13, -1.06), (4.07, 0), (1.09, .98),
           (0, 4.97), (-1.1, 1), (-4.16, 0), (-1.28, -.94), sw=1.15, edge='76334d')
    p.box('fffed4', -.71, -1.51, 1.35, 2.95)
    p.end()


def paper(x, y, angle, size, fold=0):
    if size < .04:
        return
    # The left corners tuck in as the top right corner becomes the nose.
    p.move(x, y, angle, size, size*(1-.53*sin(pi*fold)))
    tip = (8.71+1.38*fold, -6.15-.93*fold)
    heel = (-8.7+4.41*fold, 6.15+.5*fold)
    tail = (-8.7-1.21*fold, -6.15+4.43*fold)
    foot = (8.71-5.22*fold, 6.15-.58*fold)
    crease = (mix(0, -4.27, fold), mix(1.24, 1.91, fold))
    p.poly('7ac8ed', *heel, tail, tip, foot, sw=1.89, edge=INK)
    p.poly('fff4d9', *heel, tip, foot, sw=1.1, edge='3c4b7b')
    p.poly('fffef2', *tail, tip, crease, sw=1.05, edge='34486c')
    p.poly('ff7893', -7.91+4*fold, 4.88, (-6.18+4*fold, 3.21), (-5.02+3*fold, 4.69))
    if fold < .92:
        p.move(*crease, 0, 1-fold, 1-fold)
        p.path('ff4860', [0, 2.38, (-4.74, -.89, -1.7, -3.61, 0, -1.62),
                         (1.71, -3.61, 4.74, -.89, 0, 2.38)], .84, '8d284a')
        p.box('ffdfb9', -1.67, -1.41, 1, .84)
        p.end()
    if fold > .02:
        p.line('447ecc', 1.03*fold, *heel, crease, tip)
    p.end()
