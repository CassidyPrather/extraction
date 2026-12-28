"""Everybody's handwriting. One alphabet of pen strokes, drawn here, and six people who write it their own way on
the paper they had. The words come from game/letters.gd and nowhere else; the ink goes to build/ink.*.png, named
after the words, for tools/pack.gd. Usage: cd tools && python3 hand.py [../build | proof.png]"""
import sys, re, json, math, hashlib, os, glob
import numpy as np
from multiprocessing import Pool
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates

# ---- the alphabet ----
# x,y in tenths of a small letter's height, the line at 0, a curve through them all. / lifts the pen, * turns a corner.
# ~ only to begin a word, < only when joined to the letter before, ^ only when not joined to the next.
PRINT = dict(
    a='8.4,8.8 5.2,10 1.8,7.6 1,3.6 3.2,.1 6.4,2.4 8.5,9.2* 8.4,3.2 9.2,.2 ^11,.9', b='1.4,20* 1.2,10 1.2,.6* 1.6,6 4.6,10 7.8,8 8.2,3.4 5.2,0 1.4,1.6', c='8,8 5.4,10 1.8,7.6 1.2,3 4.2,0 ^8.4,1.8',
    d='8.2,8.4 5.2,10 1.7,7.4 1,3.2 3.4,0 6.8,2.6 8.4,9 8.8,20* 8.5,3 9.4,.2 ^11,.9', e='1.3,5 5,5.4 7.9,7 6.6,9.6 3.6,9.7 1.2,5.6 2.4,1 5.4,0 ^8.6,1.9', f='7.8,18 5.8,20 3.7,17.4 3.4,10 3.3,0 / .6,10 7,10.4',
    g='8.2,8.6 5.2,10 1.7,7.4 1.2,3.2 3.6,.4 6.8,2.8 8.3,9.2* 8.4,0 7.6,-6 4.2,-8.6 .8,-6.6', h='1.4,20* 1.2,.2* 1.5,5.4 4.6,9.8 7.2,8.4 7.5,4 7.9,.3 ^9.4,.6', i='1.2,10* 1.1,3 1.8,.2 ^3.4,.8 / 1.5,14.4 1.9,14',
    j='3.6,10* 3.7,-2 2.6,-7 -.8,-8.4 / 3.9,14.4 4.3,14', k='1.4,20* 1.2,0 / 7.4,9.8 1.7,4.4* 8.2,.1', l='1.4,20* 1.3,3 2,.2 ^3.6,.7', m='1.2,9.8* 1.2,.2* 1.5,6 4,9.8 6,8.4 6.2,.3* 6.5,6 9,9.8 11.2,8.4 11.5,3 12,.2 ^13.6,.7',
    n='1.2,9.8* 1.2,.2* 1.5,5.6 4.6,9.9 7.1,8.4 7.4,3.4 8,.2 ^9.6,.7', o='5,10 1.8,7.8 1,3.8 4,0 7.6,2.4 8.2,6.6 5.2,10 3.8,9.7', p='1.3,9.8* 1.2,-8.6* 1.4,5.5 4.4,9.9 7.8,8 8,3 5,0 1.4,1.9',
    q='8.2,8.6 5.2,10 1.7,7.4 1.2,3.2 3.6,.4 6.8,2.8 8.3,9.2* 8.3,-8.4 10.4,-6.4', r='1.2,9.8* 1.2,.2* 1.5,6 3.8,9.6 6.6,9.4', s='7.2,8.4 4.6,10 2,8.2 4.2,5.4 7,3 4.8,0 1,1.4', t='3.4,15* 3.1,3 4.4,0 ^7.2,1.2 / .4,10 7,10.4',
    u='1.2,10* 1.1,3.2 3.6,0 6.6,2.6 7.6,9.8* 7.6,3 8.4,.2 ^10,.8', v='1,10* 4.3,.1* 7.9,10', w='1,10* 3.6,.1* 6.3,8.6* 8.9,.1* 11.8,10', x='1.2,9.9 7.6,.1 / 7.6,9.9 .8,.1',
    y='1.2,10* 1.6,4 4.2,1.2 7.4,4 8,9.8* 7.6,-2 5.6,-7.6 1.4,-7.8', z='1.2,9.6 7.4,9.8* 1,.2* 8,.4',
    A='0,0 6.4,18* 11.6,0 / 2.4,6.4 10,6.6', B='1.6,17.6* 1.2,0 / .6,17.4 6,18.2 9,14.4 6.4,10.2 2,9.4* 8,9 10.4,4.8 7,.2 .6,.2', C='11.6,15 8,18 3,15.4 .9,8.6 3.4,1.8 8,0 12.2,2.8', D='1.6,17.6 1.3,.2 / .2,17.4 6,17.8 11.6,13.4 12,6.4 7.4,.8 .4,.2',
    E='9.2,17.6 1.5,17.4* 1.3,.2* 9.6,.4 / 1.5,9.4 8,9.7', F='9.4,17.6 1.5,17.4* 1.3,-.2 / 1.5,9.2 7.8,9.6', G='11.4,15.2 8,18 3,15.2 .9,8.4 3.4,1.6 8,.2 11.4,3 11.7,8* 7.4,8', H='1.4,18 1.2,0 / 10.8,18 10.9,0 / 1.3,9 10.8,9.4',
    I='5,17.8 4.8,.2 / 1.6,17.8 8.4,18 / 1.2,0 8.6,.3', J='8.6,18 8.4,5 6.4,.6 3,0 .6,3.2 / 4.4,17.9 11.4,18.1', K='1.5,18 1.3,0 / 10.4,17.8 1.6,8.2* 10.8,0', L='1.5,18 1.3,.4* 9.6,.4', M='.8,0 2.4,17.8* 7.4,6.4* 12.8,17.8* 14,0',
    N='1.2,0 1.6,17.8* 10.4,.4* 10.8,18', O='7,18 2.6,15.6 .9,8.8 3.4,1.6 7.2,0 11.6,3.2 12.8,9.6 10.6,16 6.2,18', P='1.6,17.6 1.3,0 / .4,17.2 6.4,18 10,14.2 7,9.2 1.6,8.4', Q='7,18 2.6,15.6 .9,8.8 3.4,1.6 7.2,0 11.6,3.2 12.8,9.6 10.6,16 6.2,18 / 7.8,4.6 13.4,-1.8',
    R='1.6,17.6 1.3,0 / .4,17.2 6.4,18 9.6,14.2 6.8,9.6 1.8,9* 10.6,0', S='10,15.4 6.6,18 2.4,15.6 3.2,11 8,7.6 9.6,3.6 5.8,0 .8,2.6', T='.4,17.6 12,18 / 6.2,17.8 6,0', U='1.2,18 1.2,5.6 5,0 9.8,3.6 10.8,18', V='.6,18 5.9,.1* 11.4,18',
    W='.4,18 4.4,.2* 8,13* 11.8,.2* 16,18', X='1,18 10.6,0 / 10.6,18 .6,0', Y='.6,18 5.8,9* 11,18 / 5.8,9 5.5,0', Z='1,17.6 10.6,17.8* .8,.3* 11,.4')
PRINT.update({'0': '5,17 1.6,13 1.2,5 4.6,0 8.2,4 8.4,12 5,17', '1': '1.4,13.4 4.4,17* 4.2,0', '2': '1.4,13 4.6,17 8,13.6 5.6,7 .8,.3* 9,.4', '3': '1.6,15 5,17 7.8,13.6 4,9.4* 8.4,6 6.4,.6 3.2,0 .6,2.6', '4': '6.6,17 .6,5.4* 9.6,5.6 / 6.8,10 6.6,0',
    '5': '8,16.8 2.6,16.8* 1.8,9.6* 5,10.6 8.4,6.4 5.6,.2 1,1.6', '6': '7.2,16.6 3,11 1.2,4.4 4.4,0 8,3.8 5.6,8.4 1.6,5.4', '7': '.8,16.6 8.8,16.8* 3.6,0', '8': '7.6,14.6 4.8,17 2,13.6 5,9.2 8.4,4.2 4.8,0 1.2,4 4.4,8.8 7.6,14.6', '9': '8,12 4.4,9 1.4,12.6 4.4,17 8,13.6 7.8,6 6.4,0',
    '.': '.4,.5 .8,.1', ',': '1.2,.8 1.1,-1.2 -.2,-3.6', "'": '1.2,19.4 .6,15.6', '"': '.8,19.4 .5,15.8 / 3.8,19.4 3.4,15.8', '!': '1.3,18.4 1,5 / .9,.6 1.2,.2', '?': '1,14.6 4,18 7.6,14.4 4.6,9.4 4.2,5.4 / 4.1,.6 4.4,.2', '-': '.4,6 6.4,6.4', '–': '.4,6 9,6.3', '—': '.4,6 13,6.3',
    ':': '.6,8.4 1,8 / .6,.6 1,.2', ';': '.8,8.4 1.2,8 / 1.2,.8 1,-1.2 -.2,-3.4', '(': '4.4,20 1.4,14 1,5 4,-2.6', ')': '.6,20 3.6,14 4,5 1,-2.6', '&': '11,.2 3,12 3.4,16.6 6.4,17.4 7.2,14 1.6,6.4 2,1.2 5.6,0 10.4,6.4', '/': '7,19.4 .4,-2', '+': '.6,6.6 8.6,6.8 / 4.7,11 4.5,2.4',
    '=': '.6,8.6 8,8.8 / .5,4.6 8,4.8', '*': '3.6,17 3.4,10 / .6,15.4 6.6,11.6 / 6.6,15.6 .4,11.4', '%': '10,17 1.4,0 / 3,17 .8,14.4 3,11.4 5.2,14 3,17 / 9.4,6 7.2,3 9.4,.2 11.6,3 9.4,6', '£': '9.4,14.6 6.6,17.4 4,14 4,5 1,.3* 9.6,.3 / 1,8.6 7.4,8.8',
    '#': '4.4,17 2.6,0 / 9,17 7.2,0 / .8,11.4 11,11.8 / .4,5.4 10.6,5.8', '@': '9.4,9.8 6.4,11 4.4,7.6 6.4,4.6 9,6.6 10,10.4* 10,5.4 13,7 13,12.4 8.4,16.6 2,13.4 1,6.4 4,.6 10,.4'})
PRINT.update({'’': PRINT["'"], '‘': PRINT["'"], '“': PRINT['"'], '”': PRINT['"'], '…': '.4,.5 .8,.1 / 5.4,.5 5.8,.1 / 10.4,.5 10.8,.1'})
JOINED = dict(PRINT,
    a='<2.2,7 <5,9.7 8.4,8.8* 5.2,10 1.7,7.2 1.2,2.8 3.6,0 6.6,2.4 8.7,9.6* 8.5,3 10,0 ^13,3', b='~0,1 3.6,9 5.2,17 4,20.4 2.3,18 2,9 2.2,3 4.6,0 7.8,2.8 7.4,8.2 6,9 7,7.6 9,7.8 ^11,8.6', c='<2.4,7.2 <5.2,9.7 8,8.4* 5.6,10 2,7.4 1.4,3 4.2,0 7,.4 ^10.4,3',
    d='<2.2,7 <5,9.7 8.2,8.6* 5.2,10 1.7,7.2 1.2,2.8 3.6,0 6.6,2.6 8.8,10 9.8,19.6* 8.9,8 8.8,2.6 10.2,0 ^13,3', e='~0,1 3.2,4.2 6.8,7.2 5.6,10 2.6,8.4 1.4,3.6 4,0 6.6,.4 ^10,3.2', f='~0,1 3.6,9 5.4,17 4.2,20.4 2.6,17 2.4,6 2.2,-5 2.9,-8.8 4.5,-6 3.8,-1 2.8,.6 6,1 ^8,2.4',
    g='<2.2,7 <5,9.7 8.2,8.8* 5.2,10 1.7,7.2 1.2,2.8 3.6,0 6.6,2.6 8.6,9.6* 8.2,-2 6.6,-8 3.6,-9 2.2,-6.6 6,-2.4 10,.4 ^12,3', h='~0,1 3.6,9 5.2,17 4,20.4 2.3,18 1.8,8 1.5,.2* 2.4,5.6 5.4,9.8 7.6,8.4 7.6,3 9,0 ^12,3', i='~0,1 2.6,10* 2.4,3 4,0 ^7,3 / 3.6,14.6 4,14.2',
    j='~0,1 3.4,10* 3.2,-3 1.6,-8.4 -1,-8.6 -1.4,-6 2.4,-2 5,.2 ^7.6,3 / 4.4,14.6 4.8,14.2', k='~0,1 3.6,9 5.2,17 4,20.4 2.3,18 1.8,8 1.5,.2* 2.4,5.4 5.8,9.8 7.4,8 5.6,5.4 2.8,5* 5.8,3.6 7.4,.6 9,0 ^11.6,3', l='~0,1 3.8,9 5.4,17 4.2,20.4 2.5,18 2.2,8 2.4,2.4 4.2,0 ^7.4,3',
    m='~0,1 2,9.6* 1.8,.2* 2.6,6 4.8,9.8 6.6,8.4 6.6,.2* 7.4,6 9.8,9.8 11.8,8.4 11.8,3 13.2,0 ^16,3', n='~0,1 2,9.6* 1.8,.2* 2.6,5.6 5.4,9.8 7.6,8.4 7.6,3 9,0 ^12,3', o='<2.2,7 <4,9.2 6,9.8 3.6,9.4 1.4,6 2,1.6 4.8,0 7.8,3 7.8,7.6 5.8,9.7 5.6,8.2 8.2,7.8 ^11,8.8',
    p='~0,1 2.4,10* 2,-8.8* 2.6,5 5.4,9.8 8.4,7.6 8.2,2.4 5.6,0 3,1.2* 6,-.2 8.4,.4 ^11.5,2.8', q='<2.2,7 <5,9.7 8.2,8.8* 5.2,10 1.7,7.2 1.2,2.8 3.6,0 6.6,2.6 8.6,9.6* 8.2,-4 8.2,-9 9.8,-7 9.4,-2 10.6,.2 ^12.5,3', r='~0,1 2,9.8* 1.9,.2* 2.4,6 4,9.3 5.8,10 7,8.6 ^8.8,8.4',
    s='~0,1 4.4,9.6 4.9,10.4* 5,7.4 6.8,3.4 5,.1 1.8,1.2* 5.4,-.1 7,.2 ^10,3', t='~0,1 3,9.6 3.6,15* 3,6 3.1,2 4.9,0 ^8,3 / .4,10.4 7.6,11.2', u='~0,1 2,10* 1.8,3.2 4,0 7,2.8 8.2,10* 8,3 9.6,0 ^12.6,3', v='~0,1 1.4,8.4 2.8,9.8 3.8,7 5,.3 7.6,5 8.4,9.4 8.2,8 10,7.8 ^11.6,8.8',
    w='~0,1 2,10* 1.9,3 3.8,0 6.4,2.8 7.2,9.4* 7,3 8.8,0 11.6,3 12.2,9.4 12,8 13.8,7.8 ^15.4,8.8', x='~0,1 2.4,9.4 3.8,9 7.2,1 9,.1 ^11.6,3 / 8.6,9.8 1.6,.2', y='~0,1 2,10* 1.8,4 4,1 7,3.4 8.2,10* 7.8,-2 6.2,-8 3.2,-9 2,-6.6 6,-2.4 9.6,.4 ^11.6,3', z='~0,1 2,9 7.4,9.6* 1.6,.4* 7.4,.2 ^10.4,2.6')
SWASH = dict(A='.6,1.6 2.6,.4 6.6,8 10.4,17.8* 10,6 11.4,0 13.6,1.6 / 4.6,6.8 11.8,7.2', D='5.4,16 4.8,6 3,.4 .8,1.6 3.4,2 8,.2 13,6 12.4,14.6 7,18.4 1.6,16.4 2,13.4', H='.6,15 3,17.4 3.6,9 2.4,0 / 12.4,18.2 10.6,9 10.8,1 13.4,1.4 / 2,8.6 11.4,9.6', I='1.6,16.6 4,17.9 8.6,17.4 / 5.4,17.6 5,9 4.6,.3 / .4,1.2 4,.1 8.4,1',
    L='2.6,13 6,14.4 8,17.2 6,18.4 4.6,14 4.4,5 2.4,.6 1,1.8 3.4,2.2 8,.2 11.6,1.6', M='-.4,1.4 1.6,.4 4.2,17.6* 8,3* 13,17.6* 13.2,3 14.6,0 16.8,1.8', T='.6,14.6 2.6,17.4 7,16.4 13,18.4 / 7.6,16.8 6.6,6 4.6,.4 .8,1.8', W='.4,14.8 2.8,17.6 3.8,10 5,.2* 9.2,14* 10.6,.2* 14,10 16.8,18.6',
    Y='.6,14.8 2.6,17.8 3,11 5.4,8.4 9,11 11.2,18* 9.8,4 7.6,-6 4.2,-8 2.8,-5 9,0', B='4,17 3.2,5 2,0* 3.8,12 5,17.8 9.4,17.2 9.6,12 5.6,9.6 5,9* 10.2,9 11.4,3.8 7.4,0 1.4,1.4', S='.4,1.8 5,2.6 9.4,9 11,16 8.4,18.4 5.6,15 8,9 9.4,3.6 5.4,0 .4,1.4', O='7.6,18 2.6,15.6 .9,8.8 3.4,1.6 7.2,0 11.6,3.2 12.8,9.6 10.6,16 7,17.4 7.6,15 13.6,16.4')
OTHER = dict(a='1.8,8.4 4.6,10 7.2,8.2 7.4,3 7.8,.2 ^9.4,.6 / 7.3,5.8 3.2,5.2 1,2.6 2.8,0 5.6,.8 7.4,3.2', d='8,7 5.2,9.6 1.8,7 1.2,2.8 4,0 7.6,3 8,8.6 5.4,15 .8,19.2', e='7.4,8.6 4.8,10 2.2,8.2 4.6,5.6* 1.4,4 1.6,1 4.6,0 ^7.8,1.6', f='8.4,18.6 6,20 4.2,16 3.4,4 2.4,-6 -.6,-8 / .6,9.8 7.4,10.4',
    g='8.4,9 5,10 1.8,7.4 1.6,3.4 4,1 6.8,3.2 8.2,9.4* 7.6,-1 4.4,-7.4 -2,-8.6', k='1.4,20* 1.2,0* 1.6,4.6 5.4,9.6 7,7.4 5,5 1.8,4.6* 5,3.4 8.6,.1', r='1,8.6 2.4,9.8* 2,.2* 2.4,5.6 4.6,9.4 7.4,9', t='3.8,16* 2.6,4 3.8,.2 ^7,1.4 / -1.6,10.4 9,11.6', y='1,10* 4.6,1.4 / 8.4,10 4.4,-1.6 .8,-8.4',
    I='1.4,18 1.2,0', E='9,15.6 6,18 2.6,15.4 3.6,10.8 6.6,9.8* 2,8.4 1,3.6 5,0 10,2.4', B='1.8,17 1.4,0 / -1.6,14 1,18 8,18.4 10,14 6.6,10 3,9.4* 9.4,9 12,4.6 7.6,-.4 -2,.6', s='7.4,8.8 4.4,10 2.6,7.8 5,5 6.4,2 3.4,-.2 -.4,.8')

# ---- the paper: millimetres from the middle of a sheet 150 by 210, y upwards. things.py rules it by the same numbers, and the game has the colours ----
HALF = (75., 105.)
SHEETS = [                                                      # rule: first line and pitch, or None. box: left, right, top and foot of where they write. stains: what, x, y, radius, how dark, how wet
    dict(paper='#e9dcbc', rule=(75.6, 8.6), box=(-67, 68, 76.8, -98), stains=[('ring', 34, -70, 24, .62, .8)]),               # out of the ferry's log, and the bottom of a mug
    dict(paper='#f3e6c8', rule=None, box=(-61, 65, 82, -92), stains=[('drop', -49, -80, 7., .95, 0), ('drop', -36, -90, 3.4, .8, 0), ('drop', -59, -67, 2.4, .95, 0), ('drop', 52, 88, 1.7, .8, 0)]),          # plum juice
    dict(paper='#f2ecd9', rule=(77.0, 11.5), box=(-54, 67, 78.2, -96), stains=[]),
    dict(paper='#d9e3e6', rule=None, box=(-61, 62, 78, -90), stains=[('drop', -31, -8, 5.5, .30, 1.), ('drop', -20, -15.5, 2.4, .28, 1.), ('drop', 47, 40, 3.4, .30, 1.)]),      # it was raining
    dict(paper='#f0e5c9', rule=None, box=(-64, 66, 84, -54), stains=[('damp', 74, 92, 44, .42, .7)]),                         # the damp got one corner
    dict(paper='#c79f6b', rule=None, box=(-59, 56, 76, -84), stains=[('thumb', 50, -70, 10, .50, 0), ('thumb', 43, 84, 9, .42, 0)])]


# ---- the people ----
# x: a small letter's height, mm. wide, asc, desc: proportions. lean: degrees. stiff: 0 all curves, 1 all corners. gap, space: between letters and words, in tenths.
# join: how often they don't lift the pen. free: how far no two letters are alike. bob, rise: the line's wander and climb. indent, para: first word in, and lines between.
# nib: half-width mm, how flat it is, at what angle, heavier downwards by, fine at the ends, ink's unevenness. pencil: tooth of the paper showing.
# alt: other forms, and how often. slip: a word begun wrong and struck out. sign: size, where across, lean, and strokes under it.
def who(**k): return dict(dict(base=PRINT, x=2.5, wide=1., asc=1., desc=1., lean=0, stiff=0., gap=2.6, space=6.5, join=0., free=1., bob=.25, rise=0., indent=0, para=.5, pitch=9.5, pencil=0., alt={}, slip={}, smear=0.), **k)
WRITERS = [
    # M. A ferryman's log hand: small, upright, quick print, the same pressure from end to end. Nothing wasted
    who(x=2.9, wide=.92, asc=.90, desc=.82, lean=5, gap=2.75, space=9., join=.4, free=.9, bob=.16, indent=7, para=0, nib=(.225, .9, 40, .10, .25, .05), alt=dict(k=.5, t=.25, y=.4, I=.35, r=.2), slip={'wake': 'wak'}, sign=dict(size=2.4, at=.48, lean=9, under='-2,-5 9,-3.4 24,-4.6')),
    # Ines, who bakes: round, warm and joined, with fat loops, sitting a little uneven
    who(base=JOINED, x=3.7, wide=1.12, asc=.90, desc=.95, lean=9, gap=2.8, space=10., join=.97, free=1.15, bob=.42, rise=.006, indent=9, para=.35, nib=(.20, .85, 40, .35, .45, .14), slip={'pretzel,': 'prez'}, sign=dict(size=2.3, at=.46, lean=12, under='-1,-4 14,-7 34,-3 40,-1 30,-5 20,-6')),
    # Miss Adair: twenty-two years at a blackboard. A pointed nib, thin up and thick down, on the rule and never off it
    who(base=dict(JOINED, **SWASH), x=3.5, wide=1.0, asc=1.02, desc=1.0, lean=24, gap=3.3, space=8., join=1., free=.42, bob=.05, indent=11, para=0, nib=(.24, 1., 0, .62, .45, .06), sign=dict(size=1.6, at=.36, lean=26, under='4,-7 24,-5.6 58,-6.4')),
    # Tomas: a thin biro in the left hand, leaning back and running uphill, late as he is
    who(x=3.4, wide=.98, asc=1.08, desc=1.05, lean=-9, gap=3.2, space=12., join=.5, free=1.7, bob=.42, rise=.030, indent=0, para=.7, nib=(.17, 1., 0, .18, .15, .11), alt=dict(e=.2, y=.8, f=.4, r=.4, I=1., s=.2, g=.6), smear=.22, slip={'late.': 'lat', 'shelf.': 'shlef'}, sign=dict(size=2.0, at=.46, lean=-4, under='')),
    # Bruno, who plays: a broad nib, held flat, big swinging letters that take the breath they need
    who(x=3.7, wide=1.12, asc=.92, desc=.86, lean=12, gap=3.1, space=12.5, join=.3, free=1.1, bob=.55, indent=0, para=.25, nib=(.36, .32, 38, .12, .15, .12), alt=dict(d=.75, f=.7, t=.55, B=1., g=.7, E=.6, s=.25), sign=dict(size=2.0, at=.46, lean=15, under='61,9.6 70,9 73,2 64,-4.6 34,-6.4 -4,-4.6')),
    # Oskar, the miller: a carpenter's pencil, pressed hard; square, separate letters, set down like sacks
    who(x=3.8, wide=1.10, asc=.84, desc=.72, lean=1, stiff=.55, gap=3.3, space=12.5, join=0., free=1.35, bob=.38, rise=-.006, indent=0, para=.5, nib=(.36, .62, 20, .15, 0., .05), pencil=1., alt=dict(a=1., k=.5, y=1., r=.35), sign=dict(size=1.75, at=.42, lean=1, under='0,-5.4 58,-4.6'))]


def cut(s):                                                     # a glyph's strokes: points, which are corners, and what marks them
    out = []
    for q in s.split('/'):
        T = q.split(); out.append((np.array([[float(v) for v in t.strip('~<^*').split(',')] for t in T]), np.array([t.endswith('*') for t in T]), ''.join(t[0] if t[0] in '~<^' else ' ' for t in T)))
    return out


def curve(P, C, step, stiff=0.):
    """Through the points, turning short at the corners; evenly spaced."""
    out = []; ends = [0, *[i for i in range(1, len(P) - 1) if C[i]], len(P) - 1]
    for a, b in zip(ends, ends[1:]):
        Q = P[a:b + 1]
        if len(Q) < 3: out.append(Q); continue
        Q = np.vstack([2 * Q[0] - Q[1], Q, 2 * Q[-1] - Q[-2]])
        for i in range(1, len(Q) - 2):
            p = Q[i - 1:i + 3]; h = np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-6) ** .5; t = np.linspace(0, 1, 13)[:, None]
            m1 = (p[2] - p[1]) - h[1] * ((p[2] - p[0]) / (h[0] + h[1]) - (p[1] - p[0]) / h[0]); m2 = (p[2] - p[1]) - h[1] * ((p[3] - p[1]) / (h[1] + h[2]) - (p[3] - p[2]) / h[2])
            q = (2 * t ** 3 - 3 * t ** 2 + 1) * p[1] + (t ** 3 - 2 * t ** 2 + t) * m1 + (3 * t ** 2 - 2 * t ** 3) * p[2] + (t ** 3 - t ** 2) * m2; out.append(q + (p[1] + (p[2] - p[1]) * t - q) * stiff)
    Q = np.vstack(out) if out else P; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = max(int(s[-1] / step), 2); u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], 1)


def sides(S):                                                   # how far it reaches left and right, in ten bands from tail to top
    Q = np.vstack([curve(p, c, .4) for p, c, _ in S]); b = np.clip((Q[:, 1] + 10) // 3, 0, 9).astype(int); L, R = np.full(10, np.inf), np.full(10, -np.inf)
    np.minimum.at(L, b, Q[:, 0]); np.maximum.at(R, b, Q[:, 0]); g = lambda A, f: f(f(A, np.r_[A[1:], A[-1]]), np.r_[A[0], A[:-1]]); return g(L, np.minimum), g(R, np.maximum)


def word(text, w, rng, joins=None):
    """Pen strokes in tenths, starting at x = 0, and how long the word is."""
    out, last, R, x, prev = [], [], None, 0., ''; join = w['join'] if joins is None else joins; loops = 'a' in w['base'] and '<' in w['base']['a']
    for k, ch in enumerate(text):
        S = cut(OTHER[ch] if ch in OTHER and rng.random() < w['alt'].get(ch, 0) else w['base'][ch])
        J = np.eye(2) + rng.normal(0, [[.035, .030], [.018, .040]]) * w['free']; lift = rng.normal(0, .22) * w['free']; T = []
        for i, (p, c, m) in enumerate(S):
            p = p * (w['wide'], 1); y = p[:, 1]; p[:, 1] = np.where(y > 10, 10 + (y - 10) * w['asc'], np.where(y < 0, y * w['desc'], y)); p = p @ J.T + (0, lift) + rng.normal(0, .20, p.shape) * w['free'] + (rng.normal(0, .5, 2) * w['free'] if i and len(p) == 2 else 0)
            T.append((p, c, m))
        on = bool(last) and prev.islower() and ch.islower() and (rng.random() < join or loops and (ch == 's' or prev in 'ovwb')) and (loops or ch in 'imnruwpyvje' and '^' in last[2])
        pick = lambda no: [(p[k], c[k], m) for p, c, m in T for k in [np.array([q not in no for q in m])]]; L, r = sides(pick('~<^')); L = L if on or not k else sides(pick('<~^'))[0]
        if R is not None:                                       # by the space between them, not from edge to edge
            R = R if on else full
            g = L - R; near = g[np.isfinite(g)].min() if np.isfinite(g).any() else 0.; want = w['gap'] * (1.15 if on and loops else 1.) * (1 + rng.normal(0, .09) * w['free']) * (1.5 if prev + ch == 'fi' else .72 if on and loops and prev in 'ovwb' else 1.2 if prev == 'r' and loops else 1.)
            x = max(want - np.minimum(g, near + 5)[1:7].mean(), want * (.40 if on and loops else .8) - near)
            if not (ch.isalnum() and prev.isalnum()): x = max(x, R.max() - L.min() + 1.5)
        else: x = -L.min()
        p, c, m = T[0]
        if on:
            P, C, M = last; keep = [q != '^' or not loops for q in M]; P, C, M = P[keep], C[keep], ''.join(np.array(list(M))[keep]).replace('^', ' '); high = P[-1, 1] > 6
            use = np.array([q != '~' and not (q == '<' and high) for q in m]); q = p[use] + (x, 0)
            last = (np.vstack([P, q]), np.r_[C, c[use]], M + ''.join(np.array(list(m))[use]))
        else:
            if last: out.append(last)
            use = np.array([q != '<' and not (q == '~' and k) for q in m]); last = (p[use] + (x, 0), c[use], ''.join(np.array(list(m))[use]))
        tail = [(p + (x, 0), c, m) for p, c, m in T[1:]]
        out += tail; R = np.maximum(r + x, -np.inf if R is None else R - 3); full = np.maximum(sides(pick('~<'))[1] + x, R); prev = ch                                 # what stuck out before still counts, a little
    tilt = math.tan(math.radians(w['lean'])); return out + [last], max((p[:, 0] + np.maximum(p[:, 1], 0) * tilt).max() for p, _, _ in out + [last]) - 5 * tilt


def noise(rng, shape, s):                                       # soft and even: about -1 to 1
    k = max(int(s / 2), 1); n = blur(rng.standard_normal([v // k + 2 for v in shape]), s / k, mode='wrap'); n /= n.std() * 2.2
    return n if k == 1 and n.shape == shape else map_coordinates(n, np.meshgrid(*[np.arange(v, dtype=np.float32) / k for v in shape], indexing='ij'), order=1).astype(np.float32)


def layout(text, i, w, rng):
    """Where every word goes. Returns strokes in millimetres on the sheet."""
    sh = SHEETS[i]; l, r, top, foot = sh['box']; paras = text.split('\n\n'); sig = paras.pop(); W = []
    for p in paras:
        W.append([])
        for t in p.split(' '):
            if t in w['slip']:                                  # begun wrong, struck out, begun again
                S, n = word(w['slip'][t], w, rng); hit = [np.array([[-1, y], [n * .5, y + rng.normal(0, 1.5)], [n + 1.5, y + rng.normal(0, 1.2)]]) for y in (3.4, 6.2)]
                z = np.stack([np.linspace(0, n, 9), 5 + 4.4 * (-1.) ** np.arange(9) + rng.normal(0, .8, 9)], 1); W[-1].append((S + [(h, np.zeros(3, bool), '') for h in hit] + [(z, np.zeros(9, bool), '')], n))
            W[-1].append(word(t, w, rng))
    s = w['sign']; sw = dict(w, lean=s['lean'], free=w['free'] * .7); S, sn = [], 0.
    for t in sig.split(' '): a, b = word(t, sw, rng, max(w['join'], .7) if len(t) > 2 else 0); sn += w['space'] if S else 0; S += [(p + (sn, 0), c, m) for p, c, m in a]; sn += b
    if s['under']: S = S + [(p * (sn / 60 if len(sig) > 2 else 1, 1), c, m) for p, c, m in cut(s['under'])]
    k = 1.
    while True:                                                 # as large as they like to write, or as the page allows
        u = w['x'] * k / 10; pitch = sh['rule'][1] if sh['rule'] else w['pitch'] * k; lines = []; n = 0.
        for j, p in enumerate(W):
            x = l + (w['indent'] * k if j or not text.split('\n\n')[0].endswith(',') else 0); row = []
            for S_, wd in p:
                if row and x + wd * u > r + (1.5 if wd * u < 14 else 0): lines.append((n, row)); n += 1; row = []; x = l
                row.append((S_, x)); x += (wd + w['space'] * (1 + rng.normal(0, .10) * w['free'])) * u
            lines.append((n, row)); n += 1 + (w['para'] if not sh['rule'] else round(w['para']))
        big = 1 + .42 * s['size'] * u * 10 / pitch * 2; need = (n - 1 + big - 1) * pitch; spare = top - foot - need
        if spare >= (len(W) * pitch if sh['rule'] and k > .90 else 0) or k < .5: break                    # a line between paragraphs, if writing a little smaller will buy one
        k *= .985
    print('  %-10s x %.2f mm, %d lines, %.0f mm to spare%s' % (sig, w['x'] * k, len(lines), spare, '' if spare >= 0 else '   DOES NOT FIT'))
    down = min(spare * .22, 12); step = 1.; air = 0.                          # the rest of the page: a little above, a little between, a little before the name
    if sh['rule']: down = pitch if spare > (len(W) + 2) * pitch else 0; gaps = max(len(W), 1); air = 1. if spare - down >= gaps * pitch else 0.
    else: step = 1 + min(spare * .4 / max(need, 1), .20); air = min(spare * .35 / pitch / len(W), 1.)
    out = []; tilt = math.tan(math.radians(w['lean'])); rows = 0
    def put(S, x, y0, u, tilt, ph, am):
        for p, c, _ in S:
            q = p * u; q[:, 0] += q[:, 1] * tilt + x; f = (q[:, 0] - l) / 100; q[:, 1] += y0 + am * (np.sin(f * 7 + ph) + .6 * np.sin(f * 17 + ph * 2.3)) * .7 + w['rise'] * (q[:, 0] - l); out.append((q, c, u))
    par = np.cumsum([len(p) for p in W]); count = 0
    for n_, row in lines:
        j = int(np.searchsorted(par, count, 'right')); count += len(row); y = top - down - (n_ * step + j * air) * pitch; inn = rng.normal(0, .55) * w['free'] + (1.2 * rows / len(lines)) * w['free']; rows += 1
        ph = rng.uniform(0, 6.28); [put(S_, x + inn, y, u, tilt, ph, w['bob']) for S_, x in row]
    y -= pitch * (.95 + big * .5 + (min((y - foot) / pitch - big, 2.) * .5 if not sh['rule'] else (y - foot) / pitch > big + 3)); y = max(y, foot)
    if sh['rule']: y = sh['rule'][0] + 1.2 - round((sh['rule'][0] + 1.2 - y) / pitch) * pitch
    us = u * s['size']; put(S, min(l + (r - l) * s['at'], r - sn * us), y, us, math.tan(math.radians(s['lean'])), 0, 0); return out


PX = 1536; SS = 2
def page(job):
    """One letter: how much ink in red, how much of whatever was spilt on it in green."""
    text, i, name, dest = job; w = WRITERS[i]; rng = np.random.default_rng(int(name, 16)); D = PX * SS / 150; shape = (int(round(210 * D / 8)) * 8, PX * SS); ink = np.zeros(shape, np.float32)
    half, flat, ang, swell, fine, uneven = w['nib']; ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); dry = rng.uniform(0, 6)
    for q, c, u in layout(text, i, w, rng):
        P = curve(q, c, .05, w['stiff']); n = len(P); d = np.gradient(P, axis=0) if n > 2 else np.ones((n, 2)); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); s = np.arange(n) * .05; e = np.minimum(s, s[-1] - s); dot = s[-1] < 5 * u; fine_ = 0 if dot else fine
        k = np.full(n, 1.) if dot else blur(np.clip(-d[:, 1] * 1.15, 0, 1), min(6, n / 6))
        f = (1 + swell * (k - 1) + .10 * np.sin(s * 1.3 + dry) * uneven * 5) * (1 - fine_ * np.exp(-e / (.9 * u * 4))) * min(max(u * 4, .9), 1.9) * (1.3 if dot else 1); dry += s[-1]
        tone = (.90 + uneven * np.sin(dry * .021 + s * .05) + (0.10 if w['pencil'] else 0) * (k - .5)) * (1 - .5 * fine_ * np.exp(-e / .25))
        X = (P[:, 0] + HALF[0]) * D; Y = (HALF[1] - P[:, 1]) * D; a = half * f * D; b = np.maximum(a * flat, .55); R = int(a.max() + 2); O = np.arange(-R, R + 1)
        x0, y0 = int(X.min()) - R - 1, int(Y.min()) - R - 1; box = np.zeros((int(Y.max()) + R + 2 - y0, int(X.max()) + R + 2 - x0), np.float32); xi, yi = np.floor(X).astype(int), np.floor(Y).astype(int)
        dx = (O[None, None] + (xi - X)[:, None, None]); dy = (O[None, :, None] + (yi - Y)[:, None, None]); a = a[:, None, None]; b = b[:, None, None]
        v = np.clip((1 - np.hypot((dx * ca - dy * sa) / a, (dx * sa + dy * ca) / b)) * np.minimum(a, b) + .5, 0, 1) * tone[:, None, None]
        at = ((yi - y0)[:, None, None] + O[None, :, None]) * box.shape[1] + (xi - x0)[:, None, None] + O[None, None]; np.maximum.at(box.reshape(-1), at.reshape(-1), v.astype(np.float32).reshape(-1))
        ya, xa, yb, xb = max(y0, 0), max(x0, 0), min(y0 + box.shape[0], shape[0]), min(x0 + box.shape[1], shape[1])
        if yb > ya and xb > xa: g = ink[ya:yb, xa:xb]; g += (1 - g) * box[ya - y0:yb - y0, xa - x0:xb - x0] * (.75 if w['pencil'] else .9)
    n1 = noise(rng, shape, .06 * D); n2 = noise(rng, shape, 5 * D)
    if w['smear']: z = ink.copy(); z = blur(z, (.15 * D, .9 * D)); z = np.roll(z, int(1.6 * D), 1) * np.clip(n2 * 1.6, 0, 1); ink = np.maximum(ink, z * w['smear'])        # the side of a left hand goes over it wet
    if w['pencil']: t = noise(rng, shape, .10 * D) * .6 + n1 * .5; ink = np.clip(blur(ink, .02 * D) * 1.55 - .28 - .34 * t, 0, 1) * .97 * (1 + .06 * n2)       # it only touches the top of the grain
    else:
        soft = blur(ink, .030 * D) + .16 * n1 * blur(ink, .06 * D); body = np.clip((soft - .30) / .42, 0, 1); ink = body * np.clip(.80 + .16 * blur(ink, .22 * D) + .07 * n2 + .05 * n1, 0, 1)           # it creeps along the fibres, and dries darkest where it lay thickest
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32); xx = xx / D - HALF[0]; yy = HALF[1] - yy / D; mess = np.zeros(shape, np.float32); far = blur(ink, .55 * D); n3 = noise(rng, shape, .5 * D)
    for what, sx, sy, r, by, wet in SHEETS[i]['stains']:
        if what == 'thumb': q = (yy - sy) + (xx - sx) * .3; d = np.hypot((xx - sx) * 1.25, np.where(q > 0, q, q * .42)) + n2 * 1.1 + n3 * .12; g = by * np.exp(-((xx - sx) ** 2 * 1.7 + q ** 2) / r ** 2 * 1.3) * np.clip(.55 + n2 * .5 + n3 * .35, .1, 1) * (.45 + .55 * np.clip(np.sin(d * 7.) * 1.4 + .3, 0, 1)); m = 0
        else:
            d = np.hypot(xx - sx, yy - sy) + n2 * min(r * .13, 1.6) + n3 * .16; an = np.arctan2(yy - sy, xx - sx); d = d + (r * (.07 * np.sin(an * 3 + sx) + .05 * np.sin(an * 5 + sy)) if what == 'drop' else 0); full = np.clip((r - d) / .5 + .5, 0, 1)
            if what == 'ring': m = np.exp(-((d - r) / 2.4) ** 2); g = by * ((.75 * np.exp(-((d - r) / 1.5) ** 2) + .5 * np.exp(-((d - r - 1.2) / .35) ** 2)) * np.clip(.55 + .6 * np.sin(an + 1), .12, 1) + .10 * full)
            else: m = full; g = by * full * (.42 + .70 * np.exp(-((r - d) / (.35 if what == 'drop' else .9)) ** 2) + .14 * n2)      # it dries from the middle and leaves its edge
        mess = np.maximum(mess, g); ink = ink * (1 - .30 * m * wet) + np.minimum(far, .5) * m * wet * .45
    small = lambda A: (np.clip(A, 0, 1).reshape(shape[0] // SS, SS, PX, SS).mean((1, 3)) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([small(ink), small(mess), small(ink * 0)])).save(dest); return dest


def letters():                                                  # (words, whose) out of the game's own list, and the inks
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../game/letters.gd')).read(); get = lambda k: [json.loads('"%s"' % t) for t in re.findall(r'\b%s\s*:?=\s*"((?:[^"\\]|\\.)*)"' % k, src)]
    return [(t, 0) for t in get('NOTE') + get('AGAIN') + [json.loads('"%s"' % t) for t in re.findall(r'"((?:[^"\\]|\\.)*)"', re.search(r'const LOST.*?\]', src)[0])]] + [(t, i + 1) for k in ('text', 'reply') for i, t in enumerate(get(k)[:5])], re.findall(r'"(\w{6})"', re.search('const INKS.*', src)[0])


if __name__ == '__main__':
    dest = sys.argv[1] if len(sys.argv) > 1 else '../build'; jobs, inks = letters(); jobs = [(t, i, hashlib.md5(t.encode()).hexdigest()[:8]) for t, i in jobs]
    if dest.endswith('.png'): os.makedirs('/tmp/hand', exist_ok=True); pick = [int(v) for v in sys.argv[2:]] or range(12); jobs = [(t, i, n, f'/tmp/hand/{n}.png') for t, i, n in jobs]; jobs = [jobs[k] for k in pick]
    else:
        for f in glob.glob(dest + '/ink.*'): os.remove(f)
        jobs = [(t, i, n, f'{dest}/ink.{n}.png') for t, i, n in jobs]
    with Pool(min(4, len(jobs))) as p: done = p.map(page, jobs, 1)
    if dest.endswith('.png'):                                   # a look at them, side by side on something like the paper
        rgb = lambda h: np.array([int(h[-6:][i:i + 2], 16) for i in (0, 2, 4)], np.float32); T = []
        for (_, i, _, _), f in zip(jobs, done): a = np.asarray(Image.open(f), np.float32)[..., :1] / 255; T.append(rgb(SHEETS[i]['paper']) * (1 - a + a * rgb(inks[i]) / 255))
        Image.fromarray(np.hstack(T).astype(np.uint8)).save(dest)
