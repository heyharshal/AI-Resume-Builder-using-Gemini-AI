import os
import json
import io
import streamlit as st
from dotenv import load_dotenv
from google import genai
from fpdf import FPDF
import docx

# ---------- Setup ----------
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

st.set_page_config(page_title="AI Resume Builder", layout="centered")
st.title("📄 AI Resume Builder")
st.write("Fill in your details below. AI will polish your wording into professional resume language and generate a downloadable PDF/Word resume.")

# ---------- Helper: call Gemini and get structured resume JSON ----------
def generate_resume_json(data: dict) -> dict:
    prompt = f"""
You are a professional resume writer. Using the raw details below, produce a polished,
ATS-friendly resume. Rewrite everything in strong, concise, professional resume language
(use action verbs, quantify achievements where plausible, no fluff).

Return ONLY valid JSON (no markdown fences, no extra text) matching exactly this schema:
{{
  "name": "string",
  "contact_line": "string (email | phone | location | linkedin, only include what's provided)",
  "summary": "string (2-3 sentence professional summary)",
  "skills": ["string", ...],
  "education": [{{"degree": "string", "institution": "string", "year": "string", "details": "string"}}],
  "experience": [{{"title": "string", "company": "string", "duration": "string", "bullets": ["string", ...]}}],
  "projects": [{{"name": "string", "description": "string"}}],
  "certifications": ["string", ...]
}}

Raw input:
Name: {data['name']}
Email: {data['email']}
Phone: {data['phone']}
Location: {data['location']}
LinkedIn: {data['linkedin']}
Career summary notes: {data['summary_notes']}
Skills (raw, comma separated): {data['skills']}
Education (raw): {data['education']}
Experience (raw): {data['experience']}
Projects (raw, optional): {data['projects']}
Certifications (raw, optional): {data['certifications']}

Omit any array entries that have no real input. Keep it realistic — do not invent employers or degrees not mentioned.
"""
    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents=prompt,
    )
    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


# ---------- Helper: sanitize text for PDF's base (latin-1) fonts ----------
_PDF_REPLACEMENTS = {
    "\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u2022": "-",
}
def s(text) -> str:
    if text is None:
        return ""
    text = str(text)
    for uni, ascii_eq in _PDF_REPLACEMENTS.items():
        text = text.replace(uni, ascii_eq)
    return text.encode("latin-1", "replace").decode("latin-1")


# ---------- Helper: build PDF ----------
def build_pdf(resume: dict) -> bytes:
    pdf = FPDF(format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, s(resume.get("name", "")), ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(0, 7, s(resume.get("contact_line", "")), ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    def section_title(title):
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(20, 60, 120)
        pdf.cell(0, 8, s(title.upper()), ln=True)
        pdf.set_draw_color(20, 60, 120)
        pdf.line(pdf.get_x(), pdf.get_y(), pdf.get_x() + 190, pdf.get_y())
        pdf.ln(3)
        pdf.set_text_color(0, 0, 0)

    if resume.get("summary"):
        section_title("Summary")
        pdf.set_font("Helvetica", "", 10.5)
        pdf.multi_cell(0, 6, s(resume["summary"]), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    if resume.get("skills"):
        section_title("Skills")
        pdf.set_font("Helvetica", "", 10.5)
        pdf.multi_cell(0, 6, s(" | ".join(resume["skills"])), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    if resume.get("experience"):
        section_title("Experience")
        for exp in resume["experience"]:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 6, s(f"{exp.get('title','')} - {exp.get('company','')}"), ln=True)
            pdf.set_font("Helvetica", "I", 9.5)
            pdf.cell(0, 5, s(exp.get("duration", "")), ln=True)
            pdf.set_font("Helvetica", "", 10.5)
            for b in exp.get("bullets", []):
                pdf.multi_cell(0, 6, s(f"- {b}"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

    if resume.get("education"):
        section_title("Education")
        for edu in resume["education"]:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 6, s(edu.get("degree", "")), ln=True)
            pdf.set_font("Helvetica", "", 10.5)
            line = f"{edu.get('institution','')} {('- ' + edu.get('year','')) if edu.get('year') else ''}"
            pdf.cell(0, 5, s(line), ln=True)
            if edu.get("details"):
                pdf.multi_cell(0, 6, s(edu["details"]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

    if resume.get("projects"):
        section_title("Projects")
        for proj in resume["projects"]:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 6, s(proj.get("name", "")), ln=True)
            pdf.set_font("Helvetica", "", 10.5)
            pdf.multi_cell(0, 6, s(proj.get("description", "")), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

    if resume.get("certifications"):
        section_title("Certifications")
        pdf.set_font("Helvetica", "", 10.5)
        for cert in resume["certifications"]:
            pdf.cell(0, 6, s(f"- {cert}"), ln=True)

    return bytes(pdf.output())


# ---------- Helper: build DOCX ----------
def build_docx(resume: dict) -> bytes:
    document = docx.Document()

    title = document.add_heading(resume.get("name", ""), level=0)
    contact = document.add_paragraph(resume.get("contact_line", ""))
    contact.runs[0].italic = True

    def add_section(title):
        document.add_heading(title, level=1)

    if resume.get("summary"):
        add_section("Summary")
        document.add_paragraph(resume["summary"])

    if resume.get("skills"):
        add_section("Skills")
        document.add_paragraph(" | ".join(resume["skills"]))

    if resume.get("experience"):
        add_section("Experience")
        for exp in resume["experience"]:
            p = document.add_paragraph()
            p.add_run(f"{exp.get('title','')} — {exp.get('company','')}").bold = True
            document.add_paragraph(exp.get("duration", "")).runs[0].italic = True
            for b in exp.get("bullets", []):
                document.add_paragraph(b, style="List Bullet")

    if resume.get("education"):
        add_section("Education")
        for edu in resume["education"]:
            p = document.add_paragraph()
            p.add_run(edu.get("degree", "")).bold = True
            line = f"{edu.get('institution','')} {('- ' + edu.get('year','')) if edu.get('year') else ''}"
            document.add_paragraph(line)
            if edu.get("details"):
                document.add_paragraph(edu["details"])

    if resume.get("projects"):
        add_section("Projects")
        for proj in resume["projects"]:
            p = document.add_paragraph()
            p.add_run(proj.get("name", "")).bold = True
            document.add_paragraph(proj.get("description", ""))

    if resume.get("certifications"):
        add_section("Certifications")
        for cert in resume["certifications"]:
            document.add_paragraph(cert, style="List Bullet")

    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


# ---------- Form ----------
with st.form("resume_form"):
    st.subheader("Personal Details")
    c1, c2 = st.columns(2)
    name = c1.text_input("Full Name*")
    email = c2.text_input("Email*")
    phone = c1.text_input("Phone")
    location = c2.text_input("Location (City, Country)")
    linkedin = st.text_input("LinkedIn / Portfolio URL")

    st.subheader("Career Summary")
    summary_notes = st.text_area(
        "Briefly describe yourself, your goals, and strengths (rough notes are fine — AI will polish this)",
        height=80,
    )

    st.subheader("Skills")
    skills = st.text_area("List your skills, comma separated", height=60)

    st.subheader("Education")
    education = st.text_area(
        "One entry per line: Degree, Institution, Year, GPA (optional)", height=80
    )

    st.subheader("Experience")
    experience = st.text_area(
        "Describe each role: Title, Company, Duration, and what you did (rough notes ok)",
        height=120,
    )

    st.subheader("Projects (optional)")
    projects = st.text_area("Project name and short description, one per line", height=80)

    st.subheader("Certifications (optional)")
    certifications = st.text_area("One per line", height=60)

    submitted = st.form_submit_button("✨ Generate Resume")

if submitted:
    if not name or not email:
        st.error("Name and Email are required.")
    elif not os.getenv("GEMINI_API_KEY"):
        st.error("GEMINI_API_KEY not found. Add it to your .env file.")
    else:
        with st.spinner("Polishing your resume with AI..."):
            data = {
                "name": name, "email": email, "phone": phone, "location": location,
                "linkedin": linkedin, "summary_notes": summary_notes, "skills": skills,
                "education": education, "experience": experience, "projects": projects,
                "certifications": certifications,
            }
            try:
                resume = generate_resume_json(data)
                st.session_state["resume"] = resume
            except Exception as e:
                st.error(f"Something went wrong generating your resume: {e}")

if "resume" in st.session_state:
    resume = st.session_state["resume"]
    st.success("Resume generated! Preview below.")

    st.markdown(f"## {resume.get('name','')}")
    st.caption(resume.get("contact_line", ""))
    if resume.get("summary"):
        st.markdown(f"**Summary:** {resume['summary']}")
    if resume.get("skills"):
        st.markdown(f"**Skills:** {' | '.join(resume['skills'])}")
    if resume.get("experience"):
        st.markdown("### Experience")
        for exp in resume["experience"]:
            st.markdown(f"**{exp.get('title','')} — {exp.get('company','')}**  \n*{exp.get('duration','')}*")
            for b in exp.get("bullets", []):
                st.markdown(f"- {b}")
    if resume.get("education"):
        st.markdown("### Education")
        for edu in resume["education"]:
            st.markdown(f"**{edu.get('degree','')}** — {edu.get('institution','')} {edu.get('year','')}")
    if resume.get("projects"):
        st.markdown("### Projects")
        for proj in resume["projects"]:
            st.markdown(f"**{proj.get('name','')}**: {proj.get('description','')}")
    if resume.get("certifications"):
        st.markdown("### Certifications")
        for cert in resume["certifications"]:
            st.markdown(f"- {cert}")

    pdf_bytes = build_pdf(resume)
    docx_bytes = build_docx(resume)

    col1, col2 = st.columns(2)
    col1.download_button("⬇️ Download PDF", data=pdf_bytes, file_name=f"{resume.get('name','resume').replace(' ', '_')}_Resume.pdf", mime="application/pdf")
    col2.download_button("⬇️ Download Word", data=docx_bytes, file_name=f"{resume.get('name','resume').replace(' ', '_')}_Resume.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")