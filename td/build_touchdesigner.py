# WARTENUMMER - builds the TouchDesigner network for the glitch / vortex part.
#
# HOW TO RUN (inside TouchDesigner):
#   1. Open a new project.  Alt+T (Dialogs > Textport).
#   2. Paste this line and press Enter:
#        exec(open('<PROJECT>/td/build_touchdesigner.py', encoding='utf-8').read())     # <PROJECT> = this folder, absolute path
#   3. A container /project1/wartenummer appears. Open its parameter dialog: the
#      "Wartenummer" page has every slider. Everything else is plain TD nodes you can
#      rewire, replace, add to - that is the point.  Re-running the script rebuilds from scratch.
#
# NOT TESTED against a live TouchDesigner (written for 2025.x). Every parameter is set via
# setp()/setany(), which print "WARN ..." and carry on instead of crashing. Read the textport
# output after running; if something warns, set that parameter by hand (or tell me the message).
#
# Network:   source (Movie File In) --+
#                                      +--> displace --> twirl (GLSL) --> out (Null) --> record
#            tear_noise (Noise TOP) ---+
#   tear_noise is 4 px wide and full-height, so the displacement is constant along each row:
#   that gives horizontal tearing. Replace it with any TOP to change the character.

PROJECT = '/Users/ana/Projects/ABH/wartenummer'   
VIDEO  = PROJECT + '/output/prepared_video.mp4'
RECORD = PROJECT + '/output/wartenummer_td.mov'
FPS, DURATION = 30, 60
RES_W, RES_H = 1280, 900
TIMELINE = PROJECT + '/output/timeline.json'   # written by prepare_video.py

# ---- OVERLAYS: one Text TOP each. Edit freely, then re-run the script. -------------------
# clip + at : anchor = start of that clip in the prepared video, plus `at` seconds
#             (or give an absolute `t=` in seconds instead of clip/at)
# x, y      : offset of the text centre from the frame centre, in fractions of the frame
#             (x +0.2 = right, y -0.4 = low). The map is the right 60 % of the frame, the
#             review sidebar the left 35 %, so quotes sit at x ~ +0.2.
# size      : font size in px.   color: (r, g, b) 0..1.   flicker: stutters on/off.
INK, PINK = (0.08, 0.06, 0.16), (1.0, 0.0, 0.53)
ORANGE, BLUE, GREEN, PURPLE = (1.0, 0.35, 0.0), (0.1, 0.35, 1.0), (0.1, 0.7, 0.2), (0.55, 0.1, 0.95)

# Fonts. The pixel fonts ship in td/fonts (SIL Open Font License) and are loaded by file path,
# so nothing has to be installed. 'Impact' is a macOS system font; any family name works too.
# Rough width of one character relative to the size: PS 1.0, SK ~0.75, IM ~0.5, VT ~0.4 -
# a 4-letter A147 must stay inside the 1280 px frame or it gets cut off.
FONTS = PROJECT + '/td/fonts/'
FONT_FAMILY = {'PressStart2P-Regular.ttf': 'Press Start 2P', 'Silkscreen-Bold.ttf': 'Silkscreen',
               'VT323-Regular.ttf': 'VT323', 'UnifrakturMaguntia-Book.ttf': 'UnifrakturMaguntia',
               'PirataOne-Regular.ttf': 'Pirata One'}
PS = FONTS + 'PressStart2P-Regular.ttf'     # chunky 8-bit
SK = FONTS + 'Silkscreen-Bold.ttf'          # small-caps pixel
VT = FONTS + 'VT323-Regular.ttf'            # terminal, tall and thin
IM = 'Impact'
UM = FONTS + 'UnifrakturMaguntia-Book.ttf'  # blackletter (fraktur), ~0.55 per character
PO = FONTS + 'PirataOne-Regular.ttf'        # blackletter, more legible and narrower, ~0.4 per character
OVERLAYS = [
    # ---- city names
    dict(text='BERLIN',    clip='berlin_card',    at=0.3, dur=3.4, x=0.30, y=-0.42, size=40, color=INK, font=PS),
    dict(text='LÜBECK',    clip='luebeck_card',   at=0.2, dur=3.2, x=0.30, y=-0.42, size=40, color=INK, font=PS),
    dict(text='STUTTGART', clip='stuttgart_card', at=0.2, dur=3.4, x=0.28, y=-0.42, size=34, color=INK, font=PS),

    # ---- A147: many instances, different fonts / colours / sizes, more and bigger as it goes on
    # Berlin
    dict(text='A147', clip='berlin_search',  at=2.4, dur=2.0, x=-0.25, y=0.38, size=80,  color=BLUE,   font=VT),
    dict(text='A147', clip='berlin_card',    at=2.0, dur=2.3, x=0.30,  y=0.38, size=60,  color=PINK,   font=PS),
    dict(text='A147', clip='berlin_reviews', at=0.6, dur=5.0, x=0.20,  y=0.30, size=110, color=PINK,   font=PS),
    dict(text='A147', clip='berlin_reviews', at=2.2, dur=3.5, x=-0.30, y=-0.36, size=160, color=ORANGE, font=VT),
    dict(text='A147', clip='berlin_reviews', at=3.6, dur=2.2, x=0.36,  y=-0.38, size=90,  color=PURPLE, font=IM),
    # Lübeck
    dict(text='A147', clip='luebeck_search',  at=1.8, dur=2.6, x=0.30,  y=0.30, size=110, color=BLUE,   font=IM),
    dict(text='A147', clip='luebeck_card',    at=0.5, dur=2.0, x=-0.30, y=0.42, size=36,  color=GREEN,  font=PS),
    dict(text='A147', clip='luebeck_card',    at=1.6, dur=2.8, x=0.28,  y=0.30, size=100, color=PINK,   font=SK),
    dict(text='A147', clip='luebeck_reviews', at=0.3, dur=9.4, x=0.18,  y=0.28, size=160, color=PINK,   font=PS, flicker=True),
    dict(text='A147', clip='luebeck_reviews', at=3.0, dur=4.0, x=0.25,  y=-0.38, size=190, color=ORANGE, font=VT, flicker=True),
    dict(text='A147', clip='luebeck_reviews', at=5.0, dur=4.0, x=-0.32, y=0.40, size=70,  color=BLUE,   font=SK),
    dict(text='A147', clip='luebeck_reviews', at=7.0, dur=2.5, x=0.40,  y=0.08, size=60,  color=GREEN,  font=IM),
    # Stuttgart
    dict(text='A147', clip='stuttgart_search', at=1.5, dur=3.0, x=0.0,   y=0.35, size=140, color=PURPLE, font=VT, flicker=True),
    dict(text='A147', clip='stuttgart_card',   at=1.4, dur=3.0, x=0.26,  y=0.32, size=85,  color=ORANGE, font=PS, flicker=True),
    dict(text='A147', clip='stuttgart_card',   at=2.0, dur=2.0, x=-0.35, y=-0.40, size=50, color=PINK,   font=SK),
    dict(text='A147', clip='stuttgart_reviews', at=0.3, dur=10.2, x=0.17, y=0.26, size=185, color=PINK,   font=PS, flicker=True),
    dict(text='A147', clip='stuttgart_reviews', at=3.0, dur=5.0,  x=0.30, y=-0.38, size=220, color=BLUE,  font=IM, flicker=True),
    dict(text='A147', clip='stuttgart_reviews', at=1.0, dur=3.0,  x=-0.30, y=0.40, size=100, color=GREEN, font=SK),
    dict(text='A147', clip='stuttgart_reviews', at=6.0, dur=4.0,  x=-0.28, y=-0.40, size=120, color=ORANGE, font=VT),
    dict(text='A147', clip='stuttgart_reviews', at=8.0, dur=2.0,  x=0.38, y=0.05, size=50, color=INK, font=PS),
    # blackletter A147 (Fraktur): the bureaucratic-gothic layer
    dict(text='A147', clip='berlin_search',   at=0.8, dur=3.0, x=0.28,  y=-0.36, size=150, color=INK,    font=UM),
    dict(text='A147', clip='berlin_reviews',  at=1.0, dur=4.5, x=-0.12, y=0.40,  size=120, color=PINK,   font=PO),
    dict(text='A147', clip='luebeck_search',  at=0.4, dur=3.4, x=-0.30, y=-0.30, size=200, color=PURPLE, font=UM),
    dict(text='A147', clip='luebeck_card',    at=0.8, dur=2.8, x=0.0,   y=-0.36, size=260, color=ORANGE, font=PO),
    dict(text='A147', clip='luebeck_reviews', at=1.5, dur=7.0, x=-0.22, y=0.30,  size=210, color=INK,    font=UM, flicker=True),
    dict(text='A147', clip='luebeck_reviews', at=6.0, dur=3.5, x=0.12,  y=0.10,  size=320, color=BLUE,   font=PO, flicker=True),
    dict(text='A147', clip='stuttgart_search', at=0.6, dur=3.6, x=0.30, y=-0.30, size=240, color=PINK,   font=UM, flicker=True),
    dict(text='A147', clip='stuttgart_card',  at=0.6, dur=3.6, x=-0.05, y=0.18,  size=300, color=GREEN,  font=PO, flicker=True),
    dict(text='A147', clip='stuttgart_reviews', at=2.0, dur=7.5, x=-0.20, y=0.15, size=260, color=INK,   font=UM, flicker=True),
    dict(text='A147', clip='stuttgart_reviews', at=5.5, dur=5.0, x=0.14, y=0.05, size=380, color=PURPLE, font=PO, flicker=True),
    dict(text='A147', clip='stuttgart_zoomout', at=0.4, dur=5.4, x=-0.10, y=-0.10, size=520, color=ORANGE, font=UM, flicker=True),
    dict(text='A147', clip='stuttgart_zoomout', at=2.5, dur=3.2, x=0.25, y=0.30, size=260, color=INK, font=PO, flicker=True),
    # finale
    dict(text='A147', clip='stuttgart_zoomout', at=0.2, dur=5.7, x=0.15,  y=0.0,  size=460, color=PINK,  font=IM, flicker=True),
    dict(text='A147', clip='stuttgart_zoomout', at=1.0, dur=3.0, x=-0.30, y=0.38, size=80,  color=BLUE,  font=PS),
    dict(text='A147', clip='stuttgart_zoomout', at=2.0, dur=3.5, x=-0.28, y=-0.38, size=150, color=ORANGE, font=SK, flicker=True),

    # ---- real 1-star reviews about waiting (unattributed, from abh.db), one after the other
    dict(text='Ich habe 5 Stunden\nsehr langsam gewartet.',
         clip='berlin_reviews', at=1.0, dur=4.8, x=0.20, y=-0.18, size=46, color=INK, font=VT),
    dict(text='Sehr lange Wartezeit, draußen\nriesen Schlange, kalt und wir\nmüssen stundenlang warten.',
         clip='luebeck_reviews', at=0.8, dur=4.4, x=0.20, y=-0.18, size=44, color=INK, font=VT),
    dict(text='Ich warte seit einem Jahr\nauf einen Termin. Weder per\nE-Mail noch telefonisch\nist jemand zu erreichen.',
         clip='luebeck_reviews', at=5.2, dur=4.4, x=0.20, y=-0.18, size=44, color=INK, font=VT),
    dict(text='Einfach nicht möglich\nein Termin zu bekommen.\nVersuche seit 6 monate,\naber nur eine Antwort:\n"Sie müssen warten"',
         clip='stuttgart_reviews', at=0.8, dur=3.6, x=0.20, y=-0.12, size=44, color=INK, font=VT),
    dict(text='8 Std lang warten,\ntrotzdem nicht rankommen.',
         clip='stuttgart_reviews', at=4.6, dur=3.0, x=0.20, y=-0.18, size=48, color=INK, font=VT),
    dict(text='Wir haben einen Termin um 10:30.\nEs ist schon 11 Uhr\nund wir warten noch...',
         clip='stuttgart_reviews', at=7.8, dur=2.8, x=0.20, y=-0.18, size=44, color=INK, font=VT),
    dict(text='Eine solche Zeitverschwendung,\nwenn man 6 Stunden lang\nin einer Warteschlange steht.',
         clip='stuttgart_zoomout', at=0.8, dur=4.8, x=0.20, y=-0.28, size=44, color=INK, font=VT),
]

_warnings = []


def warn(msg):
    _warnings.append(msg)
    print('WARN', msg)


def setp(o, name, value):
    """Set a constant parameter; warn (with the menu options if it is a menu) on failure."""
    p = getattr(o.par, name, None)
    if p is None:
        warn('%s has no parameter %r' % (o.name, name))
        return False
    try:
        p.val = value
        return True
    except Exception as e:
        extra = ''
        if getattr(p, 'isMenu', False):
            extra = '  valid menu values: %s' % list(p.menuNames)
        warn('%s.%s = %r failed (%s)%s' % (o.name, name, value, e, extra))
        return False


def setany(o, names, value):
    """Try several candidate parameter names (they differ between TD versions)."""
    for n in names:
        if getattr(o.par, n, None) is not None:
            return setp(o, n, value)
    warn('%s: none of %s exist. Available: %s' % (o.name, names, [p.name for p in o.pars()][:40]))
    return False


def setx(o, name, expr):
    """Set a parameter expression."""
    p = getattr(o.par, name, None)
    if p is None:
        warn('%s has no parameter %r' % (o.name, name))
        return False
    try:
        p.expr = expr
        return True
    except Exception as e:
        warn('%s.%s expr failed (%s)' % (o.name, name, e))
        return False


def wire(a, b):
    """Connect a's output to the first FREE input of b (connect(op) alone always hits input 0)."""
    try:
        for c in b.inputConnectors:
            if not c.connections:
                c.connect(a.outputConnectors[0])
                return
        warn('wire %s -> %s: no free input' % (a.name, b.name))
    except Exception as e:
        warn('wire %s -> %s failed (%s)' % (a.name, b.name, e))


# --------------------------------------------------------------------------- container
parent_ = op('/project1')
if parent_ is None:
    parent_ = op('/')
old = parent_.op('wartenummer')
if old is not None:
    old.destroy()
net = parent_.create(baseCOMP, 'wartenummer')
P = "op('%s')" % net.path     # used inside expressions

# timeline: 30 fps, 60 s
try:
    t = op('/').time
    t.rate = FPS
    t.start = 1
    t.end = FPS * DURATION
    t.rstart = 1                      # play range too (default is 600 and loops there)
    t.rend = FPS * DURATION
except Exception as e:
    warn('could not set the timeline (%s) - set rate=%d, end=%d yourself' % (e, FPS, FPS * DURATION))

# --------------------------------------------------------------------------- controls
page = net.appendCustomPage('Wartenummer')


def knob(name, label, default, lo, hi):
    p = page.appendFloat(name, label=label)[0]
    p.default = default
    p.val = default
    p.min, p.max = lo, hi
    p.normMin, p.normMax = lo, hi
    return p


tg = page.appendToggle('Auto', label='Auto (timeline)')[0]
tg.default = 1
tg.val = 1
knob('Start',  'Start (s)',          34.0, 0, 60)     # the montage is clean before this
knob('End',    'End (s)',            60.0, 1, 60)     # full destruction at this second
knob('Curve',  'Curve (1=linear)',    2.0, 0.3, 6)    # >1: slow start, violent end
knob('Manual', 'Manual progress',     0.0, 0, 1)      # used when Auto is off
knob('Tear',   'Tear (displace)',     0.06, 0, 0.5)
knob('Tearscale', 'Tear noise period', 0.12, 0.005, 1)
knob('Tearspeed', 'Tear noise speed',  1.5, 0, 10)
knob('Twirl',  'Twirl (radians)',    14.0, -60, 60)
knob('Radius', 'Twirl radius',        0.85, 0.05, 2)
knob('Chroma', 'RGB split',           0.03, 0, 0.2)
knob('Pixel',  'Pixel block @end',   16.0, 1, 128)
knob('Grain',  'Grain',               0.3, 0, 2)
knob('Wobble', 'Vortex wander',       1.0, 0, 5)
knob('Gritamt', 'Text grit (0=clean)', 0.35, 0, 1)    # share of the text eaten away by noise
knob('Gritsize', 'Text grit size (px)', 2.0, 1, 12)
knob('Gritjit', 'Text edge fray (px)',  1.5, 0, 8)
knob('Centerx', 'Vortex centre X',    0.5, 0, 1)
knob('Centery', 'Vortex centre Y',    0.5, 0, 1)

# progress 0..1, shaped by Curve; or the Manual slider
PROG = ("(tdu.clamp((me.time.seconds-{P}.par.Start)/max(0.001,{P}.par.End-{P}.par.Start),0,1)"
        "**{P}.par.Curve if {P}.par.Auto else {P}.par.Manual)").format(P=P)

# --------------------------------------------------------------------------- nodes
src = net.create(moviefileinTOP, 'source')
setp(src, 'file', VIDEO)
setp(src, 'playmode', 'locked')          # follow the timeline
setany(src, ['play'], True)

tear = net.create(noiseTOP, 'tear_noise')
setany(tear, ['outputresolution'], 'custom')
setany(tear, ['resolutionw'], 4)
setany(tear, ['resolutionh'], RES_H)
setany(tear, ['mono'], True)
setx(tear, 'period', "%s.par.Tearscale" % P)
setx(tear, 'tz', "me.time.seconds*%s.par.Tearspeed" % P)

disp = net.create(displaceTOP, 'displace')
wire(src, disp)           # input 0: picture
wire(tear, disp)          # input 1: displacement map
# weights: horizontal driven by progress, vertical off
if getattr(disp.par, 'displaceweightx', None) is not None:
    setx(disp, 'displaceweightx', "%s*%s.par.Tear" % (PROG, P))
    setp(disp, 'displaceweighty', 0)
elif getattr(disp.par, 'displaceweight', None) is not None:
    setx(disp, 'displaceweight', "%s*%s.par.Tear" % (PROG, P))
else:
    warn('displace: weight parameter not found. Available: %s' % [p.name for p in disp.pars()][:40])

# --------------------------------------------------------------------------- overlays (Text TOPs)
import json
import os
try:
    _clips = json.load(open(TIMELINE, encoding='utf-8'))['clips']
except Exception as e:
    _clips = {}
    warn('no timeline (%s) - run prepare_video.py first; clip-anchored overlays are skipped' % e)

FADE = 0.15
# All text is stacked on a transparent layer first, then roughened by the `grit` shader, then
# laid over the displaced picture, all BEFORE the twirl so the glitch eats it too.
tbase = net.create(constantTOP, 'text_base')
setany(tbase, ['outputresolution'], 'custom')
setany(tbase, ['resolutionw'], RES_W)
setany(tbase, ['resolutionh'], RES_H)
for _n in ('colorr', 'colorg', 'colorb'):
    setany(tbase, [_n], 0)
setany(tbase, ['alpha', 'colora'], 0)
cur = tbase
overlay_nodes = []
for i, o in enumerate(OVERLAYS):   # last Over TOP into `out` instead of `twirl`.
    if 't' in o:
        t0 = float(o['t'])
    elif o['clip'] in _clips:
        t0 = _clips[o['clip']]['start'] + float(o.get('at', 0))
    else:
        warn('overlay %d (%r): clip %r not in timeline, skipped' % (i, o['text'][:12], o.get('clip')))
        continue
    t1 = t0 + float(o['dur'])
    name = 'ov%02d' % i

    tx = net.create(textTOP, name + '_text')
    setp(tx, 'text', o['text'])
    setany(tx, ['outputresolution'], 'custom')
    setp(tx, 'resolutionw', RES_W)
    setp(tx, 'resolutionh', RES_H)
    _font = o.get('font', 'Menlo')
    if _font.lower().endswith(('.ttf', '.otf')):
        # a bundled font file: give TD the file (Font File parameter) AND the family name, so it
        # also works if the font is installed on the system
        _fam = FONT_FAMILY.get(os.path.basename(_font), '')
        if getattr(tx.par, 'fontfile', None) is not None:
            setp(tx, 'fontfile', _font)
        else:
            warn('Text TOP has no "fontfile" parameter. Available: %s' % [p.name for p in tx.pars() if 'font' in p.name])
        setp(tx, 'font', _fam)
    else:
        if _font.endswith(' Bold'):              # TD has no 'Menlo Bold' family: use Menlo + the Bold toggle
            _font = _font[:-5]
            setany(tx, ['bold', 'fontbold'], True)
        setp(tx, 'font', _font)
    setany(tx, ['fontsizex'], o.get('size', 40))
    r, g, b = o.get('color', INK)
    setp(tx, 'fontcolorr', r); setp(tx, 'fontcolorg', g); setp(tx, 'fontcolorb', b)
    setp(tx, 'bgalpha', 0)
    setp(tx, 'alignx', 'center')
    setp(tx, 'aligny', 'center')

    mv = net.create(transformTOP, name + '_pos')       # moves the text from frame centre
    wire(tx, mv)
    setp(mv, 'tx', o.get('x', 0))
    setp(mv, 'ty', o.get('y', 0))

    lv = net.create(levelTOP, name + '_fade')          # fade in / out (+ optional flicker)
    wire(mv, lv)
    env = "tdu.clamp(min((me.time.seconds-%.3f)/%.3f,(%.3f-me.time.seconds)/%.3f),0,1)" % (t0, FADE, t1, FADE)
    if o.get('flicker'):
        env += "*(1 if tdu.rand(me.time.frame//2) > 0.18 else 0.15)"
    setx(lv, 'opacity', env)

    ov = net.create(overTOP, name + '_over')           # input 0 (this text) over input 1 (text so far)
    wire(lv, ov)
    wire(cur, ov)
    cur = ov

    y = -420 - i * 90
    for k, n in enumerate((tx, mv, lv, ov)):
        n.nodeX, n.nodeY = 250 + k * 200, y
    overlay_nodes.append(ov)
print('overlays: %d Text TOPs built' % len(overlay_nodes))

GRIT = r'''
// Text grit: photocopied / eaten-away lettering. Speckle holes + blotchy patches + frayed edges.
uniform vec4 uG;      // x amount 0..1 | y block size px | z time (s) | w edge fray px
out vec4 fragColor;

float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void main()
{
    vec2 res = uTDOutputInfo.res.zw;
    vec2 uv = vUV.st;
    float t = floor(uG.z * 10.0);                       // the grit re-rolls 10x a second

    // frayed edges: sample the text at a randomly nudged position
    vec2 blk = floor(gl_FragCoord.xy / max(uG.y, 1.0));
    vec2 jit = (vec2(hash(blk + t), hash(blk + t + 7.7)) - 0.5) * 2.0 * uG.w / res;
    vec4 c = texture(sTD2DInputs[0], uv + jit);

    // holes: block speckle, denser in slowly drifting blotches
    float blot = vnoise(uv * vec2(res.x / res.y, 1.0) * 7.0 + vec2(t * 0.13, -t * 0.07));
    float thr = uG.x * (0.15 + 1.1 * blot);
    float keep = step(thr, hash(blk * 1.37 + t * 3.1));

    fragColor = TDOutputSwizzle(c * keep);
}
'''
grit_dat = net.create(textDAT, 'grit_pixel')
grit_dat.text = GRIT
grit = net.create(glslTOP, 'grit')
setp(grit, 'pixeldat', grit_dat)
wire(cur, grit)
setp(grit, 'vec0name', 'uG')
for comp, e in zip('xyzw', ["%s.par.Gritamt" % P, "%s.par.Gritsize" % P, "me.time.seconds", "%s.par.Gritjit" % P]):
    setx(grit, 'vec0value' + comp, e)

text_over = net.create(overTOP, 'text_over')           # grit'd text over the displaced picture
wire(grit, text_over)
wire(disp, text_over)
cur = text_over
tbase.nodeX, tbase.nodeY = 0, -420
grit.nodeX, grit.nodeY = 1100, -420
grit_dat.nodeX, grit_dat.nodeY = 1100, -520
text_over.nodeX, text_over.nodeY = 1300, -420

GLSL = r'''
// WARTENUMMER fx: vortex + RGB split + pixelation + grain, all scaled by progress.
uniform vec4 uA;      // x progress 0..1 | y twirl (rad at centre) | z radius | w rgb split
uniform vec4 uB;      // x grain | y pixel block at progress 1 | z time (s) | w centre wander
uniform vec2 uCenter; // vortex centre, 0..1
out vec4 fragColor;

float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

void main()
{
    vec2 res = uTDOutputInfo.res.zw;
    float asp = res.x / res.y;
    vec2 uv = vUV.st;
    float prog = uA.x;

    // pixelation only creeps in late
    float px = mix(1.0, max(uB.y, 1.0), smoothstep(0.55, 1.0, prog));
    if (px > 1.5) uv = (floor(uv * res / px) + 0.5) * px / res;

    // vortex
    vec2 c = uCenter + uB.w * vec2(sin(uB.z * 0.9), cos(uB.z * 1.3)) * 0.08 * prog;
    vec2 p = (uv - c) * vec2(asp, 1.0);
    float r = length(p);
    float fall = 1.0 - smoothstep(0.0, max(uA.z, 0.001), r);
    float ang = uA.y * prog * fall * fall;
    float s = sin(ang), co = cos(ang);
    p = vec2(co * p.x - s * p.y, s * p.x + co * p.y);
    vec2 q = p / vec2(asp, 1.0) + c;

    // radial RGB split
    vec2 d = (q - c) * uA.w * prog;
    vec3 col;
    col.r = texture(sTD2DInputs[0], q + d).r;
    col.g = texture(sTD2DInputs[0], q).g;
    col.b = texture(sTD2DInputs[0], q - d).b;

    // grain, new every frame
    float g = hash(gl_FragCoord.xy + floor(uB.z * 30.0) * 17.0);
    col += (g - 0.5) * uB.x * prog;

    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
'''

shader = net.create(textDAT, 'twirl_pixel')
shader.text = GLSL

fx = net.create(glslTOP, 'twirl')
setp(fx, 'pixeldat', shader)
wire(cur, fx)


def uniform(i, name, exprs):
    setp(fx, 'vec%dname' % i, name)
    for comp, e in zip('xyzw', exprs):
        setx(fx, 'vec%dvalue%s' % (i, comp), e)


uniform(0, 'uA', [PROG, "%s.par.Twirl" % P, "%s.par.Radius" % P, "%s.par.Chroma" % P])
uniform(1, 'uB', ["%s.par.Grain" % P, "%s.par.Pixel" % P, "me.time.seconds", "%s.par.Wobble" % P])
uniform(2, 'uCenter', ["%s.par.Centerx" % P, "%s.par.Centery" % P])

out = net.create(nullTOP, 'out')
wire(fx, out)

rec = net.create(moviefileoutTOP, 'record')
wire(out, rec)
setp(rec, 'file', RECORD)
setany(rec, ['videocodec'], 'prores')           # H.264 needs a Commercial licence; ProRes works in the free version
setany(rec, ['limitlength'], False)              # the default limit (600 frames = 20 s) cut the render short
setany(rec, ['length'], FPS * DURATION)

# --------------------------------------------------------------------------- tidy
layout = [(src, 0, 100), (tear, 0, -150), (disp, 250, 0), (fx, 500, 0), (out, 750, 0), (rec, 1000, 0), (shader, 500, -250)]
for n, x, y in layout:
    n.nodeX, n.nodeY = x, y
try:
    out.viewer = True
except Exception:
    pass

print('')
print('Built %s  (%d warnings)' % (net.path, len(_warnings)))
print('Next: open the container parameters > Wartenummer page, press play (timeline 1..%d).' % (FPS * DURATION))
print('To render: switch the "record" Movie File Out TOP Record toggle on at frame 1 and off at frame %d.' % (FPS * DURATION))
