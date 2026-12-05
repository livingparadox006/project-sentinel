#!/usr/bin/env python3
"""Generate the PROJECT SENTINEL pitch deck.

16:9, 16 slides, real PowerPoint Morph transitions (p159:morph), strict grid
alignment, automated geometry/text-fit validation.

Run:  PYTHONPATH=/tmp/pptxdeps:.deps:. python3 scripts/make_pitch_deck.py
"""
import os
import sys
import zipfile
from pathlib import Path

import qrcode
from lxml import etree
from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "PROJECT SENTINEL - Pitch Deck.pptx"
QR_PATH = Path("/tmp/sentinel_qr.png")

LIVE = "https://project-sentinel-lia3.onrender.com"
GITHUB = "https://github.com/livingparadox006/project-sentinel"
EMAIL = "subashchanderboss555@gmail.com"
TEAM_ID = "TRIV224"
TEAM_NAME = "Spartans"
TOTAL = 16

# ---------------------------------------------------------------- design system
W, H = 13.333, 7.5
M = 0.7
CW = W - 2 * M  # 11.933

BG = "0B1220"
PANEL = "111C2E"
PANEL2 = "17243A"
STROKE = "24324A"
TEXT = "E8EEF7"
MUTED = "94A3B8"
CYAN = "22D3EE"
TEAL = "2DD4BF"
GREEN = "34D399"
AMBER = "FBBF24"
ROSE = "FB7185"
PURPLE = "A78BFA"
RED = "F43F5E"
WHITE = "FFFFFF"

BODY = "Segoe UI"
MONO = "Consolas"

BEASTS = [
    ("Wolf", GREEN, "Low", "read metrics · read logs · list processes", "Automatic"),
    ("Tiger", AMBER, "Medium", "restart service · clear cache · revert config", "One click + rollback"),
    ("Demon", ROSE, "High", "block port · unblock port · vacuum DB", "Explicit approval + backup"),
    ("Dragon", PURPLE, "Severe", "change setting · grant permission", "Two approvers"),
    ("God", RED, "Critical", "expose secrets · drop DB · format disk", "Blocked + lockdown"),
]

P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
etree.register_namespace("p159", P159)
etree.register_namespace("p14", P14)


def RGB(hexstr):
    return RGBColor.from_string(hexstr)


def shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=0.75, radius=None,
          decor=False):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if decor:
        s.name = "decor " + s.name
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = RGB(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = RGB(line)
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    return s


def panel(slide, x, y, w, h, fill=PANEL, line=STROKE, radius=0.06):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=fill, line=line, radius=radius)


def _style_run(run, size, color, bold, font, italic, spc):
    f = run.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = RGB(color)
    if spc is not None:
        run._r.get_or_add_rPr().set("spc", str(int(spc * 100)))


def text(slide, x, y, w, h, s, size=12, color=TEXT, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=BODY, italic=False,
         spc=None, line_spacing=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    r = p.add_run()
    r.text = s
    _style_run(r, size, color, bold, font, italic, spc)
    return tb


def rich(slide, x, y, w, h, parts, size=12, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, line_spacing=None, spc=None):
    """parts = [(text, color, bold), ...] in one paragraph."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    for s, color, bold in parts:
        r = p.add_run()
        r.text = s
        _style_run(r, size, color, bold, BODY, False, spc)
    return tb


def bullets(slide, x, y, w, h, items, size=11, color=TEXT,
            bullet_color=CYAN, gap=7, line_spacing=1.08):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = line_spacing
        r1 = p.add_run()
        r1.text = "•  "
        _style_run(r1, size, bullet_color, True, BODY, False, None)
        r2 = p.add_run()
        r2.text = item
        _style_run(r2, size, color, False, BODY, False, None)
    return tb


def footer(slide, num=None, left="PROJECT SENTINEL  ·  SPARTANS  ·  TRIV224"):
    if num is None:
        num = _SLIDE_NO["n"]
    rule = shape(slide, MSO_SHAPE.RECTANGLE, M, 6.95, CW, 0.012, fill=STROKE)
    rule.name = "FooterRule"
    left_box = text(slide, M, 7.03, 6.6, 0.24, left,
                    8.5, MUTED, bold=True, spc=1.1)
    left_box.name = "FooterLeft"
    num_box = text(slide, 10.6, 7.03, 2.03, 0.24, f"{num:02d} / {TOTAL:02d}",
                   8.5, MUTED, align=PP_ALIGN.RIGHT, spc=0.8)
    num_box.name = "FooterNum"


def header(slide, kicker, title, num=None):
    mark = shape(slide, MSO_SHAPE.HEXAGON, M, 0.42, 0.26, 0.26, fill=CYAN)
    mark.name = "BrandMark"
    brand = text(slide, M + 0.38, 0.4, 5.2, 0.3, "PROJECT SENTINEL", 9, MUTED,
                 bold=True, spc=1.6, anchor=MSO_ANCHOR.MIDDLE)
    brand.name = "Brand"
    kick = text(slide, M, 0.9, 10.5, 0.26, kicker.upper(), 9.5, CYAN,
                bold=True, spc=1.8)
    kick.name = "Kicker"
    heading = text(slide, M, 1.18, CW, 0.62, title, 28, TEXT, bold=True)
    heading.name = "Title"
    rule = shape(slide, MSO_SHAPE.RECTANGLE, M, 1.94, 1.1, 0.05, fill=CYAN)
    rule.name = "TitleRule"
    footer(slide, num)


def add_morph(slide, dur_ms=650):
    """Insert a genuine PowerPoint Morph transition (p159:morph byObject)."""
    sld = slide._element
    for t in sld.findall(qn("p:transition")):
        sld.remove(t)
    trans = etree.Element(qn("p:transition"))
    trans.set("spd", "slow")
    trans.set("{%s}dur" % P14, str(dur_ms))
    morph = etree.SubElement(trans, "{%s}morph" % P159)
    morph.set("option", "byObject")
    clr = sld.find(qn("p:clrMapOvr"))
    if clr is not None:
        clr.addnext(trans)
    else:
        sld.append(trans)


def connector(slide, x1, y1, x2, y2, color=STROKE, width=1.25, arrow=True):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                   Inches(x2), Inches(y2))
    c.line.color.rgb = RGB(color)
    c.line.width = Pt(width)
    if arrow:
        ln = c.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return c


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


_SLIDE_NO = {"n": 0}


def new_slide(prs):
    _SLIDE_NO["n"] += 1
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGB(BG)
    return s


def make_qr():
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=12, border=2)
    qr.add_data(LIVE)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img.save(QR_PATH)


# ---------------------------------------------------------------- slides
def slide_title(prs):
    """Team-only cover: no project information on slide 1."""
    s = new_slide(prs)

    # team emblem
    shape(s, MSO_SHAPE.HEXAGON, 9.2, 1.18, 3.3, 3.75, fill=None, line=CYAN, line_w=1.5)
    shape(s, MSO_SHAPE.HEXAGON, 9.65, 1.6, 2.4, 2.9, fill=PANEL, line=STROKE)
    text(s, 9.65, 1.6, 2.4, 2.9, "S", 96, CYAN, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, M, 0.9, 8.2, 0.26, "TRIVORA 2026  ·  GENERATIVE AI × CLOUD",
         11, CYAN, bold=True, spc=1.7)
    cover_title = text(s, M, 1.18, 8.4, 0.95, "PROJECT SENTINEL", 56, TEXT, bold=True)
    cover_title.name = "Title"
    cover_rule = shape(s, MSO_SHAPE.RECTANGLE, M, 2.16, 1.65, 0.07, fill=CYAN)
    cover_rule.name = "TitleRule"

    text(s, M, 2.38, 2.2, 0.36, "SPARTANS", 20, CYAN, bold=True, spc=1.2)
    panel(s, 2.95, 2.35, 2.45, 0.42, fill=PANEL, line=CYAN, radius=0.5)
    text(s, 2.95, 2.35, 2.45, 0.42, "TEAM ID  ·  TRIV224", 10.5, CYAN, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spc=1.2)

    text(s, M, 2.92, 5.0, 0.24, "TEAM MEMBERS", 8.5, MUTED, bold=True, spc=1.4)
    members = [
        ("Subash Chandra Bose S B G", True),
        ("Muralibabu K", False),
        ("Priyadharshini S", False),
        ("Madhusri G", False),
    ]
    for i, (name, lead) in enumerate(members):
        y = 3.22 + i * 0.4
        parts = [(name, TEXT, True)]
        if lead:
            parts.append(("   ·  TEAM LEAD", CYAN, True))
        rich(s, M, y, 7.0, 0.3, parts, size=14)

    text(s, M, 5.25, 1.2, 0.24, "CONTACT", 8.5, MUTED, bold=True, spc=1.4)
    text(s, M + 1.25, 5.22, 6.2, 0.3, EMAIL, 11.5, CYAN)

    text(s, M, 6.55, 8.6, 0.26,
         "TRIVORA 2026  ·  5–6 December 2026  ·  Generative AI × Cloud",
         9.5, MUTED)
    footer(s, left="SPARTANS  ·  TEAM TRIV224")

    notes(s, "Title slide: PROJECT SENTINEL, team Spartans (TRIV224). Four members; "
             "Subash is the team lead. Problem starts on the next slide.")


def slide_problem(prs):
    s = new_slide(prs)
    header(s, "The gap", "Monitoring says it broke. Nothing says what to do.")

    cards = [
        ("01", "Alert fatigue",
         "Dozens of signals fire at once. A human still has to join the dots — under pressure."),
        ("02", "Slow, manual recovery",
         "Investigate, decide, fix, hope. Every minute costs revenue and trust."),
        ("03", "Risky changes",
         "One config line can take production down — and nobody checks it before it ships."),
    ]
    for i, (num, title, body) in enumerate(cards):
        y = 2.22 + i * 1.24
        panel(s, M, y, 6.35, 1.08)
        shape(s, MSO_SHAPE.OVAL, 0.95, y + 0.31, 0.46, 0.46, fill=PANEL2, line=STROKE)
        text(s, 0.95, y + 0.31, 0.46, 0.46, num, 9.5, CYAN, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, 1.62, y + 0.17, 5.4, 0.3, title, 14, TEXT, bold=True)
        text(s, 1.62, y + 0.52, 5.35, 0.46, body, 11, MUTED, line_spacing=1.05)

    panel(s, 7.35, 2.22, 5.28, 3.62, fill=PANEL2)
    text(s, 7.65, 2.44, 4.6, 0.24, "THE REAL COST", 8.5, AMBER, bold=True, spc=1.4)
    bullets(s, 7.65, 2.82, 4.65, 1.55, [
        "Detection is solved. Operation is not.",
        "No proof the fix actually worked.",
        "Small teams have no SRE bench.",
    ], size=11, color=TEXT, bullet_color=AMBER, gap=10)
    shape(s, MSO_SHAPE.RECTANGLE, 7.65, 4.52, 4.65, 0.012, fill=STROKE)
    text(s, 7.65, 4.72, 4.7, 0.4, "The tools watch.", 17, TEXT, bold=True)
    text(s, 7.65, 5.12, 4.7, 0.4, "People operate.", 17, CYAN, bold=True)

    panel(s, M, 6.02, CW, 0.56, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 6.02, 0.07, 0.56, fill=CYAN)
    rich(s, M + 0.25, 6.02, 11.4, 0.56,
         [("Sentinel closes the loop", CYAN, True),
          ("  —  detect, explain, repair, verify.", TEXT, False)],
         size=12.5, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "The gap is not detection. It is the operation after the alert: "
             "diagnosis, safe action, and proof of recovery.")


def slide_loop(prs):
    s = new_slide(prs)
    header(s, "The loop", "From alert to verified recovery — one loop")

    steps = [
        ("01", "DETECT", "thresholds + z-score"),
        ("02", "DIAGNOSE", "evidence-cited RCA"),
        ("03", "DECIDE", "beast-level gates"),
        ("04", "ACT", "allowlisted actions"),
        ("05", "VERIFY", "before / after proof"),
    ]
    x0, w, gap = M, 2.34, 0.06
    for i, (num, name, cap) in enumerate(steps):
        x = x0 + i * (w + gap)
        c = shape(s, MSO_SHAPE.CHEVRON, x, 2.18, w, 0.95,
                  fill=PANEL2, line=CYAN, line_w=0.9)
        tf = c.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.16)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r1 = p.add_run()
        r1.text = num + "  "
        _style_run(r1, 9, CYAN, True, BODY, False, None)
        r2 = p.add_run()
        r2.text = name
        _style_run(r2, 11.5, TEXT, True, BODY, False, 0.8)
        text(s, x + 0.28, 3.28, w - 0.4, 0.3, cap, 9.5, MUTED,
             align=PP_ALIGN.CENTER)

    pillars = [
        ("Evidence-grounded AI", "Every claim cites E1…En. No evidence, no diagnosis.", CYAN),
        ("Human authority", "Risky actions wait for a named approver.", AMBER),
        ("Proof, not promises", "Re-measure. Pass, roll back, or retry.", GREEN),
    ]
    for i, (title, body, accent) in enumerate(pillars):
        x = M + i * 4.05
        panel(s, x, 4.18, 3.83, 1.52)
        shape(s, MSO_SHAPE.RECTANGLE, x, 4.18, 3.83, 0.06, fill=accent)
        text(s, x + 0.28, 4.4, 3.3, 0.3, title, 13.5, TEXT, bold=True)
        text(s, x + 0.28, 4.78, 3.3, 0.7, body, 10.5, MUTED, line_spacing=1.08)

    panel(s, M, 6.0, CW, 0.56, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 6.0, 0.07, 0.56, fill=GREEN)
    rich(s, M + 0.25, 6.0, 11.3, 0.56,
         [("If verification fails:", TEXT, True),
          ("  automatic rollback  →  alternative action (max 2 retries).", MUTED, False)],
         size=11.5, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "Five stages, one loop. The differentiator is stage five: the system "
             "proves the repair worked or reverses it.")


def slide_demo(prs):
    s = new_slide(prs)
    header(s, "Live demo", "Two real failures, repaired live")

    acts = [
        ("ACT 1", "CPU runaway", AMBER,
         "A real busy thread pins the CPU. Sentinel detects sustained load, "
         "diagnoses the loop and proposes a restart.",
         "cpu_pct 100%  ·  baseline 12%  ·  3 samples",
         "Inspired by the Cloudflare outage, 20 Jun 2024"),
        ("ACT 2", "Bad config change", ROSE,
         "workers = 0 is applied. Change Guard warns first; applied anyway, "
         "Sentinel detects the outage and recovers it.",
         "workers = 0  ·  service_up = false  ·  errors spike",
         "Inspired by the Cloudflare R2 incident, 6 Feb 2025"),
    ]
    for i, (tag, title, accent, body, signal, src) in enumerate(acts):
        x = M + i * 6.07
        panel(s, x, 2.18, 5.86, 2.16)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.18, 0.07, 2.16, fill=accent)
        text(s, x + 0.3, 2.38, 2.0, 0.24, tag, 8.5, accent, bold=True, spc=1.4)
        text(s, x + 0.3, 2.62, 5.2, 0.32, title, 15.5, TEXT, bold=True)
        text(s, x + 0.3, 3.02, 5.25, 0.6, body, 10.5, MUTED, line_spacing=1.08)
        panel(s, x + 0.3, 3.7, 5.2, 0.34, fill=PANEL2, line=None, radius=0.2)
        text(s, x + 0.45, 3.7, 4.9, 0.34, signal, 8.5, accent, bold=True,
             font=MONO, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.3, 4.06, 5.25, 0.24, src, 8.5, MUTED, italic=True)

    centers = [1.55 + i * 2.56 for i in range(5)]
    shape(s, MSO_SHAPE.RECTANGLE, centers[0], 5.19, centers[-1] - centers[0], 0.02,
          fill=STROKE)
    labels = [("INJECT", "fault starts"), ("DETECT", "incident + RCA"),
              ("APPROVE", "beast gate"), ("EXECUTE", "allowlisted"),
              ("VERIFY", "metrics prove it")]
    for cx, (name, cap) in zip(centers, labels):
        shape(s, MSO_SHAPE.OVAL, cx - 0.11, 5.1, 0.22, 0.22, fill=BG, line=CYAN,
              line_w=1.4)
        shape(s, MSO_SHAPE.OVAL, cx - 0.045, 5.165, 0.09, 0.09, fill=CYAN)
        text(s, cx - 0.85, 5.4, 1.7, 0.24, name, 9, TEXT, bold=True,
             align=PP_ALIGN.CENTER, spc=1.0)
        text(s, cx - 0.9, 5.64, 1.8, 0.24, cap, 8.5, MUTED, align=PP_ALIGN.CENTER)

    panel(s, M, 6.12, CW, 0.56, fill=PANEL2, line=None)
    rich(s, M + 0.28, 6.12, 11.4, 0.56,
         [("Scored eval  ", MUTED, True),
          ("7/7 detected  ·  7/7 RCA  ·  7/7 evidence  ·  7/7 action  ·  7/7 recovered",
           CYAN, True)],
         size=11.5, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "Run the demo: inject CPU, approve the Tiger action, show the verification "
             "checks. Then Change Guard with workers=0, apply anyway, watch recovery. "
             "Fallback: the recorded video.")


def slide_beasts(prs):
    s = new_slide(prs)
    header(s, "Risk model", "Five beast levels. One non-negotiable rule.")

    w, gap = 2.25, 0.17
    for i, (name, color, tier, examples, gate) in enumerate(BEASTS):
        x = M + i * (w + gap)
        panel(s, x, 2.18, w, 3.4)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.18, w, 0.08, fill=color)
        text(s, x + 0.2, 2.38, w - 0.4, 0.3, name, 16, color, bold=True)
        text(s, x + 0.2, 2.72, w - 0.4, 0.24, tier, 9.5, MUTED, bold=True, spc=1.0)
        shape(s, MSO_SHAPE.RECTANGLE, x + 0.2, 3.06, w - 0.4, 0.012, fill=STROKE)
        text(s, x + 0.2, 3.16, w - 0.4, 0.22, "EXAMPLES", 7.5, MUTED, bold=True, spc=1.2)
        text(s, x + 0.2, 3.4, w - 0.4, 0.78, examples, 9.5, TEXT, line_spacing=1.06)
        text(s, x + 0.2, 4.28, w - 0.4, 0.22, "GATE", 7.5, MUTED, bold=True, spc=1.2)
        text(s, x + 0.2, 4.52, w - 0.4, 0.9, gate, 9.5, color, bold=True,
             line_spacing=1.06)

    panel(s, M, 5.84, CW, 0.64, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 5.84, 0.07, 0.64, fill=CYAN)
    rich(s, M + 0.26, 5.84, 11.3, 0.64,
         [("Monotonic classifier  ", CYAN, True),
          ("catalog → arguments → sensitivity → uncertainty → model opinion. "
           "Each stage may only raise the level.", TEXT, False)],
         size=11, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "The AI can only raise risk, never lower it. Prompt injection can buy "
             "an attacker more approvals, never fewer.")


def slide_novelties(prs):
    s = new_slide(prs)
    header(s, "What's new", "Six ideas that make autonomy safe")

    items = [
        ("01", "Pre-change guard", "Predicts what a config or code change will break — before it is applied.",
         "Bad deploys stop at the door."),
        ("02", "Monotonic risk", "Prompt injection can add approvals, never remove them.",
         "Attackers cannot lower the bar."),
        ("03", "God lockdown", "Containment, not destruction: quarantine, block traffic, preserve data.",
         "Data survives the incident."),
        ("04", "Verification-first", "Re-measures after every fix; auto-rollback when it fails.",
         "No fix is trusted until proven."),
        ("05", "Tamper-evident audit", "SHA-256 hash chain exposes any edited history.",
         "History cannot be rewritten."),
        ("06", "Measured AI", "Fuzzy matches raise risk; five-dimension eval proves quality.",
         "Quality is measured, not claimed."),
    ]
    w, h, gap = 3.83, 1.9, 0.22
    for i, (num, title, body, impact) in enumerate(items):
        col, row = i % 3, i // 3
        x = M + col * (w + gap)
        y = 2.18 + row * (h + 0.15)
        panel(s, x, y, w, h)
        text(s, x + 0.22, y + 0.2, 0.3, 0.24, num, 9, CYAN, bold=True, spc=1.0)
        text(s, x + 0.52, y + 0.16, w - 0.75, 0.3, title, 13.5, TEXT, bold=True)
        text(s, x + 0.22, y + 0.6, w - 0.44, 0.62, body, 10.5, MUTED,
             line_spacing=1.08)
        shape(s, MSO_SHAPE.RECTANGLE, x + 0.22, y + 1.36, w - 0.44, 0.012, fill=STROKE)
        text(s, x + 0.22, y + 1.48, w - 0.44, 0.3, impact, 9.5, CYAN, bold=True)

    rich(s, M, 6.38, CW, 0.4,
         [("Combination, not a clone", CYAN, True),
          ("  —  proactive guard + risk-tiered approvals + verified recovery + tamper-evident audit.",
           MUTED, False)],
         size=10.5)

    notes(s, "No single feature is unprecedented. The novelty is the combination, "
             "packaged for teams without an SRE department.")


def slide_ai(prs):
    s = new_slide(prs)
    header(s, "AI implementation", "The model explains. The system decides.")

    panel(s, M, 2.18, 6.1, 3.45)
    text(s, M + 0.28, 2.38, 5.4, 0.3, "WHAT THE MODEL RECEIVES", 8.5, CYAN,
         bold=True, spc=1.3)
    ev = [
        ("E1  ", "cpu_pct = 100.0   (baseline 12)"),
        ("E2  ", "mem_mb = 49.0   latency = 4.3 ms"),
        ("E3  ", "service_up = true   errors = 0.0%"),
        ("E4  ", "config = {workers: 2, port: 9000}"),
        ("E5  ", "recent_change = none"),
        ("E6  ", "disk = 2.2%   threads = 5"),
    ]
    for i, (ref, line) in enumerate(ev):
        rich(s, M + 0.28, 2.82 + i * 0.4, 5.5, 0.3,
             [(ref, CYAN, True), (line, TEXT, False)], size=10.5)
    text(s, M + 0.28, 5.24, 5.5, 0.24,
         "An evidence pack — not raw logs.", 9, MUTED, italic=True)

    panel(s, 6.95, 2.18, 5.68, 3.45)
    text(s, 7.23, 2.38, 5.0, 0.3, "GUARDRAILS", 8.5, AMBER, bold=True, spc=1.3)
    bullets(s, 7.23, 2.78, 5.05, 2.5, [
        "Evidence refs must exist — invalid ones are dropped.",
        "Actions restricted to the allowlisted catalog.",
        "JSON schema validated; confidence clamped to 0–1.",
        "12 s timeout → retry → provider fallback.",
    ], size=10.5, color=TEXT, bullet_color=AMBER, gap=9)

    text(s, M, 5.86, 1.6, 0.24, "FALLBACK CHAIN", 8, MUTED, bold=True, spc=1.2)
    for i, (name, color) in enumerate([("Gemini", CYAN), ("Groq", TEAL),
                                       ("Template", MUTED)]):
        x = M + 1.7 + i * 1.62
        panel(s, x, 5.8, 1.45, 0.4, fill=PANEL2, line=STROKE, radius=0.3)
        text(s, x, 5.8, 1.45, 0.4, name, 10, color, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    panel(s, 9.7, 5.8, 2.93, 0.4, fill=PANEL2, line=CYAN, radius=0.3)
    text(s, 9.7, 5.8, 2.93, 0.4, "EVAL  7/7 × 5 DIMENSIONS", 9.5, CYAN, bold=True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spc=0.6)

    text(s, M, 6.42, CW, 0.34,
         "Detection and risk scoring are deterministic — explainable by design.  "
         "Third-party: FastAPI · Uvicorn · httpx · Gemini/Groq. Patterns studied from public repos; no code copied.",
         8.3, MUTED)

    notes(s, "AI is used where it helps: explanation and planning. Detection and risk "
             "stay deterministic. Every claim must cite evidence, and a scored eval "
             "measures the result.")


def slide_cloud(prs):
    s = new_slide(prs)
    header(s, "Cloud & architecture", "One free-tier service. Fully interactive.")

    panel(s, M, 2.18, 7.35, 4.02)
    boxes = [
        (1.0, 2.42, 6.7, 0.58, "Dashboard  ·  HTML / CSS / JS", PANEL2, TEXT),
        (1.0, 3.3, 2.05, 0.72, "Collect", PANEL2, TEXT),
        (3.2, 3.3, 2.15, 0.72, "Detect + Evidence", PANEL2, TEXT),
        (5.5, 3.3, 2.2, 0.72, "Diagnose (LLM)", PANEL2, TEXT),
        (1.0, 4.3, 2.05, 0.72, "Risk + Approval", PANEL2, TEXT),
        (3.2, 4.3, 2.15, 0.72, "Execute (allowlist)", PANEL2, TEXT),
        (5.5, 4.3, 2.2, 0.72, "Verify + Rollback", PANEL2, TEXT),
        (1.0, 5.32, 6.7, 0.58, "SQLite  ·  incidents  ·  approvals  ·  SHA-256 audit chain",
         PANEL2, TEXT),
    ]
    for x, y, w, h, label, fill, color in boxes:
        panel(s, x, y, w, h, fill=fill, line=STROKE, radius=0.14)
        text(s, x, y, w, h, label, 9.5 if h > 0.6 else 10, color, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

    for x in (2.02, 4.27, 6.6):
        connector(s, x, 3.0, x, 3.3, color=CYAN)
        connector(s, x, 4.02, x, 4.3, color=CYAN)
    connector(s, 4.35, 4.62, 4.35, 5.32, color=CYAN)
    connector(s, 2.02, 5.02, 2.02, 5.32, color=CYAN)
    connector(s, 6.6, 5.02, 6.6, 5.32, color=CYAN)

    panel(s, 8.25, 2.18, 4.38, 4.02)
    text(s, 8.5, 2.38, 3.9, 0.3, "DEPLOYED ON RENDER", 8.5, CYAN, bold=True, spc=1.3)
    bullets(s, 8.5, 2.78, 3.9, 1.85, [
        "Singapore · free plan · HTTPS",
        "Single service: demo app embedded in-process",
        "Auto-deploy from GitHub on every push",
        "Free tier sleeps when idle; SQLite is ephemeral",
        "Production path: Postgres + always-on",
    ], size=10.5, color=TEXT, bullet_color=CYAN, gap=8)

    shape(s, MSO_SHAPE.RECTANGLE, 8.5, 4.72, 3.85, 0.012, fill=STROKE)
    text(s, 8.5, 4.84, 3.9, 0.24, "VERIFIED ON THE LIVE INSTANCE", 8, MUTED,
         bold=True, spc=1.2)
    for i, line in enumerate([
        "CPU fault → Tiger → recovered",
        "Change Guard blocks workers = 0",
        "Audit chain ok after every action",
    ]):
        rich(s, 8.5, 5.16 + i * 0.24, 3.9, 0.22,
             [("·  ", GREEN, True), (line, TEXT, False)], size=9)

    rich(s, M, 6.4, CW, 0.3,
         [("Stack:  ", MUTED, True),
          ("Python  ·  FastAPI  ·  SQLite  ·  Render  ·  Gemini / Groq", TEXT, False)],
         size=10)

    notes(s, "One service on Render free tier. The demo app runs in-process, so the "
             "public URL is fully interactive. Limits are stated honestly; production "
             "would use Postgres and an always-on instance.")


def slide_impact(prs):
    s = new_slide(prs)
    header(s, "Impact & business", "SRE-grade safety for teams without an SRE")

    cols = [
        ("WHO", CYAN, ["Small product teams", "Colleges and labs", "Agencies and startups"],
         "Built for 1–50 person teams"),
        ("VALUE", AMBER, ["Lower MTTR and safer changes", "Evidence for every decision", "Audit-ready incident history"],
         "Recover in minutes, not hours"),
        ("MODEL", GREEN, ["Open-core, self-hosted", "Hosted per monitored server", "Setup in minutes, no agents"],
         "Start free · pay per server"),
    ]
    for i, (label, accent, items, proof) in enumerate(cols):
        x = M + i * 4.05
        panel(s, x, 2.18, 3.83, 2.55)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.18, 3.83, 0.06, fill=accent)
        text(s, x + 0.26, 2.4, 3.2, 0.24, label, 8.5, accent, bold=True, spc=1.4)
        bullets(s, x + 0.26, 2.78, 3.3, 1.25, items, size=11, color=TEXT,
                bullet_color=accent, gap=9)
        shape(s, MSO_SHAPE.RECTANGLE, x + 0.26, 4.08, 3.3, 0.012, fill=STROKE)
        text(s, x + 0.26, 4.2, 3.3, 0.3, proof, 10, accent, bold=True)

    stats = [("200", "playbooks"), ("39", "domains"), ("7/7", "eval"), ("5", "risk levels")]
    sw = CW / 4
    for i, (num, label) in enumerate(stats):
        x = M + i * sw
        if i:
            shape(s, MSO_SHAPE.RECTANGLE, x, 5.02, 0.012, 0.72, fill=STROKE)
        text(s, x + 0.2, 5.0, sw - 0.4, 0.42, num, 21, CYAN, bold=True)
        text(s, x + 0.2, 5.45, sw - 0.4, 0.24, label, 9.5, MUTED, bold=True, spc=1.0)

    road = [("NOW", "HTTP / SSH targets", CYAN),
            ("NEXT", "Slack / Teams · Postgres", AMBER),
            ("LATER", "Multi-tenant SaaS", PURPLE)]
    for i, (tag, body, accent) in enumerate(road):
        x = M + i * 4.05
        panel(s, x, 6.02, 3.83, 0.56, fill=PANEL2, line=STROKE, radius=0.25)
        text(s, x + 0.2, 6.02, 0.9, 0.56, tag, 8.5, accent, bold=True,
             anchor=MSO_ANCHOR.MIDDLE, spc=1.2)
        text(s, x + 1.18, 6.02, 2.45, 0.56, body, 10, TEXT, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "The buyer is the team that cannot hire an SRE: small product teams, "
             "colleges, agencies. Open-core plus a hosted per-server plan.")


def slide_close(prs):
    s = new_slide(prs)
    mark = shape(s, MSO_SHAPE.HEXAGON, M, 0.42, 0.26, 0.26, fill=CYAN)
    mark.name = "BrandMark"
    brand = text(s, M + 0.38, 0.4, 5.2, 0.3, "PROJECT SENTINEL", 9, MUTED,
                 bold=True, spc=1.6, anchor=MSO_ANCHOR.MIDDLE)
    brand.name = "Brand"
    kick = text(s, M, 0.9, 8.5, 0.26, "THANK YOU", 9.5, CYAN, bold=True, spc=1.8)
    kick.name = "Kicker"
    heading = text(s, M, 1.18, 8.6, 0.62, "Sentinel is running right now", 30, TEXT, bold=True)
    heading.name = "Title"
    rule = shape(s, MSO_SHAPE.RECTANGLE, M, 1.94, 1.1, 0.05, fill=CYAN)
    rule.name = "TitleRule"

    rows = [
        ("LIVE DEMO", "project-sentinel-lia3.onrender.com"),
        ("GITHUB", "github.com/livingparadox006/project-sentinel"),
        ("EMAIL", EMAIL),
        ("TEAM ID", TEAM_ID),
    ]
    for i, (label, value) in enumerate(rows):
        y = 2.42 + i * 0.46
        text(s, M, y, 1.25, 0.26, label, 8.5, MUTED, bold=True, spc=1.4)
        text(s, M + 1.3, y - 0.03, 6.6, 0.3, value, 12, CYAN if i < 3 else TEXT,
             bold=(i == 3))

    shape(s, MSO_SHAPE.RECTANGLE, M, 4.34, 7.4, 0.012, fill=STROKE)
    text(s, M, 4.52, 7.4, 0.26, "TEAM", 8.5, MUTED, bold=True, spc=1.4)
    text(s, M, 4.8, 7.4, 0.3, "Spartans", 14, CYAN, bold=True)
    text(s, M, 5.18, 7.4, 0.3, "Subash Chandra Bose S B G  ·  Muralibabu K", 11.5, TEXT, bold=True)
    text(s, M, 5.5, 7.4, 0.3, "Priyadharshini S  ·  Madhusri G", 11.5, TEXT, bold=True)
    text(s, M, 6.35, 8.0, 0.34,
         "Detect · Explain · Repair · Verify — with humans in control.",
         13, CYAN, bold=True)

    text(s, 8.55, 2.0, 4.3, 0.26, "SCAN TO OPEN", 8.5, MUTED, bold=True,
         align=PP_ALIGN.CENTER, spc=1.4)
    s.shapes.add_picture(str(QR_PATH), Inches(9.5), Inches(2.32), Inches(2.4), Inches(2.4))
    text(s, 8.55, 4.84, 4.3, 0.28, "Live dashboard", 10, CYAN, bold=True,
         align=PP_ALIGN.CENTER)

    footer(s)
    notes(s, "Close with the live URL and QR. Invite judges to inject a fault "
             "themselves — the instance is fully interactive.")


def slide_novelties2(prs):
    s = new_slide(prs)
    header(s, "Engineering depth", "Six more ideas that elevate the system")

    items = [
        ("07", "Fuzzy composition", "No exact playbook? Nearest matches are composed; uncertainty raises risk.",
         "Adapts to unseen failures."),
        ("08", "Ranked notifications", "What happened, how to fix, what is pending — ordered by beast level.",
         "Operators see what matters first."),
        ("09", "Postmortem export", "One click turns an incident into a Markdown postmortem.",
         "Documentation writes itself."),
        ("10", "Approval integrity", "Persisted approvals, 10-minute auto-deny, two approvers for Dragon.",
         "No silent auto-approval."),
        ("11", "Zero-agent onboarding", "Point at HTTP or SSH. No agent, no Kubernetes, no Helm.",
         "Onboard in minutes, not weeks."),
        ("12", "Cloud-native demo", "One free-tier service runs the monitor and an in-process fault lab.",
         "Judges can break it live."),
    ]
    w, h, gap = 3.83, 1.9, 0.22
    for i, (num, title, body, impact) in enumerate(items):
        col, row = i % 3, i // 3
        x = M + col * (w + gap)
        y = 2.18 + row * (h + 0.15)
        panel(s, x, y, w, h)
        text(s, x + 0.22, y + 0.2, 0.3, 0.24, num, 9, CYAN, bold=True, spc=1.0)
        text(s, x + 0.52, y + 0.16, w - 0.75, 0.3, title, 13.5, TEXT, bold=True)
        text(s, x + 0.22, y + 0.6, w - 0.44, 0.62, body, 10.5, MUTED,
             line_spacing=1.08)
        shape(s, MSO_SHAPE.RECTANGLE, x + 0.22, y + 1.36, w - 0.44, 0.012, fill=STROKE)
        text(s, x + 0.22, y + 1.48, w - 0.44, 0.3, impact, 9.5, CYAN, bold=True)

    rich(s, M, 6.38, CW, 0.4,
         [("Every control is visible in the dashboard", CYAN, True),
          ("  —  no hidden automation, no silent actions.", MUTED, False)],
         size=10.5)

    notes(s, "These are the depth features: fuzzy composition, ranked notifications, "
             "postmortems, approval integrity, zero-agent onboarding and the "
             "single-service cloud demo.")


def slide_knowledge(prs):
    s = new_slide(prs)
    header(s, "Knowledge base", "200 problems built in. 39 domains covered.")

    stats = [("200", "playbooks"), ("39", "domains"), ("7", "eval scenarios"),
             ("0", "exact match required")]
    sw = CW / 4
    for i, (num, label) in enumerate(stats):
        x = M + i * sw
        if i:
            shape(s, MSO_SHAPE.RECTANGLE, x, 2.16, 0.012, 0.62, fill=STROKE)
        text(s, x + 0.18, 2.12, sw - 0.36, 0.4, num, 20, CYAN, bold=True)
        text(s, x + 0.18, 2.52, sw - 0.36, 0.24, label, 9, MUTED, bold=True, spc=0.8)

    panel(s, M, 2.92, 6.2, 2.76)
    text(s, M + 0.25, 3.1, 4.5, 0.24, "TOP DOMAINS", 8.5, CYAN, bold=True, spc=1.3)
    bars = [("Application failures", 13), ("Website performance", 12),
            ("Database management", 12), ("Cloud infrastructure", 11),
            ("Network connectivity", 10), ("Disk and storage", 9),
            ("CPU performance", 8), ("RAM and memory", 8)]
    for i, (name, count) in enumerate(bars):
        y = 3.42 + i * 0.28
        text(s, M + 0.25, y - 0.02, 2.25, 0.22, name, 9, TEXT)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 3.18, y + 0.02, 2.55, 0.12,
              fill=PANEL2, radius=0.5)
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 3.18, y + 0.02,
              2.55 * count / 13, 0.12, fill=CYAN, radius=0.5)
        text(s, 5.85, y - 0.02, 0.5, 0.22, str(count), 8.5, MUTED,
             align=PP_ALIGN.RIGHT)

    panel(s, 7.1, 2.92, 5.53, 2.76)
    text(s, 7.35, 3.1, 4.9, 0.24, "FUZZY MATCHING", 8.5, AMBER, bold=True, spc=1.3)
    bullets(s, 7.35, 3.48, 5.0, 2.1, [
        "Weighted tokens: name 3 · topic 2 · detection 3 · cause 1 · solution 1.",
        "No exact match required — nearest playbooks are always returned.",
        "Score ≥ 0.35 is treated as exact; below that it is fuzzy.",
        "A fuzzy match forces the risk level to at least Tiger.",
    ], size=10.5, color=TEXT, bullet_color=AMBER, gap=9)

    rich(s, M, 5.9, CW, 0.4,
         [("Every entry:", CYAN, True),
          ("  detection · cause · fix · action · approval · verification. "
           "200 de-duplicated, allowlisted, explainable.", MUTED, False)],
         size=10.5)

    notes(s, "200 de-duplicated playbooks across 39 domains. Matching is weighted token "
             "overlap, so Sentinel always finds the nearest problems — and fuzzy matches "
             "raise risk instead of auto-executing.")


def slide_research(prs):
    s = new_slide(prs)
    header(s, "Research", "Patterns studied. Code written from scratch.")

    panel(s, M, 2.15, 7.1, 3.78)
    text(s, M + 0.26, 2.34, 6.0, 0.24, "PUBLIC REPOS STUDIED  ·  PATTERNS ONLY",
         8.5, CYAN, bold=True, spc=1.3)
    repos = [
        ("microsoft/AIOpsLab", "agent evaluation harness"),
        ("HolmesGPT", "evidence-grounded investigation"),
        ("Keep", "playbook and workflow model"),
        ("IRAS", "risk-tiered approvals"),
        ("responseiq", "incident response loop"),
        ("kuberca", "root-cause explanations"),
        ("aurora", "plain-language onboarding"),
        ("opensre", "verification-first remediation"),
    ]
    for i, (repo, pattern) in enumerate(repos):
        y = 2.72 + i * 0.38
        rich(s, M + 0.26, y, 6.55, 0.28,
             [(repo, CYAN, True), ("  ·  " + pattern, MUTED, False)], size=9.5)

    panel(s, 8.0, 2.15, 4.63, 3.78)
    text(s, 8.25, 2.34, 4.2, 0.24, "CASE STUDIES", 8.5, AMBER, bold=True, spc=1.3)
    cases = [("Cloudflare", "20 Jun 2024"), ("CrowdStrike", "19 Jul 2024"),
             ("Microsoft Azure", "30 Jul 2024"), ("Cloudflare R2", "6 Feb 2025"),
             ("Google Cloud", "12 Jun 2025")]
    for i, (name, date) in enumerate(cases):
        y = 2.72 + i * 0.34
        text(s, 8.25, y, 2.6, 0.26, name, 9.5, TEXT, bold=True)
        text(s, 10.9, y, 1.5, 0.26, date, 9, MUTED, align=PP_ALIGN.RIGHT)
    shape(s, MSO_SHAPE.RECTANGLE, 8.25, 4.52, 4.1, 0.012, fill=STROKE)
    text(s, 8.25, 4.68, 4.1, 0.24, "STANDARDS", 8.5, MUTED, bold=True, spc=1.3)
    text(s, 8.25, 4.96, 4.1, 0.3, "OWASP Top 10:2025", 11, TEXT, bold=True)
    text(s, 8.25, 5.28, 4.1, 0.4, "Least privilege · no secrets in logs · authorized targets only",
         8.5, MUTED)

    panel(s, M, 6.02, CW, 0.56, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 6.02, 0.07, 0.56, fill=CYAN)
    rich(s, M + 0.26, 6.02, 11.3, 0.56,
         [("Disclosure:", CYAN, True),
          ("  public repositories were studied for architecture patterns only — no code copied. "
           "Every line was written during the 24-hour build.", TEXT, False)],
         size=10, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "We studied public AIOps projects and real incidents for patterns, then wrote "
             "our own implementation. The disclosure is on the slide and in the README.")


def slide_security(prs):
    s = new_slide(prs)
    header(s, "Safety & security", "Autonomy with a short leash.")

    panel(s, M, 2.15, 5.85, 3.55)
    text(s, M + 0.26, 2.34, 5.2, 0.24, "GUARDRAILS", 8.5, CYAN, bold=True, spc=1.3)
    bullets(s, M + 0.26, 2.72, 5.3, 2.9, [
        "Executor rejects any action outside the allowlist.",
        "Risk can only rise — never fall — at any stage.",
        "Human approval for Tiger and above.",
        "Automatic rollback when verification fails.",
        "SHA-256 hash chain exposes edited history.",
        "God level = quarantine, never destruction.",
    ], size=10.5, color=TEXT, bullet_color=CYAN, gap=8)

    panel(s, 6.75, 2.15, 5.88, 3.55)
    text(s, 7.0, 2.34, 5.2, 0.24, "THREAT MODEL", 8.5, AMBER, bold=True, spc=1.3)
    threats = [
        ("Prompt injection", "can only raise risk"),
        ("Secret in a change", "God level, blocked"),
        ("Destructive action", "blocked / two approvers"),
        ("Edited audit history", "hash chain breaks"),
        ("Unauthorized target", "only enrolled servers"),
        ("Leaked API key", "env only, gitignored"),
    ]
    for i, (threat, control) in enumerate(threats):
        y = 2.74 + i * 0.42
        text(s, 7.0, y, 2.35, 0.26, threat, 10, TEXT, bold=True)
        text(s, 9.45, y, 2.95, 0.26, "→  " + control, 10, MUTED)

    panel(s, M, 5.92, CW, 0.56, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 5.92, 0.07, 0.56, fill=AMBER)
    rich(s, M + 0.26, 5.92, 11.3, 0.56,
         [("OWASP Top 10:2025", CYAN, True),
          ("  ·  least privilege  ·  no personal data stored  ·  authorized infrastructure only",
           TEXT, False)],
         size=10, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "Security is not an afterthought: allowlisted actions, monotonic risk, "
             "approval gates, rollback, tamper-evident audit and containment. "
             "Prompt injection can only make Sentinel more cautious.")


def slide_roadmap(prs):
    s = new_slide(prs)
    header(s, "Roadmap", "From prototype to a product.")

    phases = [
        ("NOW", "0–1 month", CYAN,
         ["HTTP / SSH onboarding", "Slack and Teams alerts", "Postgres persistence"],
         "Gate: eval stays 7/7"),
        ("NEXT", "1–3 months", AMBER,
         ["Multi-tenant + RBAC", "Playbook editor", "Cost and capacity dashboard"],
         "Gate: first 10 teams"),
        ("LATER", "3–6 months", PURPLE,
         ["On-prem appliance", "Playbook marketplace", "Compliance packs"],
         "Gate: enterprise-ready"),
    ]
    for i, (tag, period, accent, items, gate) in enumerate(phases):
        x = M + i * 4.05
        panel(s, x, 2.18, 3.83, 2.95)
        shape(s, MSO_SHAPE.RECTANGLE, x, 2.18, 3.83, 0.06, fill=accent)
        text(s, x + 0.26, 2.38, 1.0, 0.24, tag, 9, accent, bold=True, spc=1.4)
        text(s, x + 1.42, 2.38, 2.15, 0.24, period, 9, MUTED, align=PP_ALIGN.RIGHT)
        bullets(s, x + 0.26, 2.8, 3.3, 1.5, items, size=10.5, color=TEXT,
                bullet_color=accent, gap=9)
        shape(s, MSO_SHAPE.RECTANGLE, x + 0.26, 4.32, 3.3, 0.012, fill=STROKE)
        text(s, x + 0.26, 4.46, 3.3, 0.3, gate, 9.5, accent, bold=True)

    panel(s, M, 5.4, CW, 0.7, fill=PANEL2, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 5.4, 0.07, 0.7, fill=GREEN)
    rich(s, M + 0.26, 5.4, 11.3, 0.7,
         [("What we will measure:", GREEN, True),
          ("  MTTR  ·  change failure rate  ·  auto-recovery rate  ·  approval latency",
           TEXT, False)],
         size=11, anchor=MSO_ANCHOR.MIDDLE)

    text(s, M, 6.35, CW, 0.3,
         "Same loop, same safety model — more targets, more integrations, more teams.",
         10, MUTED, italic=True)

    notes(s, "Roadmap: onboard more targets and channels first, then multi-tenancy and "
             "RBAC, then an on-prem appliance and a playbook marketplace.")


def slide_inbox(prs):
    s = new_slide(prs)
    header(s, "Notifications", "Every incident arrives as a decision, not an alert.", 9)

    panel(s, M, 2.18, 7.35, 3.72)
    text(s, M + 0.24, 2.36, 4.0, 0.24, "OPERATOR INBOX", 8.5, CYAN, bold=True, spc=1.3)
    text(s, M + 5.35, 2.36, 1.7, 0.24, "RANKED", 8.5, MUTED, bold=True,
         align=PP_ALIGN.RIGHT, spc=1.2)

    rows = [
        ("GOD", RED, "Secret exposure attempt", "25 min",
         "Quarantined", "manual unlock only"),
        ("DEMON", ROSE, "Config change: workers = 0", "18 min",
         "Blocked by guard", "revert proposed"),
        ("TIGER", AMBER, "CPU runaway on demo-app", "2 min",
         "Awaiting approval", "restart · rollback ready"),
        ("WOLF", GREEN, "Disk usage back to normal", "12 min",
         "Auto-resolved", "verified · no action"),
    ]
    for i, (beast, accent, title, age, status, hint) in enumerate(rows):
        y = 2.66 + i * 0.79
        panel(s, M + 0.2, y, 6.95, 0.68, fill=PANEL2, line=STROKE, radius=0.12)
        shape(s, MSO_SHAPE.RECTANGLE, M + 0.2, y, 0.06, 0.68, fill=accent)
        text(s, M + 0.4, y, 0.85, 0.68, beast, 8.5, accent, bold=True,
             anchor=MSO_ANCHOR.MIDDLE, spc=0.8)
        text(s, M + 1.35, y + 0.09, 2.7, 0.26, title, 10.5, TEXT, bold=True)
        text(s, M + 1.35, y + 0.36, 2.7, 0.24, hint, 8.5, MUTED)
        text(s, M + 4.05, y, 0.95, 0.68, age, 8.5, MUTED,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, M + 5.05, y, 1.95, 0.68, status, 9, accent, bold=True,
             align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    panel(s, 8.25, 2.18, 4.38, 3.72)
    text(s, 8.5, 2.36, 3.9, 0.24, "EACH ONE CARRIES", 8.5, CYAN, bold=True, spc=1.3)
    items = [
        ("01", "What happened", "the evidence pack, E1…En"),
        ("02", "How to solve", "action + beast-level gate"),
        ("03", "How it was solved", "before / after verification"),
        ("04", "Pending patches", "ranked, never buried"),
    ]
    for i, (num, head, body) in enumerate(items):
        y = 2.72 + i * 0.72
        text(s, 8.5, y, 0.32, 0.24, num, 8.5, CYAN, bold=True, spc=0.8)
        text(s, 8.88, y - 0.02, 3.5, 0.26, head, 10.5, TEXT, bold=True)
        text(s, 8.88, y + 0.26, 3.5, 0.26, body, 9, MUTED)

    panel(s, M, 6.06, CW, 0.56, fill=PANEL, line=None)
    shape(s, MSO_SHAPE.RECTANGLE, M, 6.06, 0.07, 0.56, fill=RED)
    rich(s, M + 0.26, 6.06, 11.3, 0.56,
         [("Ordered by danger, not by clock  ", RED, True),
          ("—  the God-level item is always at the top, even if it arrived last.", TEXT, False)],
         size=10.5, anchor=MSO_ANCHOR.MIDDLE)

    notes(s, "The inbox is the product's face: every item says what happened, how to "
             "fix it, how it was fixed, and what is still pending — sorted by beast "
             "level so the most dangerous item is first.")


# ---------------------------------------------------------------- validation
def validate(path, prs):
    problems = []
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            problems.append(f"zip member corrupted: {bad}")
        slides = sorted(n for n in z.namelist()
                        if n.startswith("ppt/slides/slide") and n.endswith(".xml"))
        if len(slides) != TOTAL:
            problems.append(f"expected {TOTAL} slides, found {len(slides)}")
        for n in slides:
            try:
                root = etree.fromstring(z.read(n))
            except Exception as e:
                problems.append(f"{n}: invalid XML ({e})")
                continue
            if root.find(qn("p:transition")) is None:
                problems.append(f"{n}: missing transition")
            else:
                trans = root.find(qn("p:transition"))
                if trans.find("{%s}morph" % P159) is None:
                    problems.append(f"{n}: transition is not morph")

    # geometry: bounds + overlapping text boxes
    W_emu, H_emu = prs.slide_width, prs.slide_height
    tol = Inches(0.005)
    for idx, slide in enumerate(prs.slides, 1):
        texts = []
        for sh in slide.shapes:
            if sh.left is None:
                continue
            l, t, w, h = sh.left, sh.top, sh.width, sh.height
            if not sh.name.startswith("decor") and (
                    l < -tol or t < -tol or l + w > W_emu + tol or t + h > H_emu + tol):
                problems.append(f"slide {idx}: '{sh.name}' outside slide bounds")
            if sh.has_text_frame and sh.text_frame.text.strip():
                texts.append(sh)
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                a, b = texts[i], texts[j]
                ix = min(a.left + a.width, b.left + b.width) - max(a.left, b.left)
                iy = min(a.top + a.height, b.top + b.height) - max(a.top, b.top)
                if ix > Inches(0.01) and iy > Inches(0.01):
                    problems.append(
                        f"slide {idx}: text boxes overlap "
                        f"'{a.text_frame.text[:24]}' / '{b.text_frame.text[:24]}'")

    # text-fit heuristic using DejaVu (wider than Segoe UI => conservative)
    font_dir = Path("/tmp/pptxdeps/matplotlib/mpl-data/fonts/ttf")
    fonts = {
        False: str(font_dir / "DejaVuSans.ttf"),
        True: str(font_dir / "DejaVuSans-Bold.ttf"),
    }
    if not os.path.exists(fonts[False]):
        problems.append("validation font missing; text-fit check skipped")
        return problems

    for idx, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not sh.has_text_frame or not sh.text_frame.text.strip():
                continue
            avail_px = (sh.width / 914400) * 96
            max_px = (sh.height / 914400) * 96
            total = 0.0
            for p in sh.text_frame.paragraphs:
                runs = [r for r in p.runs if r.text]
                if not runs:
                    total += 12
                    continue
                size = max((r.font.size.pt if r.font.size else 12) for r in runs)
                bold = any(r.font.bold for r in runs)
                fnt = ImageFont.truetype(fonts[bool(bold)], int(round(size * 96 / 72)))
                words = "".join(r.text for r in runs).split()
                line = ""
                lines = 1
                for word in words:
                    trial = (line + " " + word).strip()
                    if fnt.getlength(trial) <= avail_px or not line:
                        line = trial
                    else:
                        lines += 1
                        line = word
                total += lines * size * 1.22 * 96 / 72
                if p.space_after is not None:
                    total += p.space_after.pt * 96 / 72
            if total > max_px * 1.04:
                problems.append(
                    f"slide {idx}: text may overflow '{sh.text_frame.text[:30]}' "
                    f"({total:.0f}px > {max_px:.0f}px)")
    return problems


def main():
    make_qr()
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    slide_title(prs)
    slide_problem(prs)
    slide_loop(prs)
    slide_demo(prs)
    slide_beasts(prs)
    slide_novelties(prs)
    slide_novelties2(prs)
    slide_knowledge(prs)
    slide_inbox(prs)
    slide_ai(prs)
    slide_research(prs)
    slide_cloud(prs)
    slide_security(prs)
    slide_impact(prs)
    slide_roadmap(prs)
    slide_close(prs)
    assert len(prs.slides) == TOTAL

    for slide in prs.slides:
        add_morph(slide)

    cp = prs.core_properties
    cp.title = "PROJECT SENTINEL — Autonomous AI Operations"
    cp.subject = "TRIVORA 2026 · Generative AI × Cloud · Team TRIV224"
    cp.author = "Team Spartans (TRIV224) — Subash Chandra Bose S B G, Muralibabu K, Priyadharshini S, Madhusri G"
    cp.keywords = "AIOps, self-healing, AI, cloud, risk, hackathon"
    cp.comments = f"{TOTAL}-slide pitch deck. Morph transitions enabled."

    prs.save(OUT)
    print(f"saved: {OUT}")

    problems = validate(OUT, Presentation(OUT))
    if problems:
        print("\nVALIDATION PROBLEMS:")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print(f"validation: OK — {TOTAL} slides, valid XML, morph transitions, no overlaps/overflow")


if __name__ == "__main__":
    main()
