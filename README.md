# AI Resume Builder

A Streamlit app that turns rough notes about your background into a polished,
professional resume — generated with the Gemini API — and downloadable as
**PDF** or **Word (.docx)**.

## Features
- Simple form: personal details, career summary, skills, education, experience, projects, certifications
- AI (Gemini) rewrites your rough notes into polished, ATS-friendly resume language
- Live in-app preview
- One-click download as PDF and DOCX

## Setup

1. **Clone / open this folder** and create a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Add your Gemini API key:**
   - Copy `.env.example` to `.env`
   - Get a free key at https://aistudio.google.com/apikey
   - Paste it into `.env`:
     ```
     GEMINI_API_KEY=your_key_here
     ```

4. **Run the app:**
   ```bash
   streamlit run app.py
   ```

5. Fill in the form and click **"Generate Resume"**. Download the PDF or Word version.

## Tech Stack
- **Streamlit** — UI/frontend
- **Google Gemini API** (`google-genai`) — AI content generation
- **fpdf2** — PDF generation
- **python-docx** — Word document generation
- **python-dotenv** — environment variable management

## Project Structure
```
resume-builder/
├── app.py             # Main Streamlit application
├── requirements.txt   # Python dependencies
├── .env.example        # Template for API key
└── README.md
```

## How it works
1. User fills a form with raw/rough details about themselves.
2. The app sends this to Gemini with a prompt asking it to return a structured
   JSON resume (summary, skills, education, experience, projects, certifications)
   rewritten in professional, concise resume language.
3. The JSON is rendered as a live preview in the app.
4. The same JSON is used to generate a formatted PDF (via fpdf2) and a Word
   document (via python-docx) that the user can download.

## Notes for submission
- This project demonstrates: form-based data collection, LLM prompting for
  structured output (JSON), and programmatic document generation (PDF + DOCX).
- You can extend it with resume templates, a "Tailor to Job Description" mode,
  or export to LinkedIn-style HTML.