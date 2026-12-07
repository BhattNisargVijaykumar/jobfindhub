from __future__ import annotations

import io
import re
from typing import Any
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from fpdf import FPDF

# ---------------------------------------------------------------------------
# Factual Baseline CV (Extracted strictly from Nisarg_Bhatt_CV.pdf)
# RULE: Never fabricate companies, roles, projects, metrics, or unverified skills.
# ---------------------------------------------------------------------------

BASE_CV: dict[str, Any] = {
    "name": "NISARG BHATT",
    "base_title": "Software Engineer - Python / Backend-Focused Full Stack Developer",
    "contact": (
        "Ahmedabad, India  |  +91 9712963283  |  bhattnisargv@gmail.com  |  "
        "linkedin.com/in/nisarg-bhatt03  |  github.com/BhattNisargVijaykumar"
    ),
    "skill_groups": [
        {
            "category": "Backend & Systems",
            "skills": [
                {"name": "Python (OOP, Concurrency, Scripting)", "keys": ["python", "oop", "core python", "backend", "scripting", "dsa", "algorithms"]},
                {"name": "RESTful API Design & Integration", "keys": ["rest", "rest api", "restful", "api", "webhook", "integration", "erp", "pos"]},
                {"name": "Microservices Architecture", "keys": ["microservices", "architecture", "distributed", "scalable"]},
                {"name": "PHP", "keys": ["php", "mvc", "orm"]},
            ],
        },
        {
            "category": "Data & Automation",
            "skills": [
                {"name": "Apache Airflow", "keys": ["airflow", "apache airflow", "dag", "scheduled jobs", "scheduler"]},
                {"name": "Distributed ETL & Data Pipelines", "keys": ["etl", "data pipeline", "data pipelines", "pipeline", "batch", "automation"]},
                {"name": "Automated Batch Processing", "keys": ["batch", "automation", "scheduled", "cron"]},
                {"name": "PDF & Data Extraction", "keys": ["pdf", "extraction", "parsing", "validation"]},
            ],
        },
        {
            "category": "Databases & Storage",
            "skills": [
                {"name": "PostgreSQL", "keys": ["postgres", "postgresql", "sql", "relational", "database"]},
                {"name": "MySQL", "keys": ["mysql", "sql", "relational", "database"]},
                {"name": "SQL Query Optimization & Indexing", "keys": ["sql", "query optimization", "indexing", "schema", "data modeling", "sql server"]},
            ],
        },
        {
            "category": "Networking & DevOps",
            "skills": [
                {"name": "Docker", "keys": ["docker", "container", "containers"]},
                {"name": "CI/CD & GitHub Actions", "keys": ["ci/cd", "cicd", "github actions", "deployment", "devops"]},
                {"name": "Git & GitHub", "keys": ["git", "github", "version control"]},
                {"name": "HTTP/S, TCP/IP, DNS & Sockets", "keys": ["http", "https", "tcp", "dns", "socket", "network"]},
            ],
        },
        {
            "category": "Full Stack & Testing Tools",
            "skills": [
                {"name": "JavaScript, HTML5/CSS3", "keys": ["javascript", "js", "html", "css", "frontend", "ui"]},
                {"name": "React (Basic)", "keys": ["react", "frontend"]},
                {"name": "Streamlit", "keys": ["streamlit", "dashboard", "dashboards", "analytics"]},
                {"name": "Postman, JIRA & AI-Assisted Testing/Dev", "keys": ["postman", "jira", "test", "testing", "unit testing", "claude"]},
            ],
        },
    ],
    "experience": {
        "company": "Cybercom Creation",
        "role": "Software Engineer",
        "period": "Jul 2022 - Present",
        "bullets": [
            {
                "lead": "Python Automation & Data Pipelines",
                "text": "Built production Apache Airflow DAGs and Python automation workflows processing 250,000+ daily product records, orchestrating ETL pipelines into PostgreSQL and MySQL for enterprise reporting.",
                "keys": ["python", "airflow", "etl", "data pipeline", "data pipelines", "postgresql", "mysql", "sql", "automation", "scheduled", "batch"],
            },
            {
                "lead": "Backend Architecture & Scalability",
                "text": "Architected and enhanced core backend logic and scalable data processing engines supporting high-traffic enterprise eCommerce platforms with catalogs exceeding 250,000 products.",
                "keys": ["backend", "python", "oop", "scalable", "architecture", "ecommerce", "retail", "catalog", "performance", "optimize"],
            },
            {
                "lead": "API Development & Integration",
                "text": "Engineered robust REST APIs, network communication endpoints, and webhook services handling secure communication, PO processing, and cross-platform data synchronization.",
                "keys": ["rest", "api", "rest api", "integration", "erp", "pos", "warehouse", "third-party", "webhook", "backend"],
            },
            {
                "lead": "Invoice Reconciliation Engine",
                "text": "Designed an automated PO and invoice settlement system processing 1,000+ invoices monthly across 100+ vendors and logistics carriers, cutting manual audit overhead by over 75%.",
                "keys": ["automation", "erp", "pos", "reconciliation", "vendor", "logistics", "retail", "sql", "php", "python"],
            },
            {
                "lead": "Automated Data Extraction & Validation",
                "text": "Implemented PDF parsing and extraction pipelines to systematically extract billing metrics from 200+ monthly carrier invoices and cross-validate against internal order records.",
                "keys": ["python", "pipeline", "data", "validation", "extraction", "automation", "pdf"],
            },
            {
                "lead": "Full-Stack & UI Dashboards",
                "text": "Developed full-stack interfaces and interactive data monitoring dashboards (Streamlit / frontend UI integration) for real-time visibility into sales, pricing, and system performance.",
                "keys": ["streamlit", "full-stack", "fullstack", "ui", "javascript", "react", "dashboard", "analytics", "frontend"],
            },
            {
                "lead": "AI-Assisted Development & Testing",
                "text": "Leveraged modern AI-assisted development tools for rapid prototyping, automated test generation, code analysis, and production-grade software delivery.",
                "keys": ["test", "testing", "unit testing", "ci/cd", "git", "code", "debugging", "ai"],
            },
            {
                "lead": "Leadership & Code Quality",
                "text": "Mentored 2 junior engineers through structured technical code reviews, Git workflows, design critiques, and software development best practices.",
                "keys": ["lead", "senior", "mentor", "git", "code review", "best practices", "cross-functional", "collaborate"],
            },
        ],
    },
    "projects": [
        {
            "title": "Enterprise Rule-Based Repricing & Catalog Engine",
            "stack": "PHP, REST APIs, MySQL",
            "text": "Engineered high-concurrency repricing engine with 7+ dynamic rules managing real-time price elasticity across 250,000+ SKUs, maintaining low latency and strict data integrity.",
            "keys": ["rest", "api", "mysql", "sql", "retail", "ecommerce", "performance", "concurrency", "backend", "php"],
        },
        {
            "title": "Automated Vendor & Logistics Reconciliation Platform",
            "stack": "PHP, ETL, MySQL",
            "text": "Created an end-to-end data audit system aggregating disparate billing files across 100+ carriers, automating discrepancy flagging and financial reconciliation.",
            "keys": ["etl", "mysql", "sql", "automation", "erp", "logistics", "reconciliation", "data", "php"],
        },
        {
            "title": "Interactive Operational Analytics & UI Portal",
            "stack": "Python, Full-Stack Architecture, RESTful Services, Streamlit",
            "text": "Designed and deployed responsive administrative dashboards giving stakeholders immediate operational control, live pipeline status, and inventory insights.",
            "keys": ["python", "rest", "restful", "streamlit", "ui", "pipeline", "inventory", "warehouse", "full-stack", "dashboard"],
        },
    ],
    "education": [
        "B.E. in Information Technology | Government Engineering College, Modasa (2022) - 80.51%",
        "Diploma in Information Technology | R.C. Technical Institute, Ahmedabad (2019) - 84.00%",
    ],
}

# JD keyword catalog for gap analysis & matching
JD_KEYWORD_CATALOG: list[tuple[str, str]] = [
    ("Python", r"\bpython\b"),
    ("OOP", r"\b(oop|object[- ]oriented)\b"),
    ("Data Structures & Algorithms", r"\b(data structures|algorithms|dsa)\b"),
    ("Django", r"\bdjango\b"),
    ("Flask", r"\bflask\b"),
    ("FastAPI", r"\bfastapi\b"),
    ("REST APIs", r"\b(rest\s*api|restful|rest)\b"),
    ("PostgreSQL", r"\b(postgres|postgresql)\b"),
    ("MySQL", r"\bmysql\b"),
    ("SQL Server", r"\bsql\s*server\b"),
    ("SQL", r"\bsql\b"),
    ("Git", r"\bgit\b"),
    ("Docker", r"\bdocker\b"),
    ("Kubernetes", r"\b(kubernetes|k8s)\b"),
    ("CI/CD", r"\b(ci\s*\/\s*cd|cicd|github actions)\b"),
    ("AWS", r"\baws\b"),
    ("Azure", r"\bazure\b"),
    ("GCP", r"\b(gcp|google cloud)\b"),
    ("Kafka", r"\bkafka\b"),
    ("Snowflake", r"\bsnowflake\b"),
    ("Pandas", r"\bpandas\b"),
    ("Pytest", r"\bpytest\b"),
    ("Unit Testing", r"\bunit\s*testing\b"),
    ("Apache Airflow", r"\bairflow\b"),
    ("Data Pipelines / ETL", r"\b(data\s*pipelines?|etl)\b"),
    ("ERP / POS Integration", r"\b(erp|pos|retail|warehouse)\b"),
    ("Microservices", r"\bmicroservices?\b"),
    ("JavaScript", r"\bjavascript\b"),
    ("React", r"\breact\b"),
    ("PHP", r"\bphp\b"),
    ("Fluent English", r"\b(fluent\s+english|english\s+fluency|excellent\s+english)\b"),
]

# Skills verified as present in Nisarg's factual CV
VERIFIED_CV_SKILLS_LOWER = {
    "python", "oop", "rest apis", "postgresql", "mysql", "sql", "git",
    "docker", "ci/cd", "apache airflow", "data pipelines / etl",
    "erp / pos integration", "microservices", "javascript", "react", "php",
}


def _score_keys(keys: list[str], jd_text: str) -> int:
    score = 0
    for k in keys:
        if re.search(r"\b" + re.escape(k.lower()) + r"\b", jd_text):
            score += 1
    return score


def analyze_resume_for_job(job: dict[str, Any]) -> dict[str, Any]:
    """Analyze a job description against Nisarg's factual CV without fabricating any skills."""
    jd_text = f"{job.get('title', '')}\n{job.get('description', '')}\n{' '.join(job.get('tags') or [])}".lower()

    matched_keywords: list[str] = []
    missing_keywords: list[str] = []

    for label, pattern in JD_KEYWORD_CATALOG:
        if re.search(pattern, jd_text):
            if label.lower() in VERIFIED_CV_SKILLS_LOWER:
                matched_keywords.append(label)
            else:
                missing_keywords.append(label)

    # Reorder skill groups & skills inside each group by JD relevance
    ordered_groups: list[dict[str, Any]] = []
    for grp in BASE_CV["skill_groups"]:
        scored_skills = []
        for idx, sk in enumerate(grp["skills"]):
            sc = _score_keys(sk["keys"], jd_text)
            scored_skills.append((sc, -idx, sk["name"]))
        scored_skills.sort(reverse=True)
        group_score = sum(s[0] for s in scored_skills)
        ordered_groups.append(
            {
                "category": grp["category"],
                "score": group_score,
                "skills": [s[2] for s in scored_skills],
                "matched_count": sum(1 for s in scored_skills if s[0] > 0),
            }
        )
    ordered_groups.sort(key=lambda g: (g["score"], g["matched_count"]), reverse=True)

    # Reorder experience bullets by JD relevance
    scored_bullets = []
    for idx, b in enumerate(BASE_CV["experience"]["bullets"]):
        sc = _score_keys(b["keys"], jd_text)
        scored_bullets.append((sc, -idx, b))
    scored_bullets.sort(reverse=True)
    ordered_bullets = [item[2] for item in scored_bullets]

    # Reorder projects by JD relevance
    scored_projects = []
    for idx, p in enumerate(BASE_CV["projects"]):
        sc = _score_keys(p["keys"], jd_text)
        scored_projects.append((sc, -idx, p))
    scored_projects.sort(reverse=True)
    ordered_projects = [item[2] for item in scored_projects]

    # Tailor headline & summary truthfully based on JD focus
    is_python_focus = "python" in jd_text
    is_data_focus = any(w in jd_text for w in ("etl", "pipeline", "airflow", "data", "snowflake", "pandas"))
    if is_python_focus and is_data_focus:
        tailored_title = "Software Engineer - Python, Backend & Data Pipelines"
    elif is_python_focus:
        tailored_title = "Software Engineer - Python & Backend Systems"
    else:
        tailored_title = BASE_CV["base_title"]

    prioritized_terms = ", ".join(matched_keywords[:6]) if matched_keywords else "Python, RESTful APIs, SQL, Docker, CI/CD"
    tailored_summary = (
        f"Backend-focused Software Engineer with 4.5+ years of hands-on experience building scalable "
        f"backend systems, high-throughput ETL data pipelines, and robust RESTful APIs. "
        f"Core strengths aligned to this role include {prioritized_terms}. "
        f"Proven track record processing 250,000+ daily records, automating 1,000+ monthly vendor invoices "
        f"(cutting manual audit overhead by 75%+), and delivering production-grade full-stack solutions."
    )

    suggestions: list[str] = []
    if missing_keywords:
        suggestions.append(
            f"JD mentions {', '.join(missing_keywords[:8])} which are not in your baseline CV — "
            "they were intentionally NOT fabricated. If you have hands-on projects with any of them, add them before applying."
        )
    suggestions.append(
        "Skills and experience bullets have been reordered so the highest-matching qualifications appear first on page 1."
    )

    return {
        "tailored_title": tailored_title,
        "tailored_summary": tailored_summary,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "ordered_skill_groups": ordered_groups,
        "ordered_bullets": ordered_bullets,
        "ordered_projects": ordered_projects,
        "suggestions": suggestions,
    }


def _ascii_safe(text: str) -> str:
    return (
        text.replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "-")
        .encode("latin-1", errors="replace")
        .decode("latin-1")
    )


def build_ats_pdf_bytes(job: dict[str, Any]) -> bytes:
    """Render a clean, single-page ATS-friendly PDF tailored to the given job."""
    analysis = analyze_resume_for_job(job)

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(left=11, top=9, right=11)
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    usable_w = 210 - 22  # 188mm

    def section_heading(title: str) -> None:
        pdf.ln(1.5)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(20, 40, 80)
        pdf.cell(usable_w, 5, _ascii_safe(title), ln=1)
        y = pdf.get_y()
        pdf.set_draw_color(40, 70, 130)
        pdf.set_line_width(0.35)
        pdf.line(11, y, 199, y)
        pdf.ln(1.5)

    # Header
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(usable_w, 6.5, _ascii_safe(BASE_CV["name"]), align="C", ln=1)

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(37, 99, 235)
    pdf.cell(usable_w, 4.5, _ascii_safe(analysis["tailored_title"]), align="C", ln=1)

    pdf.set_font("Helvetica", "", 8.0)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(usable_w, 4.2, _ascii_safe(BASE_CV["contact"]), align="C", ln=1)

    # Professional Summary
    section_heading("PROFESSIONAL SUMMARY")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(usable_w, 3.9, _ascii_safe(analysis["tailored_summary"]))

    # Technical Skills (ordered by JD relevance)
    section_heading("TECHNICAL SKILLS")
    for grp in analysis["ordered_skill_groups"]:
        line = f"{grp['category']}: {', '.join(grp['skills'])}"
        pdf.set_font("Helvetica", "B", 8.3)
        pdf.set_text_color(15, 23, 42)
        cat_label = _ascii_safe(f"- {grp['category']}: ")
        cat_w = pdf.get_string_width(cat_label)
        pdf.cell(cat_w, 3.8, cat_label, ln=0)
        pdf.set_font("Helvetica", "", 8.3)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(usable_w - cat_w, 3.8, _ascii_safe(", ".join(grp["skills"])))

    # Professional Experience
    exp = BASE_CV["experience"]
    section_heading("PROFESSIONAL EXPERIENCE")
    pdf.set_font("Helvetica", "B", 9.0)
    pdf.set_text_color(15, 23, 42)
    left_hdr = _ascii_safe(f"{exp['company']}  |  {exp['role']}")
    right_hdr = _ascii_safe(exp["period"])
    pdf.cell(usable_w - 35, 4.5, left_hdr, ln=0)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(35, 4.5, right_hdr, align="R", ln=1)

    for b in analysis["ordered_bullets"]:
        if pdf.get_y() > 224:
            break
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.set_text_color(15, 23, 42)
        lead_txt = _ascii_safe(f"- {b['lead']}: ")
        lead_w = pdf.get_string_width(lead_txt)
        if lead_w < 58:
            pdf.cell(lead_w, 3.7, lead_txt, ln=0)
            pdf.set_font("Helvetica", "", 8.2)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(usable_w - lead_w, 3.7, _ascii_safe(b["text"]))
        else:
            pdf.set_font("Helvetica", "", 8.2)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(usable_w, 3.7, _ascii_safe(f"- {b['lead']}: {b['text']}"))
        pdf.ln(0.4)

    # Key Technical Projects
    section_heading("KEY TECHNICAL PROJECTS")
    for proj in analysis["ordered_projects"]:
        if pdf.get_y() > 262:
            break
        pdf.set_font("Helvetica", "B", 8.3)
        pdf.set_text_color(15, 23, 42)
        pdf.multi_cell(usable_w, 3.8, _ascii_safe(f"- {proj['title']} [{proj['stack']}]"))
        pdf.set_font("Helvetica", "", 8.1)
        pdf.set_text_color(40, 40, 40)
        pdf.multi_cell(usable_w, 3.6, _ascii_safe(f"  {proj['text']}"))
        pdf.ln(0.4)

    # Education
    if pdf.get_y() < 276:
        section_heading("EDUCATION")
        pdf.set_font("Helvetica", "", 8.2)
        pdf.set_text_color(30, 30, 30)
        for edu in BASE_CV["education"]:
            pdf.cell(usable_w, 3.8, _ascii_safe(f"- {edu}"), ln=1)

    return bytes(pdf.output())


def _add_bottom_border(paragraph, color_hex: str = "284682") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), color_hex)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def build_ats_docx_bytes(job: dict[str, Any]) -> bytes:
    """Render a clean, single-page ATS-friendly Word (.docx) CV tailored to the given job."""
    analysis = analyze_resume_for_job(job)
    doc = Document()

    for section in doc.sections:
        section.page_width = Inches(8.27)   # A4 width
        section.page_height = Inches(11.69)  # A4 height
        section.top_margin = Inches(0.4)
        section.bottom_margin = Inches(0.35)
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(9.5)
    normal_style.font.color.rgb = RGBColor(30, 30, 30)

    def add_heading(title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(title)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(20, 40, 80)
        _add_bottom_border(p)

    # Header
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_before = Pt(0)
    p_name.paragraph_format.space_after = Pt(1)
    r_name = p_name.add_run(BASE_CV["name"])
    r_name.bold = True
    r_name.font.size = Pt(15)
    r_name.font.color.rgb = RGBColor(15, 23, 42)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(1)
    r_title = p_title.add_run(analysis["tailored_title"])
    r_title.bold = True
    r_title.font.size = Pt(10)
    r_title.font.color.rgb = RGBColor(37, 99, 235)

    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_before = Pt(0)
    p_contact.paragraph_format.space_after = Pt(3)
    r_contact = p_contact.add_run(BASE_CV["contact"])
    r_contact.font.size = Pt(8.5)
    r_contact.font.color.rgb = RGBColor(71, 85, 105)

    # Summary
    add_heading("PROFESSIONAL SUMMARY")
    p_sum = doc.add_paragraph()
    p_sum.paragraph_format.space_before = Pt(0)
    p_sum.paragraph_format.space_after = Pt(2)
    r_sum = p_sum.add_run(analysis["tailored_summary"])
    r_sum.font.size = Pt(9)

    # Technical Skills
    add_heading("TECHNICAL SKILLS")
    for grp in analysis["ordered_skill_groups"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5)
        r_cat = p.add_run(f"• {grp['category']}: ")
        r_cat.bold = True
        r_cat.font.size = Pt(8.8)
        r_sk = p.add_run(", ".join(grp["skills"]))
        r_sk.font.size = Pt(8.8)

    # Professional Experience
    exp = BASE_CV["experience"]
    add_heading("PROFESSIONAL EXPERIENCE")
    p_exp = doc.add_paragraph()
    p_exp.paragraph_format.space_before = Pt(0)
    p_exp.paragraph_format.space_after = Pt(2)
    r_exp = p_exp.add_run(f"{exp['company']}  |  {exp['role']}  ({exp['period']})")
    r_exp.bold = True
    r_exp.font.size = Pt(9.5)
    r_exp.font.color.rgb = RGBColor(15, 23, 42)

    for b in analysis["ordered_bullets"][:7]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.left_indent = Inches(0.12)
        r_lead = p.add_run(f"• {b['lead']}: ")
        r_lead.bold = True
        r_lead.font.size = Pt(8.8)
        r_txt = p.add_run(b["text"])
        r_txt.font.size = Pt(8.8)

    # Key Technical Projects
    add_heading("KEY TECHNICAL PROJECTS")
    for proj in analysis["ordered_projects"][:2]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.left_indent = Inches(0.12)
        r_pt = p.add_run(f"• {proj['title']} [{proj['stack']}]: ")
        r_pt.bold = True
        r_pt.font.size = Pt(8.8)
        r_px = p.add_run(proj["text"])
        r_px.font.size = Pt(8.8)

    # Education
    add_heading("EDUCATION")
    for edu in BASE_CV["education"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        r_ed = p.add_run(f"• {edu}")
        r_ed.font.size = Pt(8.8)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
