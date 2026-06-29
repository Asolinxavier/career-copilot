from fpdf import FPDF
import tempfile
import re


def clean_text(text: str) -> str:
    # Remove ALL non-ASCII characters including emojis
    text = text.encode("ascii", "ignore").decode("ascii")
    # Strip markdown
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*',     r'\1', text)
    text = re.sub(r'#{1,6}\s*',     '',    text)
    text = re.sub(r'`{1,3}',        '',    text)
    text = re.sub(r'>\s*',          '',    text)
    text = re.sub(r'\s+',           ' ',   text)
    return text.strip()

class CareerReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(30, 58, 95)
        self.cell(0, 8, "LevelUp AI  |  Career Copilot Report", align="L")
        self.ln(6)
        self.set_draw_color(46, 134, 193)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}  |  Confidential", align="C")

    def section_title(self, title: str):
        clean = title.encode("ascii", "ignore").decode("ascii").strip()
        self.set_fill_color(30, 58, 95)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 13)
        self.cell(0, 10, f"  {clean}", fill=True, ln=True)
        self.ln(3)
        self.set_text_color(30, 30, 30)

    def body_text(self, text: str):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        page_width = self.w - self.l_margin - self.r_margin  # ← calculate usable width
        for line in text.split("\n"):
            clean = clean_text(line)
            if not clean:
                self.ln(2)
                continue
            if clean.startswith("- ") or clean.startswith("• "):
                self.set_x(self.l_margin + 5)
                self.cell(5, 6, chr(149), ln=False)
                self.multi_cell(page_width - 5, 6, clean[2:])  
            else:
                self.multi_cell(page_width, 6, clean)           
        self.ln(4)


def generate_career_pdf(
    candidate_name: str,
    resume_md: str,
    job_md: str,
    gap_md: str,
    roadmap_md: str,
    interview_md: str,
) -> str:
    pdf = CareerReportPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Cover page
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(30, 58, 95)
    pdf.ln(20)
    pdf.cell(0, 14, "LevelUp AI", align="C", ln=True)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(46, 134, 193)
    pdf.cell(0, 10, "Career Copilot Report", align="C", ln=True)
    pdf.ln(6)
    pdf.set_font("Helvetica", "", 13)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 8, f"Prepared for: {candidate_name}", align="C", ln=True)
    pdf.ln(30)

    # Sections
    sections = [
        ("Resume Analysis",          resume_md),
        ("Job Requirements",         job_md),
        ("Skill Gap & ATS Score",    gap_md),
        ("4-Week Learning Roadmap",  roadmap_md),
        ("Interview Preparation",    interview_md),
    ]
    for title, content in sections:
        pdf.add_page()
        pdf.section_title(title)
        pdf.body_text(content or "No data available.")

    tmp = tempfile.NamedTemporaryFile(
        delete=False, suffix=".pdf",
        prefix=f"career_report_{candidate_name.replace(' ', '_')}_"
    )
    pdf.output(tmp.name)
    return tmp.name