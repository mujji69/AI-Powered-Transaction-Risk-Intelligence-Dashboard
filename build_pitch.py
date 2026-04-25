from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

out = r"C:\Users\Muzammil.khan\Downloads\FraudLensAI_Hackathon_Final.pptx"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

BG = RGBColor(12, 16, 30)
BG2 = RGBColor(20, 28, 48)
WHITE = RGBColor(245, 248, 255)
MUTED = RGBColor(180, 190, 210)
CYAN = RGBColor(56, 189, 248)
GREEN = RGBColor(74, 222, 128)
AMBER = RGBColor(251, 191, 36)
ROSE = RGBColor(251, 113, 133)
VIOLET = RGBColor(167, 139, 250)


def set_bg(slide, color=BG):
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
    rect.fill.solid()
    rect.fill.fore_color.rgb = color
    rect.line.fill.background()
    sp_tree = slide.shapes._spTree
    sp_tree.remove(rect._element)
    sp_tree.insert(2, rect._element)


def add_title(slide, title, subtitle=None):
    t = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.2), Inches(1.0)).text_frame
    t.clear()
    p = t.paragraphs[0]
    p.text = title
    p.font.size = Pt(38)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p.font.name = "Calibri"
    if subtitle:
        p2 = t.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(17)
        p2.font.color.rgb = MUTED
        p2.font.name = "Calibri"
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.25), Inches(3.2), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = CYAN
    line.line.fill.background()


def add_bullets(slide, items, left=0.8, top=1.6, w=6.2, h=4.8, size=22):
    tf = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(w), Inches(h)).text_frame
    tf.clear()
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item if i == 0 else ("• " + item)
        p.font.size = Pt(size)
        p.font.color.rgb = WHITE if i == 0 else MUTED
        p.font.name = "Calibri"
        p.space_after = Pt(12)


def add_kpi_card(slide, x, y, w, h, label, value, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = BG2
    shp.line.color.rgb = color
    shp.line.width = Pt(1.5)
    tf = shp.text_frame
    tf.clear()
    p1 = tf.paragraphs[0]
    p1.text = label
    p1.font.size = Pt(13)
    p1.font.color.rgb = MUTED
    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.size = Pt(26)
    p2.font.bold = True
    p2.font.color.rgb = color


slides = [
    ("FraudLens AI", "Smart Transaction Anomaly Detector for Banking Operations", [
        "AI-powered dashboard for real-time transaction risk intelligence",
        "Classifies each transaction as Normal, Suspicious, or Flagged",
        "Generates explainable plain-English alert reasons",
        "Team: Ashar Hassan, Amin Tahseen, Muzammil Asrar Khan, Muhammad Waqas, Yahya Younus",
    ]),
    ("Business Problem", "Manual monitoring cannot scale to banking transaction volumes", [
        "Operations teams cannot manually review millions of daily transactions",
        "Delayed anomaly identification increases fraud and SLA risk",
        "Current process creates high false-positive workload for analysts",
        "Need: real-time detection + explainability + actionable prioritization",
    ]),
    ("Solution Overview", "FraudLens AI: ingest, detect, explain, and prioritize", []),
    ("AI Detection Pipeline", "Three-layer enterprise-ready decision framework", []),
    ("System Architecture", "Modular backend with separated customer and admin operations", []),
    ("Live Demo Flow", "What judges will see in under 5 minutes", [
        "Step 1: Train model once from labeled admin dataset",
        "Step 2: Verify model status, version, and metrics endpoint",
        "Step 3: Upload unlabeled production-like transactions",
        "Step 4: Observe risk tiers, confidence, and explainable reasons",
        "Step 5: Filter by channel/status and inspect high-risk cases",
    ]),
    ("Business Impact", "Operational efficiency and risk reduction", []),
    ("Security & Compliance", "Lightweight governance controls implemented", []),
    ("Feasibility & Scalability", "Production path from prototype to enterprise", [
        "Current: FastAPI + modular services + persisted model artifacts",
        "Next: RBAC, database-backed audit store, model registry",
        "Scale path: streaming broker + horizontal workers + observability stack",
        "Design already separates training lifecycle from customer inference",
    ]),
    ("Team Collaboration", "Cross-functional execution in one-day sprint", []),
    ("Roadmap", "30-60-90 day enterprise hardening", []),
    ("Thank You", "FraudLens AI", [
        "Turning transaction noise into actionable risk intelligence",
        "Ready for live demo and Q&A",
    ]),
]

for i, (title, subtitle, bullets) in enumerate(slides):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s)
    add_title(s, title, subtitle)
    if bullets:
        add_bullets(s, bullets, w=10.8 if i in (5, 8) else 8.2, size=20 if i != 0 else 18)

    if i == 0:
        blob = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.2), Inches(1.8), Inches(3.5), Inches(4.8))
        blob.fill.solid(); blob.fill.fore_color.rgb = BG2; blob.line.color.rgb = CYAN
        blob.text_frame.text = "LIVE\nRISK\nMONITORING"
        for p in blob.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER; p.font.size = Pt(26); p.font.bold = True; p.font.color.rgb = WHITE

    if i == 2:
        steps = ["Transaction Feed\n(CSV/JSON)", "Hybrid Detection\n(Rules + ML)", "Risk Scoring\n0-100", "Explainable Alerts\nfor analysts"]
        for j, st in enumerate(steps):
            x = 0.9 + j * 3.1
            box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.1), Inches(2.6), Inches(1.6))
            box.fill.solid(); box.fill.fore_color.rgb = BG2; box.line.color.rgb = CYAN
            box.text_frame.text = st
            for p in box.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER; p.font.size = Pt(14); p.font.bold = True; p.font.color.rgb = WHITE

    if i == 3:
        cards = [
            ("1) Rule Engine", CYAN, "Deterministic fraud controls for known risky patterns"),
            ("2) Supervised ML", VIOLET, "RandomForest on labeled data (Normal/Suspicious/Flagged)"),
            ("3) LLM Explainability", GREEN, "Plain-English rationale and recommended next action"),
        ]
        for j, (t, c, d) in enumerate(cards):
            y = 1.8 + j * 1.7
            card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(y), Inches(11.8), Inches(1.35))
            card.fill.solid(); card.fill.fore_color.rgb = BG2; card.line.color.rgb = c
            tf = card.text_frame; tf.clear()
            p = tf.paragraphs[0]; p.text = t; p.font.size = Pt(20); p.font.bold = True; p.font.color.rgb = c
            p2 = tf.add_paragraph(); p2.text = d; p2.font.size = Pt(15); p2.font.color.rgb = MUTED

    if i == 4:
        nodes = [
            ("Customer Dashboard", 0.9, 2.1, CYAN),
            ("Inference APIs", 4.8, 2.1, GREEN),
            ("Detection Service", 8.7, 2.1, AMBER),
            ("Admin Console (/admin)", 0.9, 4.2, VIOLET),
            ("Training APIs", 4.8, 4.2, ROSE),
            ("Model Artifacts", 8.7, 4.2, CYAN),
        ]
        for t, x, y, c in nodes:
            b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(3.2), Inches(1.1))
            b.fill.solid(); b.fill.fore_color.rgb = BG2; b.line.color.rgb = c
            b.text_frame.text = t
            p = b.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; p.font.size = Pt(14); p.font.bold = True; p.font.color.rgb = WHITE

    if i == 6:
        add_kpi_card(s, 0.9, 1.9, 3.0, 1.6, "Analyst Triage Time", "-30%", GREEN)
        add_kpi_card(s, 4.2, 1.9, 3.0, 1.6, "Alert Prioritization", "Real-time", CYAN)
        add_kpi_card(s, 7.5, 1.9, 3.0, 1.6, "Explainability Coverage", "100%", VIOLET)
        add_bullets(s, [
            "Reduces investigation overhead by surfacing high-value alerts first",
            "Improves decision speed with confidence and reason transparency",
            "Supports governance through audit logs and model versioning",
        ], left=0.9, top=4.0, w=11.8, h=2.2, size=18)

    if i == 7:
        checks = [
            "Admin key protection for model training APIs",
            "Customer and admin workflows separated by endpoint",
            "Append-only audit log for training events",
            "Model artifact versioning and startup load verification",
            "No model retraining in customer inference path",
        ]
        for j, ch in enumerate(checks):
            row = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.8 + j * 1.0), Inches(11.8), Inches(0.75))
            row.fill.solid(); row.fill.fore_color.rgb = BG2; row.line.color.rgb = GREEN
            row.text_frame.text = "✓  " + ch
            row.text_frame.paragraphs[0].font.size = Pt(16)
            row.text_frame.paragraphs[0].font.color.rgb = WHITE

    if i == 9:
        team = [
            ("Ashar Hassan", "Lead, story and architecture"),
            ("Amin Tahseen", "Frontend integration and UX"),
            ("Muzammil Asrar Khan", "Backend, AI, model lifecycle"),
            ("Muhammad Waqas", "Frontend design system"),
            ("Yahya Younus", "UI and UX workflows"),
        ]
        for j, (n, r) in enumerate(team):
            y = 1.8 + j * 1.0
            card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(y), Inches(11.8), Inches(0.78))
            card.fill.solid(); card.fill.fore_color.rgb = BG2; card.line.color.rgb = CYAN
            tf = card.text_frame; tf.clear()
            p = tf.paragraphs[0]; p.text = n; p.font.bold = True; p.font.size = Pt(16); p.font.color.rgb = WHITE
            p2 = tf.add_paragraph(); p2.text = r; p2.font.size = Pt(13); p2.font.color.rgb = MUTED

    if i == 10:
        cols = [
            ("30 Days", ["Threshold calibration", "Confidence tuning", "Expanded labeled set"], CYAN),
            ("60 Days", ["RBAC and API auth", "DB-backed audit", "Model performance dashboard"], VIOLET),
            ("90 Days", ["Streaming ingestion", "Case management integration", "Drift automation"], GREEN),
        ]
        for j, (h, items, c) in enumerate(cols):
            x = 0.9 + j * 4.1
            box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.0), Inches(3.8), Inches(4.4))
            box.fill.solid(); box.fill.fore_color.rgb = BG2; box.line.color.rgb = c
            tf = box.text_frame; tf.clear()
            p = tf.paragraphs[0]; p.text = h; p.font.size = Pt(20); p.font.bold = True; p.font.color.rgb = c
            for it in items:
                pp = tf.add_paragraph(); pp.text = "• " + it; pp.font.size = Pt(14); pp.font.color.rgb = WHITE

    if i == 11:
        q = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5.75), Inches(4.6), Inches(1.8), Inches(1.8))
        q.fill.solid(); q.fill.fore_color.rgb = CYAN; q.line.fill.background()
        q.text_frame.text = "Q&A"
        p = q.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.font.size = Pt(30)
        p.font.bold = True
        p.font.color.rgb = BG

prs.save(out)
print(out)
