"""
Builds: Prompt_Gym_Demo.pptx
A 16:9, 9-slide, editable PowerPoint demo for the project "Prompt Gym".
Backgrounds are generated with Pillow; all text and shapes stay editable.
"""
import math
import os
from PIL import Image, ImageDraw

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
BG_DIR = os.path.join(OUT_DIR, "_pg_bg")
os.makedirs(BG_DIR, exist_ok=True)
PPTX_PATH = os.path.join(OUT_DIR, "Prompt_Gym_Demo.pptx")

FONT = "Segoe UI"
FONT_DISPLAY = "Segoe UI Semibold"
MONO = "Consolas"
I = Inches


# ----------------------------------------------------------------------------
# Backgrounds (Pillow)
# ----------------------------------------------------------------------------
BW, BH = 1920, 1080


def _glow(size, color, max_alpha=150):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    c = size / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            if d < 1:
                a = int(max_alpha * (1 - d) ** 2.2)
                px[x, y] = (color[0], color[1], color[2], a)
    return im


_GLOW_CACHE = {}


def _get_glow(color, alpha):
    key = (color, alpha)
    if key not in _GLOW_CACHE:
        _GLOW_CACHE[key] = _glow(760, color, alpha)
    return _GLOW_CACHE[key]


def make_bg(idx, glows):
    base = Image.new("RGBA", (BW, BH))
    d = ImageDraw.Draw(base)
    for y in range(BH):
        t = y / BH
        col = (int(14 - 7 * t), int(20 - 10 * t), int(40 - 18 * t), 255)
        d.line([(0, y), (BW, y)], fill=col)

    for (cx, cy, color, alpha) in glows:
        g = _get_glow(color, alpha)
        base.alpha_composite(g, (int(cx - 380), int(cy - 380)))

    grid = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, BW, 64):
        gd.line([(x, 0), (x, BH)], fill=(148, 163, 184, 9))
    for y in range(0, BH, 64):
        gd.line([(0, y), (BW, y)], fill=(148, 163, 184, 9))
    base = Image.alpha_composite(base, grid)

    path = os.path.join(BG_DIR, "bg_%02d.png" % idx)
    base.convert("RGB").save(path, optimize=True)
    return path


PURPLE = (124, 58, 237)
CYAN = (6, 182, 212)
PINK = (217, 70, 239)
ROSE = (244, 114, 182)
TEAL = (16, 185, 129)
AMBER = (245, 158, 11)
INDIGO = (99, 102, 241)

BGS = [
    make_bg(1, [(1620, 180, PURPLE, 165), (180, 1000, CYAN, 85)]),
    make_bg(2, [(1650, 220, ROSE, 150), (200, 950, PURPLE, 70)]),
    make_bg(3, [(1560, 260, PURPLE, 150), (980, 900, CYAN, 105)]),
    make_bg(4, [(1600, 260, TEAL, 130), (250, 960, PURPLE, 80)]),
    make_bg(5, [(1650, 200, INDIGO, 155), (250, 980, CYAN, 75)]),
    make_bg(6, [(1600, 240, PINK, 145), (220, 980, ROSE, 80)]),
    make_bg(7, [(1650, 240, CYAN, 140), (220, 980, INDIGO, 80)]),
    make_bg(8, [(1600, 200, AMBER, 130), (300, 950, PURPLE, 95)]),
    make_bg(9, [(960, 420, PURPLE, 155), (1450, 820, PINK, 110)]),
]

# ----------------------------------------------------------------------------
# PowerPoint helpers
# ----------------------------------------------------------------------------
prs = Presentation()
prs.slide_width = I(13.333)
prs.slide_height = I(7.5)
BLANK = prs.slide_layouts[6]


def C(hexstr):
    return RGBColor.from_string(hexstr.lstrip("#"))


def shape(slide, x, y, w, h, fill=None, line=None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=None):
    sh = slide.shapes.add_shape(kind, I(x), I(y), I(w), I(h))
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = C(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = C(line)
        sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    if adj is not None:
        try:
            sh.adjustments[0] = adj
        except Exception:
            pass
    try:
        sh.shadow.inherit = False
    except Exception:
        pass
    return sh


def text(slide, value, x, y, w, h, size=16, color="FFFFFF", bold=False,
         font=FONT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False, spacing=1.0):
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = value.split("\n")
    for j, line in enumerate(lines):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.space_after = Pt(0)
        p.line_spacing = spacing
        for r in p.runs:
            r.font.name = font
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = C(color)
    return tb


def rich(slide, parts, x, y, w, h, size=34, font=FONT_DISPLAY,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    for part in parts:
        t, col, bold = part[0], part[1], part[2]
        sz = part[3] if len(part) > 3 else size
        for j, seg in enumerate(t.split("\n")):
            if j:
                p.add_line_break()
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            r.font.name = font
            r.font.size = Pt(sz)
            r.font.bold = bold
            r.font.color.rgb = C(col)
    return tb


def new_slide(bg_index):
    s = prs.slides.add_slide(BLANK)
    s.shapes.add_picture(BGS[bg_index - 1], 0, 0,
                         width=prs.slide_width, height=prs.slide_height)
    return s


def eyebrow(s, label, y=0.58, color="A78BFA"):
    text(s, label.upper(), 0.85, y, 8.0, 0.28, 10, color, True, spacing=1.0)


def heading(s, parts, y=0.92, size=34, w=11.6):
    rich(s, parts, 0.85, y, w, 1.15, size=size, spacing=0.98)
    shape(s, 0.85, y + 1.24, 0.85, 0.045, "A78BFA", kind=MSO_SHAPE.RECTANGLE)


def card(s, x, y, w, h, accent="A78BFA", fill="151C33", line="2B3550", bar_h=0.05):
    sh = shape(s, x, y, w, h, fill, line, adj=0.08)
    shape(s, x, y, w, bar_h, accent, kind=MSO_SHAPE.RECTANGLE)
    return sh


def icon(s, x, y, symbol, color="A78BFA", size=0.5):
    shape(s, x, y, size, size, "241E4A", "4C3D8F", MSO_SHAPE.ROUNDED_RECTANGLE, 0.22)
    text(s, symbol, x, y + 0.03, size, size - 0.03, 18, color, False,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def pill(s, label, x, y, w, h, fill="1A2440", line="2F6F79", color="A5F3FC", size=9.5):
    shape(s, x, y, w, h, fill, line, MSO_SHAPE.ROUNDED_RECTANGLE, 0.5)
    text(s, label, x, y, w, h, size, color, True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def button(s, label, x, y, w, h=0.55, primary=True):
    fill = "8B5CF6" if primary else "1B2340"
    line = None if primary else "3A4666"
    col = "FFFFFF" if primary else "DBE4F5"
    shape(s, x, y, w, h, fill, line, MSO_SHAPE.ROUNDED_RECTANGLE, 0.25)
    text(s, label, x, y, w, h, 12.5, col, True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def footer(s, num):
    text(s, "PROMPT GYM  •  TRAIN YOUR PROMPTS. MASTER YOUR AI.",
         0.85, 7.02, 8.0, 0.22, 8.5, "5D6B85", True)
    text(s, "%02d / 09" % num, 11.5, 7.02, 1.0, 0.22, 8.5, "5D6B85", True,
         align=PP_ALIGN.RIGHT)


# ----------------------------------------------------------------------------
# SLIDE 1 — COVER
# ----------------------------------------------------------------------------
s = new_slide(1)
pill(s, "AI-POWERED PROMPT TRAINING", 0.85, 1.12, 3.5, 0.4,
     "2A1B4B", "6D4BB0", "DDD6FE", 9.5)
rich(s, [("PROMPT", "F8FAFC", True, 60)], 0.82, 1.62, 6.6, 1.05, size=60, spacing=0.95)
rich(s, [("GYM", "67E8F9", True, 60)], 0.82, 2.62, 6.6, 1.05, size=60, spacing=0.95)
text(s, "Train your prompts. Master your AI.", 0.87, 3.78, 6.5, 0.45, 21, "E2E8F5", True)
text(s, "A gamified playground to practice, score and sharpen your\nprompt-engineering skills — every single day.",
     0.87, 4.32, 6.3, 0.85, 13, "9EACC4", spacing=1.15)
button(s, "Explore the deck  →", 0.87, 5.42, 2.5)
button(s, "See the idea", 3.52, 5.42, 1.9, primary=False)
text(s, "A PROJECT BY YOUR TEAM  •  2026", 0.87, 6.42, 5.0, 0.25, 9, "718099", True)

# Right hand "session" card
card(s, 7.55, 1.35, 4.95, 4.85, "A78BFA", "131A31", "3A4364", 0.055)
text(s, "prompt_gym / session_04", 7.78, 1.56, 3.4, 0.3, 10, "94A3B8", False, MONO)
for i, col in enumerate(["FB7185", "FBBF24", "34D399"]):
    shape(s, 11.52 + i * 0.24, 1.62, 0.13, 0.13, col, kind=MSO_SHAPE.OVAL)
shape(s, 7.78, 1.94, 4.48, 0.015, "2A3552", kind=MSO_SHAPE.RECTANGLE)
text(s, "DRILL · PRODUCT LAUNCH COPY", 7.78, 2.12, 4.2, 0.25, 9.5, "A78BFA", True)
shape(s, 7.78, 2.48, 4.48, 1.5, "080D1B", "26304B", MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
text(s, "\"Act as a startup copywriter. Write a punchy\ntagline for a fitness app that makes prompt\npractice feel like a game. Under 8 words.\"",
     7.96, 2.66, 4.15, 1.2, 10.5, "CBD5E1", False, MONO, spacing=1.25)

# score ring
ring = shape(s, 7.8, 4.25, 1.05, 1.05, "22D3EE", kind=MSO_SHAPE.OVAL)
shape(s, 7.93, 4.38, 0.79, 0.79, "0C1123", kind=MSO_SHAPE.OVAL)
text(s, "92", 7.93, 4.45, 0.79, 0.6, 24, "67E8F9", True,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, "Excellent prompt!", 9.05, 4.42, 3.1, 0.35, 13, "E6EDFB", True)
text(s, "Clarity ▲ 24%  ·  Context ▲ 18%", 9.05, 4.78, 3.2, 0.3, 10, "94A3B8")
pill(s, "✓ Specific", 7.8, 5.55, 1.3, 0.33, "0C2B33", "226C78", "A5F3FC", 9)
pill(s, "✓ Persona", 9.2, 5.55, 1.25, 0.33, "0C2B33", "226C78", "A5F3FC", 9)
pill(s, "✓ Format", 10.55, 5.55, 1.2, 0.33, "0C2B33", "226C78", "A5F3FC", 9)
pill(s, "🔥 7-day streak", 10.9, 0.95, 1.9, 0.42, "7C3AED", None, "FFFFFF", 10)
pill(s, "🏆 Rank #12", 6.95, 5.95, 1.7, 0.42, "101830", "227D8C", "A5F3FC", 10)
footer(s, 1)

# ----------------------------------------------------------------------------
# SLIDE 2 — PROBLEM
# ----------------------------------------------------------------------------
s = new_slide(2)
eyebrow(s, "THE PROBLEM", 0.6, "F9A8D4")
heading(s, [("Everyone can talk to AI.", "F8FAFC", True),
            ("\nFew can command it.", "67E8F9", True)], 0.94, 34)
problems = [
    ("🎯", "Hit-or-miss results", "You write something, hope for the best, and get an answer that misses the point.", "F472B6"),
    ("🔁", "No feedback loop", "No score, no guidance, no clue what to fix next. So you just try again randomly.", "A78BFA"),
    ("📉", "Learning is passive", "Tips you scroll past. Tutorials you never finish. Skills you never actually use.", "22D3EE"),
]
for k, (sym, title, body, accent) in enumerate(problems):
    x = 0.85 + k * 4.0
    card(s, x, 2.72, 3.65, 2.55, accent)
    icon(s, x + 0.25, 3.0, sym, accent, 0.55)
    text(s, title, x + 0.25, 3.75, 3.15, 0.4, 16, "F8FAFC", True, FONT_DISPLAY)
    text(s, body, x + 0.25, 4.2, 3.15, 0.95, 11.5, "9EACC4", spacing=1.15)

shape(s, 0.85, 5.62, 11.65, 0.88, "2A1834", "7A3A5C", MSO_SHAPE.ROUNDED_RECTANGLE, 0.12)
shape(s, 0.85, 5.62, 0.05, 0.88, "F472B6", kind=MSO_SHAPE.RECTANGLE)
text(s, "💡", 1.08, 5.78, 0.6, 0.5, 22)
text(s, "The missing piece isn't a smarter model. It's a smarter way to practice prompts.",
     1.72, 5.82, 10.4, 0.5, 15, "DBE4F5", True)
footer(s, 2)

# ----------------------------------------------------------------------------
# SLIDE 3 — THE IDEA
# ----------------------------------------------------------------------------
s = new_slide(3)
eyebrow(s, "THE BIG IDEA", 0.6, "A78BFA")
heading(s, [("What if prompts had a ", "F8FAFC", True),
            ("gym?", "67E8F9", True)], 0.94, 34)
text(s, "Just like muscles, prompt skills grow with deliberate practice.\nPrompt Gym turns prompt engineering into a daily workout —\nwith real reps, real scores and real progress.",
     0.87, 2.5, 5.6, 1.5, 14, "9EACC4", spacing=1.25)
pill(s, "PRACTICE", 0.87, 4.25, 1.2, 0.36, "2A1B4B", "6D4BB0", "DDD6FE", 9)
pill(s, "MEASURE", 2.17, 4.25, 1.15, 0.36, "0C2B33", "226C78", "A5F3FC", 9)
pill(s, "IMPROVE", 3.42, 4.25, 1.15, 0.36, "3A1B36", "8A3B6C", "F9A8D4", 9)
pill(s, "REPEAT", 4.67, 4.25, 1.1, 0.36, "12332B", "2E7A62", "A7F3D0", 9)
text(s, "Same prompt. Better version. Every single day.", 0.87, 5.05, 5.5, 0.4, 12, "8291AB")

shape(s, 7.15, 1.75, 4.6, 4.6, None, "6D4BB0", MSO_SHAPE.OVAL)
shape(s, 7.55, 2.15, 3.8, 3.8, "221C4B", "6D6BB0", MSO_SHAPE.OVAL)
text(s, "⚡", 8.55, 2.75, 1.8, 0.8, 40, "FFFFFF", False, align=PP_ALIGN.CENTER)
rich(s, [("PROMPT\n", "F8FAFC", True, 24), ("GYM", "67E8F9", True, 24)],
     8.1, 3.7, 2.7, 1.3, size=24, align=PP_ALIGN.CENTER, spacing=0.9)
text(s, "GET STRONGER", 8.2, 5.05, 2.5, 0.3, 9, "94A3B8", True, align=PP_ALIGN.CENTER)
pill(s, "PRACTICE", 8.7, 1.48, 1.5, 0.36, "241A45", "6D4BB0", "DDD6FE", 9)
pill(s, "MEASURE", 11.25, 3.5, 1.4, 0.36, "0C2B33", "226C78", "A5F3FC", 9)
pill(s, "IMPROVE", 6.55, 4.9, 1.4, 0.36, "3A1B36", "8A3B6C", "F9A8D4", 9)
footer(s, 3)

# ----------------------------------------------------------------------------
# SLIDE 4 — WORKOUT LOOP
# ----------------------------------------------------------------------------
s = new_slide(4)
eyebrow(s, "THE WORKOUT LOOP", 0.6, "6EE7B7")
heading(s, [("One rep. Real feedback. ", "F8FAFC", True),
            ("Visible gains.", "67E8F9", True)], 0.94, 33)
shape(s, 1.3, 3.05, 10.7, 0.025, "2E6E67", kind=MSO_SHAPE.RECTANGLE)
steps = [
    ("01", "🎯", "Pick a drill", "Choose a real-world challenge from the daily deck.", "A78BFA"),
    ("02", "✍️", "Write your prompt", "Use the lab. Add persona, context, format and constraints.", "67E8F9"),
    ("03", "⚡", "Get scored instantly", "See a score plus a breakdown of what worked and what didn't.", "F9A8D4"),
    ("04", "🏆", "Level up", "Unlock harder drills, badges and a spot on the board.", "6EE7B7"),
]
for k, (num, sym, title, body, accent) in enumerate(steps):
    x = 0.85 + k * 2.95
    card(s, x, 2.65, 2.75, 3.05, accent)
    text(s, num, x + 0.22, 2.9, 1.0, 0.6, 30, accent, True, FONT_DISPLAY)
    text(s, sym, x + 0.22, 3.55, 2.3, 0.7, 36)
    text(s, title, x + 0.22, 4.35, 2.35, 0.4, 14, "F8FAFC", True, FONT_DISPLAY)
    text(s, body, x + 0.22, 4.8, 2.32, 0.8, 10.5, "9EACC4", spacing=1.15)
text(s, "Average session: 7 minutes  •  Repeat daily for compounding skill",
     0.85, 6.05, 11.6, 0.35, 12, "8291AB", False, align=PP_ALIGN.CENTER)
footer(s, 4)

# ----------------------------------------------------------------------------
# SLIDE 5 — FEATURES
# ----------------------------------------------------------------------------
s = new_slide(5)
eyebrow(s, "THE TOOLKIT", 0.6, "A78BFA")
heading(s, [("Everything you need to ", "F8FAFC", True),
            ("get stronger.", "67E8F9", True)], 0.94, 33)
features = [
    ("🧪", "Prompt Lab", "A clean editor built for writing and iterating fast."),
    ("📊", "Instant Scoring", "Clarity, context, specificity and creativity — measured."),
    ("📅", "Daily Drills", "Fresh challenges every day, beginner through pro."),
    ("🏅", "Leaderboard", "Friendly competition that keeps you coming back."),
    ("📈", "Progress Dashboard", "Track streaks, scores and skill growth over time."),
    ("📚", "Prompt Library", "Save your best prompts and reuse them anywhere."),
]
for k, (sym, title, body) in enumerate(features):
    row, col = divmod(k, 3)
    x = 0.85 + col * 4.0
    y = 2.5 + row * 2.05
    accent = ["A78BFA", "67E8F9", "F9A8D4", "6EE7B7", "818CF8", "F0ABFC"][k]
    card(s, x, y, 3.65, 1.85, accent)
    icon(s, x + 0.25, y + 0.25, sym, accent, 0.5)
    text(s, title, x + 0.88, y + 0.3, 2.55, 0.4, 14, "F8FAFC", True, FONT_DISPLAY)
    text(s, body, x + 0.25, y + 0.95, 3.15, 0.7, 11, "9EACC4", spacing=1.15)
footer(s, 5)

# ----------------------------------------------------------------------------
# SLIDE 6 — BENEFITS
# ----------------------------------------------------------------------------
s = new_slide(6)
eyebrow(s, "WHY IT WORKS", 0.6, "F9A8D4")
heading(s, [("Built for learners.\n", "F8FAFC", True),
            ("Loved by builders.", "67E8F9", True)], 0.94, 33)
text(s, "MADE FOR", 0.87, 2.55, 4.0, 0.3, 10, "94A3B8", True)
audience = [
    ("◆", "Students & curious beginners", "C4B5FD"),
    ("◆", "Developers shipping AI features", "67E8F9"),
    ("◆", "Marketers & content teams", "F9A8D4"),
    ("◆", "Anyone who uses AI every day", "6EE7B7"),
]
for k, (sym, label, col) in enumerate(audience):
    text(s, sym + "   " + label, 0.87, 2.95 + k * 0.55, 5.3, 0.4, 13.5, "DCE5F5", False)
card(s, 0.85, 5.25, 5.3, 1.35, "F472B6")
text(s, "\"I went from copying random prompts to actually designing\nthem. The scores make it click.\"",
     1.1, 5.5, 4.85, 0.7, 12, "CBD5E1", False, spacing=1.2)
text(s, "— Early tester (placeholder quote)", 1.1, 6.18, 4.8, 0.25, 9.5, "7F8DA7")

metrics = [
    ("10×", "faster learning with feedback on every rep", "A78BFA"),
    ("100+", "guided drills across real-world use cases", "67E8F9"),
    ("0", "setup needed — just open, write and improve", "F0ABFC"),
]
for k, (big, label, col) in enumerate(metrics):
    y = 2.5 + k * 1.45
    card(s, 6.7, y, 5.8, 1.3, col)
    text(s, big, 6.98, y + 0.15, 1.55, 0.9, 34, col, True, FONT_DISPLAY)
    text(s, label, 8.6, y + 0.3, 3.6, 0.7, 12, "9EACC4", spacing=1.2)
footer(s, 6)

# ----------------------------------------------------------------------------
# SLIDE 7 — PRODUCT PREVIEW
# ----------------------------------------------------------------------------
s = new_slide(7)
eyebrow(s, "PRODUCT PREVIEW", 0.6, "67E8F9")
heading(s, [("A workspace that ", "F8FAFC", True),
            ("feels like a game.", "67E8F9", True)], 0.9, 32)
shape(s, 0.85, 2.35, 11.65, 4.35, "0B1020", "39435F", MSO_SHAPE.ROUNDED_RECTANGLE, 0.05)
# sidebar
shape(s, 0.85, 2.35, 2.15, 4.35, "080D1B", kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.05)
rich(s, [("◆ Prompt", "F8FAFC", True, 14), ("Gym", "67E8F9", True, 14)],
     1.08, 2.62, 1.9, 0.4, size=14)
nav_items = ["▦  Daily Drills", "⌨  Prompt Lab", "📈  My Progress", "🏆  Leaderboard", "📚  Library"]
for k, item in enumerate(nav_items):
    if k == 0:
        shape(s, 1.02, 3.2, 1.82, 0.42, "2A1B4B", kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.2)
        col = "DDD6FE"
    else:
        col = "8C9AB3"
    text(s, item, 1.12, 3.24 + k * 0.52, 1.8, 0.35, 10, col, k == 0)
card(s, 1.02, 6.0, 1.82, 0.55, "22D3EE", "0C2B33", "226C78", 0.03)
text(s, "STREAK", 1.18, 6.05, 1.5, 0.2, 8, "67E8F9", True)
text(s, "7 days 🔥", 1.18, 6.24, 1.5, 0.25, 13, "F8FAFC", True, FONT_DISPLAY)

# main editor
text(s, "DRILL 04 / 30  ·  Product Launch Copy", 3.25, 2.62, 5.2, 0.3, 10, "94A3B8")
pill(s, "INTERMEDIATE", 9.15, 2.6, 1.5, 0.32, "0C2B33", "226C78", "A5F3FC", 8.5)
shape(s, 3.25, 3.05, 5.6, 2.8, "070B17", "26304B", MSO_SHAPE.ROUNDED_RECTANGLE, 0.08)
text(s, "// your prompt\nAct as a startup copywriter.\nWrite a tagline for a fitness app\nthat makes prompt practice fun.\nUnder 8 words. Bold tone. ▌",
     3.45, 3.25, 5.2, 2.4, 11, "CBD5E1", False, MONO, spacing=1.3)
button(s, "⚡  Score my prompt", 3.25, 6.05, 2.7, 0.48)
button(s, "↺  Reset", 6.08, 6.05, 1.5, 0.48, primary=False)

# score panel
shape(s, 9.0, 3.05, 0.015, 2.95, "26304B", kind=MSO_SHAPE.RECTANGLE)
text(s, "SCORE BREAKDOWN", 9.25, 3.1, 3.0, 0.3, 9, "94A3B8", True)
shape(s, 9.55, 3.55, 1.2, 1.2, "22D3EE", kind=MSO_SHAPE.OVAL)
shape(s, 9.68, 3.68, 0.94, 0.94, "0B1020", kind=MSO_SHAPE.OVAL)
text(s, "92", 9.68, 3.78, 0.94, 0.5, 24, "67E8F9", True, align=PP_ALIGN.CENTER)
text(s, "/ 100", 9.68, 4.26, 0.94, 0.2, 8, "94A3B8", False, align=PP_ALIGN.CENTER)
bars = [("Clarity", 0.94, "A78BFA"), ("Context", 0.88, "67E8F9"), ("Creativity", 0.81, "F0ABFC")]
for k, (label, val, col) in enumerate(bars):
    y = 5.0 + k * 0.5
    text(s, label, 9.25, y, 1.6, 0.22, 9.5, "CBD5E1")
    shape(s, 10.1, y + 0.06, 1.85, 0.1, "26304B", kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.5)
    shape(s, 10.1, y + 0.06, 1.85 * val, 0.1, col, kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.5)
footer(s, 7)

# ----------------------------------------------------------------------------
# SLIDE 8 — ROADMAP
# ----------------------------------------------------------------------------
s = new_slide(8)
eyebrow(s, "THE ROADMAP", 0.6, "FDE68A")
heading(s, [("Where we go ", "F8FAFC", True), ("next.", "67E8F9", True)], 0.94, 34)
shape(s, 1.15, 3.06, 11.0, 0.03, "6D5AA8", kind=MSO_SHAPE.RECTANGLE)
road = [
    ("NOW · MVP", "Core drills + scoring", "The essential workout loop, live and polished.", "8B5CF6", "A78BFA"),
    ("NEXT · COMMUNITY", "Shared drills & badges", "Community-made challenges and achievement drops.", "22D3EE", "67E8F9"),
    ("LATER · BATTLES", "Live prompt duels", "Compete head-to-head on the same drill in real time.", "D946EF", "F9A8D4"),
    ("FUTURE · AI COACH", "Personal coaching", "A coach that builds a training plan just for you.", "F59E0B", "FDE68A"),
]
for k, (phase, title, body, dot, accent) in enumerate(road):
    x = 0.85 + k * 2.95
    shape(s, x + 0.2, 2.88, 0.36, 0.36, dot, kind=MSO_SHAPE.OVAL)
    text(s, phase, x, 3.45, 2.75, 0.3, 9, accent, True)
    text(s, title, x, 3.85, 2.75, 0.8, 15, "F8FAFC", True, FONT_DISPLAY)
    text(s, body, x, 4.7, 2.7, 1.0, 10.5, "9EACC4", spacing=1.2)
shape(s, 0.85, 6.05, 11.65, 0.75, "1B1A3A", "4C3D8F", MSO_SHAPE.ROUNDED_RECTANGLE, 0.15)
text(s, "Small daily reps. Serious long-term skill.", 1.15, 6.25, 7.5, 0.4, 14, "DBE4F5", True)
pill(s, "BUILD · MEASURE · REPEAT", 9.0, 6.22, 3.1, 0.4, "2A1B4B", "6D4BB0", "DDD6FE", 9)
footer(s, 8)

# ----------------------------------------------------------------------------
# SLIDE 9 — CLOSING
# ----------------------------------------------------------------------------
s = new_slide(9)
pill(s, "THE FINAL REP", 5.15, 1.05, 3.0, 0.42, "2A1B4B", "6D4BB0", "DDD6FE", 9.5)
rich(s, [("Let's get your prompts\n", "F8FAFC", True, 46),
         ("in shape.", "67E8F9", True, 46)],
     1.0, 1.85, 11.33, 2.0, size=46, align=PP_ALIGN.CENTER, spacing=0.98)
text(s, "Prompt Gym — where great AI starts with a great prompt.\nPractice today. Master tomorrow.",
     2.2, 4.05, 8.93, 0.9, 15, "9EACC4", False, align=PP_ALIGN.CENTER, spacing=1.25)
button(s, "Let's talk  →", 4.95, 5.15, 1.7)
button(s, "Questions?", 6.78, 5.15, 1.6, primary=False)
text(s, "TEAM NAME  •  EMAIL  •  2026", 3.5, 6.05, 6.33, 0.3, 9, "718099", True,
     align=PP_ALIGN.CENTER)
text(s, "T H A N K   Y O U", 3.5, 6.42, 6.33, 0.3, 11, "4C5A76", True,
     align=PP_ALIGN.CENTER, font=FONT_DISPLAY)
footer(s, 9)

prs.save(PPTX_PATH)
print("Saved:", PPTX_PATH)
print("Slides:", len(prs.slides._sldIdLst))
