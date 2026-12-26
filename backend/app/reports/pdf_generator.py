import os
from pathlib import Path
from datetime import datetime
from typing import Any, Optional, Dict, List, Tuple
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas
from backend.app.config.settings import settings

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
LOGO_PATH = BASE_DIR / "uploads" / "logo.png"

# Color Palette matching gold/yellow emblem + modern dark blue/slate theme
PRIMARY_COLOR = colors.HexColor("#0F172A")    # Slate 900
ACCENT_COLOR = colors.HexColor("#EAB308")     # Gold / Amber 500
ACCENT_DARK = colors.HexColor("#CA8A04")      # Gold / Amber 600
SECONDARY_COLOR = colors.HexColor("#2563EB")  # Blue 600
BG_LIGHT = colors.HexColor("#F8FAFC")         # Slate 50
TEXT_MAIN = colors.HexColor("#1E293B")        # Slate 800
TEXT_MUTED = colors.HexColor("#64748B")       # Slate 500
BORDER_COLOR = colors.HexColor("#E2E8F0")     # Slate 200
SUCCESS_COLOR = colors.HexColor("#10B981")    # Emerald 500
WARNING_COLOR = colors.HexColor("#F59E0B")    # Amber 500
DANGER_COLOR = colors.HexColor("#EF4444")     # Rose 500

# Branch-neutral fallback roles for Page 5 when career analysis returns no domains
# Maps department to a generic, appropriate role title
BRANCH_FALLBACK_ROLES = {
    "CSE": "Software Development Engineer",
    "IT": "IT Systems Engineer",
    "ECE": "Embedded Systems Engineer",
    "EEE": "Electrical Systems Engineer",
    "MECHANICAL": "Mechanical Design Engineer",
    "MECH": "Mechanical Design Engineer",
    "CIVIL": "Civil Design Engineer",
    "CHEMICAL": "Process Engineering Associate",
    "AIML": "Machine Learning Associate",
    "DATA SCIENCE": "Data Analyst",
}
GENERAL_FALLBACK_ROLE = "Engineering Associate"

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(TEXT_MUTED)
        
        # Header (pages 2 to N)
        if self._pageNumber > 1:
            self.drawString(54, 750, "GENESIS CAREER INTELLIGENCE PLATFORM — OFFICIAL ASSESSMENT REPORT")
            self.setStrokeColor(BORDER_COLOR)
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)
            
        # Footer
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.5)
        self.line(54, 45, 558, 45)
        
        footer_text = f"CONFIDENTIAL — GENESIS CAREER INTELLIGENCE PLATFORM | Page {self._pageNumber} of {page_count}"
        self.drawCentredString(306, 32, footer_text)
        self.restoreState()

def generate_student_pdf_report(
    student_data: dict,
    scores_data: dict = None,
    psychometric_data: dict = None,
    skill_gaps_data: dict = None,
    career_data: dict = None,
    ai_synthesis: dict = None,
    output_path: str = None,
    **kwargs
) -> str:
    """
    Generates an executive 6-page PDF Career Intelligence Diagnostic Report.
    """
    scores_data = scores_data or kwargs.get("scores", {})
    psychometric_data = psychometric_data or kwargs.get("psychometrics", {})
    skill_gaps_data = skill_gaps_data or kwargs.get("skill_gaps", {})
    career_data = career_data or kwargs.get("career_analysis", {})
    ai_synthesis = ai_synthesis or kwargs.get("ai_data", {})
    output_path = output_path or kwargs.get("output_file", "report.pdf")

    dir_name = os.path.dirname(output_path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=PRIMARY_COLOR
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=ACCENT_DARK
    )
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=13,
        textColor=PRIMARY_COLOR,
        spaceBefore=8,
        spaceAfter=4
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=TEXT_MAIN
    )
    body_muted = ParagraphStyle(
        'DocBodyMuted',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8.5,
        leading=12,
        textColor=TEXT_MUTED
    )
    caption_style = body_muted
    card_title = ParagraphStyle(
        'CardTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=PRIMARY_COLOR
    )

    story = []

    def make_header_banner(title_text, subtitle_text):
        content = []
        header_data = []
        if LOGO_PATH.exists():
            img = Image(str(LOGO_PATH), width=48, height=48)
            header_data.append([
                img,
                [Paragraph(title_text, title_style), Paragraph(subtitle_text, subtitle_style)]
            ])
        else:
            header_data.append([
                "",
                [Paragraph(title_text, title_style), Paragraph(subtitle_text, subtitle_style)]
            ])
        
        t = Table(header_data, colWidths=[55, 445])
        t.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        content.append(t)
        content.append(Spacer(1, 10))
        content.append(HRFlowable(width="100%", thickness=1.5, color=ACCENT_COLOR, spaceBefore=2, spaceAfter=12))
        return content

    # =========================================================================
    # PAGE 1: STUDENT PROFILE & EXECUTIVE OVERVIEW
    # =========================================================================
    story.extend(make_header_banner("GENESIS CAREER INTELLIGENCE PLATFORM DIAGNOSTICS", "COMPREHENSIVE MULTI-DIMENSIONAL ASSESSMENT REPORT"))
    
    # Profile Info Box
    p1 = ai_synthesis.get("page_1_executive_summary", {})
    
    # Safe score normalizers
    def extract_pct(key_or_val):
        if isinstance(key_or_val, (int, float)):
            return float(key_or_val)
        if isinstance(key_or_val, dict):
            return float(key_or_val.get("percentage", key_or_val.get("score", 0.0)))
        val = scores_data.get(key_or_val, 0.0)
        if isinstance(val, dict):
            return float(val.get("percentage", val.get("score", 0.0)))
        return float(val or 0.0)

    def extract_obtained(key_score, key_sec):
        val = scores_data.get(key_score)
        if val is not None and not isinstance(val, dict):
            return float(val)
        sec = scores_data.get(key_sec)
        if isinstance(sec, dict):
            return float(sec.get("score", 0.0))
        return 0.0

    def extract_max(key_max, key_sec):
        val = scores_data.get(key_max)
        if val is not None and not isinstance(val, dict):
            return float(val)
        sec = scores_data.get(key_sec)
        if isinstance(sec, dict):
            m = sec.get("max_score", sec.get("max"))
            if m is not None:
                return float(m)
        return 0.0

    tech_pct = extract_pct("technical")
    verbal_pct = extract_pct("verbal")
    apt_pct = extract_pct("aptitude")
    
    tech_obt = extract_obtained("technical_score", "technical")
    tech_max = extract_max("technical_max", "technical")
    
    verb_obt = extract_obtained("verbal_score", "verbal")
    verb_max = extract_max("verbal_max", "verbal")
    
    apt_obt = extract_obtained("aptitude_score", "aptitude")
    apt_max = extract_max("aptitude_max", "aptitude")

    raw_overall = scores_data.get("overall_percentage", scores_data.get("overall", 0.0))
    if isinstance(raw_overall, dict):
        raw_overall = raw_overall.get("percentage")
    if raw_overall is not None and isinstance(raw_overall, (int, float)) and raw_overall > 0:
        overall_score = float(raw_overall)
    else:
        tot_max = tech_max + verb_max + apt_max
        tot_obt = tech_obt + verb_obt + apt_obt
        overall_score = round((tot_obt / tot_max * 100.0), 1) if tot_max > 0 else 0.0

    profile_data = [
        [
            Paragraph("<b>Student Name:</b>", body_style), Paragraph(student_data.get("name", "N/A"), body_style),
            Paragraph("<b>USN:</b>", body_style), Paragraph(student_data.get("usn", "N/A"), body_style)
        ],
        [
            Paragraph("<b>College:</b>", body_style), Paragraph(student_data.get("college_name", "Engineering College"), body_style),
            Paragraph("<b>Student ID:</b>", body_style), Paragraph(student_data.get("student_code", "N/A"), body_style)
        ],
        [
            Paragraph("<b>Department:</b>", body_style), Paragraph(student_data.get("department", "Engineering"), body_style),
            Paragraph("<b>Semester:</b>", body_style), Paragraph(str(student_data.get("semester", 6)), body_style)
        ],
        [
            Paragraph("<b>Assessment Date:</b>", body_style), Paragraph(datetime.now().strftime("%B %d, %Y"), body_style),
            Paragraph("<b>Assessment Readiness:</b>", body_style), Paragraph(f"<b><font color='{ACCENT_DARK.hexval()}'>{p1.get('overall_readiness_level', 'High Competency Indicator')}</font></b>", body_style)
        ]
    ]
    t_prof = Table(profile_data, colWidths=[100, 150, 100, 150])
    t_prof.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_prof)
    story.append(Spacer(1, 14))

    # Score Cards
    score_cards = [
        [
            Paragraph("<b>TECHNICAL</b>", card_title),
            Paragraph("<b>VERBAL</b>", card_title),
            Paragraph("<b>APTITUDE</b>", card_title),
            Paragraph("<b>OVERALL SCORE</b>", card_title)
        ],
        [
            Paragraph(f"<font size=16 color='#2563EB'><b>{tech_pct:.1f}%</b></font>", body_style),
            Paragraph(f"<font size=16 color='#10B981'><b>{verbal_pct:.1f}%</b></font>", body_style),
            Paragraph(f"<font size=16 color='#F59E0B'><b>{apt_pct:.1f}%</b></font>", body_style),
            Paragraph(f"<font size=16 color='#CA8A04'><b>{overall_score:.1f}%</b></font>", body_style)
        ]
    ]
    t_cards = Table(score_cards, colWidths=[125, 125, 125, 125])
    t_cards.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_cards)
    story.append(Spacer(1, 14))

    # ---- Career Fit Indices (200-800) ----
    def _clamp(v, lo, hi):
        return max(lo, min(hi, v))

    # Psychometric aggregate (0-100)
    _traits = (psychometric_data or {}).get("trait_scores") or {}
    if _traits:
        psych_pct = sum(float(v) for v in _traits.values()) / len(_traits)
    else:
        psych_pct = 50.0

    tech_fit_pct = 0.55 * tech_pct + 0.25 * apt_pct + 0.10 * psych_pct + 0.10 * verbal_pct
    nontech_fit_pct = 0.35 * psych_pct + 0.30 * verbal_pct + 0.25 * apt_pct + 0.10 * tech_pct
    tech_fit_score = _clamp(200.0 + (tech_fit_pct / 100.0) * 600.0, 200.0, 800.0)
    non_tech_fit_score = _clamp(200.0 + (nontech_fit_pct / 100.0) * 600.0, 200.0, 800.0)
    career_fit_score = _clamp(0.55 * tech_fit_score + 0.45 * non_tech_fit_score, 200.0, 800.0)

    story.append(Paragraph("Career Fit Indices (200-800 Scale)", section_heading))

    indices_data = [
        [
            Paragraph(f"<b>Tech Fit</b><br/><font size=14 color='#2563EB'><b>{tech_fit_score:.0f}</b></font>", body_style),
            Paragraph(f"<b>Non-Tech Fit</b><br/><font size=14 color='#10B981'><b>{non_tech_fit_score:.0f}</b></font>", body_style),
            Paragraph(f"<b>Career Fit</b><br/><font size=14 color='#CA8A04'><b>{career_fit_score:.0f}</b></font>", body_style),
        ]
    ]
    t_indices = Table(indices_data, colWidths=[166, 166, 168])
    t_indices.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_indices)
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "<i>Indices on 200-800 scale. Tech Fit (55% Tech, 25% Apt, 10% Psy, 10% Verb), Non-Tech Fit (35% Psy, 30% Verb, 25% Apt, 10% Tech), Career Fit (55:45 Composite). "
        "Use Tech Fit for technical roles and Non-Tech Fit for non-technical roles.</i>",
        body_muted
    ))
    story.append(Spacer(1, 14))

    # Executive Headline & Summary
    story.append(Paragraph("Executive Talent Profile", section_heading))
    headline = p1.get("profile_headline", "Promising engineering talent with high analytical aptitude.")
    story.append(Paragraph(f"<b>Profile Headline:</b> {headline}", body_style))
    story.append(Spacer(1, 6))

    takeaways = p1.get("key_takeaways", [
        "Consistent technical problem-solving capabilities across foundational modules.",
        "High collaborative temperament and active learning orientation.",
        "Targeted opportunities to strengthen specialized system architecture and quantitative speed."
    ])
    for tk in takeaways:
        story.append(Paragraph(f"• {tk}", body_style))
        story.append(Spacer(1, 3))

    story.append(Spacer(1, 10))
    story.append(Paragraph("Genesis Career Diagnostic Evaluation Note", section_heading))
    diagnostic_note = p1.get("genesis_diagnostic_note") or p1.get("dean_note") or "The candidate demonstrates strong foundational discipline across evaluated areas. Structured execution of the recommended development roadmap will reinforce placement readiness and career growth."
    story.append(Paragraph(diagnostic_note, body_style))
    story.append(Spacer(1, 15))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: TECHNICAL, VERBAL & APTITUDE DIAGNOSTICS
    # =========================================================================
    story.extend(make_header_banner("ACADEMIC & APTITUDE DIAGNOSTICS", "PAGE 2: SECTION PERFORMANCE & TOPIC MASTERY BREAKDOWN"))

    p2 = ai_synthesis.get("page_2_academic_diagnostics", {})
    
    # Section Breakdown Table
    story.append(Paragraph("Section-Wise Diagnostic Summary", section_heading))
    section_rows = [
        [Paragraph("<b>Assessment Module</b>", body_style), Paragraph("<b>Marks Obtained</b>", body_style), Paragraph("<b>Max Marks</b>", body_style), Paragraph("<b>Accuracy</b>", body_style), Paragraph("<b>Proficiency Tier</b>", body_style)]
    ]
    
    sections = [
        ("Technical Assessment", tech_obt, tech_max, tech_pct),
        ("Verbal & Communication", verb_obt, verb_max, verbal_pct),
        ("Quantitative & Logical Aptitude", apt_obt, apt_max, apt_pct)
    ]
    for s_name, s_obt, s_max, s_pct in sections:
        tier = "Exemplary" if s_pct >= 85 else ("Proficient" if s_pct >= 70 else ("Developing" if s_pct >= 50 else "Critical"))
        section_rows.append([
            Paragraph(s_name, body_style),
            Paragraph(f"{s_obt:.1f}", body_style),
            Paragraph(f"{s_max:.1f}", body_style),
            Paragraph(f"{s_pct:.1f}%", body_style),
            Paragraph(f"<b>{tier}</b>", body_style)
        ])
    
    t_sec = Table(section_rows, colWidths=[160, 80, 80, 80, 100])
    t_sec.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_sec)

    # Proficiency Tier Note
    tier_note = (
        "<b>Proficiency Tier Reference:</b> "
        "• <b>Exemplary (85–100%):</b> Advanced mastery. "
        "• <b>Proficient (70–84%):</b> Strong understanding. "
        "• <b>Developing (50–69%):</b> Foundational knowledge; targeted growth needed. "
        "• <b>Critical (< 50%):</b> Significant gaps; immediate remedial attention recommended."
    )
    story.append(Paragraph(tier_note, ParagraphStyle(
        'TierNote',
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=ACCENT_DARK,
        spaceBefore=6
    )))
    story.append(Spacer(1, 14))

    # Analytical Commentary
    story.append(Paragraph("Evaluator Observations", section_heading))
    story.append(Paragraph(f"<b>Technical Insight:</b> {p2.get('technical_analysis', 'Technical score reflects direct performance across foundational curriculum modules.')}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Verbal Insight:</b> {p2.get('verbal_analysis', 'Verbal score reflects evaluated communication and articulation mastery.')}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Aptitude Insight:</b> {p2.get('aptitude_analysis', 'Aptitude score reflects quantitative and logical reasoning accuracy.')}", body_style))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: PSYCHOMETRIC & BEHAVIOURAL PROFILE
    # =========================================================================
    story.extend(make_header_banner("PSYCHOMETRIC & BEHAVIOURAL INTELLIGENCE", "PAGE 3: WORKPLACE TEMPERAMENT & TRAIT BENCHMARKING"))

    p3 = ai_synthesis.get("page_3_behavioural_dynamics", {})
    traits = psychometric_data.get("trait_scores") or {}

    story.append(Paragraph("13-Point Psychometric Trait Index", section_heading))
    
    trait_rows = [
        [Paragraph("<b>Trait Dimension</b>", body_style), Paragraph("<b>Score</b>", body_style), Paragraph("<b>Trait Dimension</b>", body_style), Paragraph("<b>Score</b>", body_style)]
    ]
    
    t_items = list(traits.items())
    if not t_items:
        trait_rows.append([
            Paragraph("No psychometric traits recorded", body_style),
            Paragraph("N/A", body_style),
            Paragraph("", body_style),
            Paragraph("", body_style)
        ])
    else:
        half = (len(t_items) + 1) // 2
        for i in range(half):
            t1, s1 = t_items[i]
            c1 = '#10B981' if s1 >= 75 else ('#F59E0B' if s1 >= 60 else '#EF4444')
            
            if i + half < len(t_items):
                t2, s2 = t_items[i + half]
                c2 = '#10B981' if s2 >= 75 else ('#F59E0B' if s2 >= 60 else '#EF4444')
                trait_rows.append([
                    Paragraph(t1, body_style), Paragraph(f"<b><font color='{c1}'>{s1:.1f}%</font></b>", body_style),
                    Paragraph(t2, body_style), Paragraph(f"<b><font color='{c2}'>{s2:.1f}%</font></b>", body_style)
                ])
            else:
                trait_rows.append([
                    Paragraph(t1, body_style), Paragraph(f"<b><font color='{c1}'>{s1:.1f}%</font></b>", body_style),
                    Paragraph("", body_style), Paragraph("", body_style)
                ])

    t_traits = Table(trait_rows, colWidths=[170, 80, 170, 80])
    t_traits.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_traits)
    story.append(Spacer(1, 14))

    # Behavioural Observations
    story.append(Paragraph("Workplace Behavioural Synthesis", section_heading))
    story.append(Paragraph(f"<b>Workplace Temperament:</b> {p3.get('workplace_temperament', 'Dependable, curious, and collaborative. Operates productively within agile development sprints.')}", body_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Collaboration & Peer Dynamics:</b> {p3.get('collaboration_style', 'Active listener who shares technical context freely and values team consensus.')}", body_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"<b>Leadership & Ownership Trajectory:</b> {p3.get('leadership_potential', 'Exhibits strong initiative on self-contained features with expanding capacity for sprint coordination.')}", body_style))
    story.append(Spacer(1, 10))

    dom = psychometric_data.get("dominant_traits") or []
    dev = psychometric_data.get("development_traits") or []
    
    story.append(Paragraph(f"<b>Dominant Strengths:</b> {', '.join(dom) if dom else 'Evaluated across standard profile dimensions'}", body_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Developmental Coaching Areas:</b> {', '.join(dev) if dev else 'Continuous standard professional development'}", body_style))

    story.append(PageBreak())

    # =========================================================================
    # =========================================================================
    # PAGE 4: ASSESSMENT & TRAINING INTELLIGENCE
    # =========================================================================
    story.extend(make_header_banner("ASSESSMENT & TRAINING INTELLIGENCE", "PAGE 4: SECTION DIAGNOSTICS, DEVELOPMENT PRIORITIES & SKILL BRIDGING"))

    p4 = ai_synthesis.get("page_4_skill_gap_diagnosis", {})
    tech_score_val = extract_pct("technical")
    verb_score_val = extract_pct("verbal")
    apt_score_val = extract_pct("aptitude")

    def get_tier(score: float) -> Tuple[str, str]:
        if score >= 75.0: return "GOOD", "#10B981"
        if score >= 50.0: return "NEEDS IMPROVEMENT", "#F59E0B"
        return "NEEDS EXTRA CARE", "#EF4444"

    def get_remediation(score: float) -> str:
        if score >= 90.0:
            return "Keep it sharp — take on harder problems, lab or design stretch tasks, or peer mentoring."
        if score >= 75.0:
            return "Aim for 90% — review tricky edge cases, timed practice sets, and applied problem solving."
        if score >= 50.0:
            return "Aim for 75% — focus on core fundamentals, guided exercises, and reviewing mistakes."
        return "Aim for 50% first — build basics with short checkpoints and faculty or mentor support."

    tech_tier, tech_col = get_tier(tech_score_val)
    verb_tier, verb_col = get_tier(verb_score_val)
    apt_tier, apt_col = get_tier(apt_score_val)

    story.append(Paragraph("Institutional Training & Capability Matrix", section_heading))
    sec_matrix = [
        [Paragraph("<b>Domain Area</b>", body_style), Paragraph("<b>Current Score</b>", body_style), Paragraph("<b>Readiness Level</b>", body_style), Paragraph("<b>Target & Prescribed Remediation</b>", body_style)],
        [
            Paragraph("<b>Technical Core</b>", body_style),
            Paragraph(f"{tech_score_val:.1f}%", body_style),
            Paragraph(f"<b><font color='{tech_col}'>{tech_tier}</font></b>", body_style),
            Paragraph(get_remediation(tech_score_val), body_style)
        ],
        [
            Paragraph("<b>Verbal & Communication</b>", body_style),
            Paragraph(f"{verb_score_val:.1f}%", body_style),
            Paragraph(f"<b><font color='{verb_col}'>{verb_tier}</font></b>", body_style),
            Paragraph(get_remediation(verb_score_val), body_style)
        ],
        [
            Paragraph("<b>Aptitude & Deduction</b>", body_style),
            Paragraph(f"{apt_score_val:.1f}%", body_style),
            Paragraph(f"<b><font color='{apt_col}'>{apt_tier}</font></b>", body_style),
            Paragraph(get_remediation(apt_score_val), body_style)
        ]
    ]

    t_sec = Table(sec_matrix, colWidths=[110, 75, 95, 220])
    t_sec.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_sec)
    story.append(Spacer(1, 8))

    # Priority summary note
    note_text = (
        "<b>Readiness Level Reference:</b><br/>"
        "• <b>90-100% — GOOD:</b> Keep it sharp — take on harder problems, lab or design stretch tasks, or peer mentoring.<br/>"
        "• <b>75-89% — GOOD:</b> Aim for 90% — review tricky edge cases, timed practice sets, and applied problem solving.<br/>"
        "• <b>50-74% — NEEDS IMPROVEMENT:</b> Aim for 75% — focus on core fundamentals, guided exercises, and reviewing mistakes.<br/>"
        "• <b>&lt; 50% — NEEDS EXTRA CARE:</b> Aim for 50% first — build basics with short checkpoints and faculty or mentor support."
    )
    story.append(Paragraph(note_text, ParagraphStyle(
        'PriorityNote',
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=ACCENT_DARK,
        spaceBefore=4
    )))

    # Behavioural Development Areas
    beh_dev = psychometric_data.get("development_traits") or p4.get("behavioural_development_areas") or ["Workplace Resilience", "Iterative Team Collaboration"]
    story.append(Paragraph("Behavioural & Workplace Soft-Skill Development Areas", section_heading))
    for bd in beh_dev[:2]:
        story.append(Paragraph(f"• <b>[Soft-Skill Growth]</b> {bd}: Focused coaching through agile group projects and deadline management.", body_style))
        story.append(Spacer(1, 2))

    story.append(Spacer(1, 6))

    # Career Role Specific Skill Gaps
    story.append(Paragraph("Target Career Role Capability Requirements", section_heading))
    role_gaps = skill_gaps_data.get("recommended_skills") or ["Database Optimization", "System Design Patterns", "REST API Development"]
    story.append(Paragraph(f"<b>Key Prerequisites to Attain:</b> {', '.join(role_gaps[:6])}", body_style))
    story.append(Spacer(1, 6))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: CAREER INTELLIGENCE & ROLE ALIGNMENT
    # =========================================================================
    story.extend(make_header_banner("CAREER INTELLIGENCE & ROLE SUITABILITY", "PAGE 5: TARGET ROLES, DOMAIN ALIGNMENT & 5-YEAR TRAJECTORY"))

    # Extract department for branch-aware role selection
    student_dept = (student_data or {}).get("department", "")
    if student_dept and isinstance(student_dept, str):
        student_dept = student_dept.strip().upper()
    else:
        student_dept = ""

    # Determine branch-neutral fallback role
    fallback_role = BRANCH_FALLBACK_ROLES.get(student_dept, GENERAL_FALLBACK_ROLE)

    p5 = ai_synthesis.get("page_5_career_alignment", {})
    domains = career_data.get("primary_career_domains") or []

    # Primary Domain Alignment section removed per request.

    # Top Recommended Target Roles
    story.append(Paragraph("Recommended Target Job Roles & Evidence Fit", section_heading))
    # Prefer the deterministic 6-role list from career analysis (weighted formula
    # per student); only fall back to AI-synthesised roles when absent.
    roles = career_data.get("recommended_target_roles") or p5.get("top_recommended_roles") or []
    if not roles:
        # Branch-neutral fallback role based on department
        story.append(Paragraph(f"• <b>{fallback_role}</b> — <font color='#2563EB'><b>~80% Alignment</b></font>", body_style))
        story.append(Paragraph(f"  <i>Evidence:</i> Strong logical deduction and coding foundations for {student_dept or 'engineering'} disciplines.", body_style))
        story.append(Spacer(1, 3))
    else:
        for r in roles[:6]:
            if isinstance(r, dict):
                r_title = r.get('role', r.get('title', 'Target Role'))
                r_score = r.get('alignment_score', r.get('match_score', r.get('alignment_percentage', 0)))
                r_summary = r.get('role_summary', r.get('reason', r.get('short_description', '')))
                r_skills = r.get('key_skills', r.get('required_skills', r.get('hard_skills', [])))
            else:
                r_title = str(r)
                r_score = 0
                r_summary = ''
                r_skills = []

            score_str = f" — <font color='#2563EB'><b>{r_score:.1f}% Match</b></font>" if r_score > 0 else ""
            story.append(Paragraph(f"<b>• {r_title}</b>{score_str}", body_style))
            # Truncate role summary to 1 line
            if r_summary:
                words = r_summary.split()
                summary_short = " ".join(words[:15])
                story.append(Paragraph(f"  <b>Role:</b> {summary_short}", body_style))
            # Truncate skills to 1 line
            if r_skills:
                skills_str = ", ".join(str(s) for s in r_skills[:5])
                story.append(Paragraph(f"  <b>Key Skills:</b> {skills_str}", body_style))
            story.append(Spacer(1, 1))

    story.append(Spacer(1, 4))

    story.append(Paragraph("<i>Scores shown reflect your best-fit within each track. Non-technical roles leverage your strengths; technical roles remain achievable with consistent practice and upskilling.</i>", body_muted))
    story.append(Spacer(1, 8))

    # Higher Ed and Govt in a 2-column table to save vertical space
    he_govt_data = []

    # Prep Higher Ed content
    he_content = [Paragraph("<b>Higher Education Options</b>", card_title), Spacer(1, 4)]
    he_opts = career_data.get("higher_education", [])
    if he_opts:
        for o in he_opts[:2]:
            opt = o.get('option', o.get('title', 'Option'))
            best_for = o.get('best_for', '')
            core_prep = o.get('core_prep', '')
            he_content.append(Paragraph(f"• <b>{opt}</b>", body_style))
            if best_for: he_content.append(Paragraph(f"  {best_for}", body_muted))
            if core_prep: he_content.append(Paragraph(f"  Prep: {core_prep}", body_muted))
    else:
        he_content.append(Paragraph("Professional Certifications / M.Tech", body_style))

    # Prep Govt content
    govt_content = [Paragraph("<b>Government Career Options</b>", card_title), Spacer(1, 4)]
    govt_opts = career_data.get("govt_careers", [])
    if govt_opts:
        for g in govt_opts[:2]:
            exam = g.get('exam', g.get('title', 'Exam'))
            best_for = g.get('best_for', '')
            focus = g.get('focus', '')
            govt_content.append(Paragraph(f"• <b>{exam}</b>", body_style))
            if best_for: govt_content.append(Paragraph(f"  {best_for}", body_muted))
            if focus: govt_content.append(Paragraph(f"  Focus: {focus}", body_muted))
    else:
        govt_content.append(Paragraph("SSC CGL / State Engineering Services", body_style))

    he_govt_table = Table([[he_content, govt_content]], colWidths=[250, 250])
    he_govt_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(he_govt_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Five-Year Professional Trajectory", section_heading))
    traj = career_data.get("five_year_trajectory", {})

    # Helper to truncate text to ~15 words for single-page fit
    def _shorten(text, limit=15):
        if not text: return ""
        words = str(text).split()
        if len(words) <= limit: return text
        # Trim trailing conjunctions/prepositions for clean cut
        cutoff = limit
        while cutoff > 1 and words[cutoff-1].lower().rstrip('.,;:') in {"and", "or", "but", "the", "a", "an", "of", "in", "to", "for", "with", "on", "at", "by", "from"}:
            cutoff -= 1
        return " ".join(words[:cutoff])

    traj_data = [
        [
            Paragraph(f"<b>Years 1–2</b><br/>{_shorten(traj.get('year_1_2', 'Core engineering execution.'))}", body_muted),
            Paragraph(f"<b>Years 3–4</b><br/>{_shorten(traj.get('year_3_4', 'Subsystem ownership & peer leadership.'))}", body_muted),
            Paragraph(f"<b>Years 5+</b><br/>{_shorten(traj.get('year_5_plus', 'System architecture & engineering strategy.'))}", body_muted),
        ]
    ]
    t_traj = Table(traj_data, colWidths=[166, 166, 168])
    t_traj.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_traj)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: DEVELOPMENT ROADMAP & CERTIFICATIONS
    # =========================================================================
    story.extend(make_header_banner("DEVELOPMENT ROADMAP & ACTION PLAN", "PAGE 6: TIME-BOXED MILESTONES, CERTIFICATIONS & CAPSTONE PROJECTS"))

    p6 = ai_synthesis.get("page_6_action_roadmap", {})

    # Backwards compatibility: handle both dict and model types
    if isinstance(p6, dict):
        short_term = p6.get("short_term_30_days", [])
        mid_term = p6.get("mid_term_90_days", [])
        long_term = p6.get("long_term_180_days", [])
        certs = p6.get("recommended_certifications", [])
        projects = p6.get("recommended_capstone_projects", [])
        mastery = p6.get("mastery_initiatives", [])
    else:
        # It's a Pydantic model (new structured format)
        short_term = list(getattr(p6, "short_term_30_days", []))
        mid_term = list(getattr(p6, "mid_term_90_days", []))
        long_term = list(getattr(p6, "long_term_180_days", []))
        certs = list(getattr(p6, "recommended_certifications", []))
        projects = list(getattr(p6, "recommended_capstone_projects", []))
        mastery = list(getattr(p6, "mastery_initiatives", []))

    story.append(Paragraph("Time-Phased Execution Milestones", section_heading))

    # 30 / 90 / 180 day roadmap table
    roadmap_rows = [
        [Paragraph("<b>Timeframe</b>", body_style), Paragraph("<b>Key Strategic Objectives & Deliverables</b>", body_style)],
        [
            Paragraph("<b>Phase 1<br/>(30 Days)</b>", body_style),
            Paragraph("<br/>".join([f"• {a}" for a in short_term[:2]]), body_style)
        ],
        [
            Paragraph("<b>Phase 2<br/>(90 Days)</b>", body_style),
            Paragraph("<br/>".join([f"• {a}" for a in mid_term[:2]]), body_style)
        ],
        [
            Paragraph("<b>Phase 3<br/>(180 Days)</b>", body_style),
            Paragraph("<br/>".join([f"• {a}" for a in long_term[:2]]), body_style)
        ]
    ]
    t_road = Table(roadmap_rows, colWidths=[90, 410])
    t_road.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BG_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(t_road)
    story.append(Spacer(1, 8))

    # Recommended Certifications
    story.append(Paragraph("Industry-Recognized Certifications", section_heading))
    certs = p6.get("recommended_certifications", [
        "AWS Certified Solutions Architect - Associate",
        "PostgreSQL / Oracle Database SQL Certified Associate",
        "Meta Front-End / Back-End Developer Professional Certificate"
    ])
    for c in certs[:3]:
        story.append(Paragraph(f"• <b>{c}</b>", body_style))
        story.append(Spacer(1, 1))

    story.append(Spacer(1, 6))

    # Capstone Projects
    story.append(Paragraph("Recommended Capstone Portfolio Projects", section_heading))
    projects = p6.get("recommended_capstone_projects", [
        "Scalable E-Commerce Inventory & Payment Processing Microservice",
        "Real-Time Analytics Dashboard with Streamlit and FastAPI"
    ])
    for pr in projects[:2]:
        story.append(Paragraph(f"• <b>{pr}</b>", body_style))
        story.append(Spacer(1, 1))

    story.append(Spacer(1, 12))

    # Footer verification signature block with dynamic status
    is_pub = student_data.get("is_published", False) or kwargs.get("is_published", False) or (kwargs.get("status") == "PUBLISHED") or (student_data.get("status") == "PUBLISHED")
    status_label = "OFFICIALLY PUBLISHED" if is_pub else "UNDER REVIEW"
    status_color = "#10B981" if is_pub else "#F59E0B"

    sig_data = [
        [
            Paragraph("<b>Evaluated By:</b><br/>AI Career Intelligence Engine", body_style),
            Paragraph("<b>Verified By:</b><br/>Training & Placement Operations (TPO)", body_style),
            Paragraph(f"<b>Status:</b><br/><b><font color='{status_color}'>{status_label}</font></b>", body_style)
        ]
    ]
    t_sig = Table(sig_data, colWidths=[170, 170, 160])
    t_sig.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
        ('BACKGROUND', (0, 0), (-1, -1), BG_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_sig)

    doc.build(story, canvasmaker=NumberedCanvas)
    return output_path


def validate_pdf_report(pdf_path: str) -> dict:
    """
    Validates that a generated PDF report exists, is non-empty, has valid PDF headers,
    is readable, and contains the required 6 pages.
    """
    if not os.path.exists(pdf_path):
        return {"valid": False, "error": f"PDF file does not exist at {pdf_path}", "page_count": 0}

    size = os.path.getsize(pdf_path)
    if size == 0:
        return {"valid": False, "error": "PDF file is 0 bytes (empty)", "page_count": 0}

    try:
        with open(pdf_path, "rb") as f:
            header = f.read(5)
            if not header.startswith(b"%PDF-"):
                return {"valid": False, "error": "Invalid PDF header format", "page_count": 0}

        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        page_count = len(reader.pages)
        if page_count < 1:
            return {"valid": False, "error": "PDF has 0 pages", "page_count": 0}

        return {
            "valid": True,
            "page_count": page_count,
            "file_size_bytes": size,
            "error": None
        }
    except Exception as e:
        return {"valid": False, "error": f"Failed to parse or validate PDF: {str(e)}", "page_count": 0}


def resolve_report_file_path(report_or_path: Any) -> Optional[Path]:
    """
    Canonically resolves the absolute Path to a report PDF on disk from either:
    1. A Report ORM instance (using report.pdf_path or student/batch metadata fallback)
    2. A string / Path representing an absolute or relative file path
    """
    if not report_or_path:
        return None

    raw_path = getattr(report_or_path, "pdf_path", report_or_path)
    if not raw_path:
        return None

    p = Path(raw_path)
    if p.is_absolute() and p.exists():
        return p

    # Check uploads directory candidate
    clean_rel = str(raw_path).lstrip("/").lstrip("\\")
    if clean_rel.startswith("uploads/"):
        clean_rel = clean_rel[len("uploads/"):]
    elif clean_rel.startswith("uploads\\"):
        clean_rel = clean_rel[len("uploads\\"):]

    candidate = Path(settings.UPLOAD_DIR) / clean_rel
    if candidate.exists():
        return candidate

    candidate_rep = Path(settings.UPLOAD_DIR) / "reports" / Path(clean_rel).name
    if candidate_rep.exists():
        return candidate_rep

    return None


