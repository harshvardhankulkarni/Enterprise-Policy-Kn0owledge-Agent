"""Regenerate the synthetic TXT, DOCX and PDF documents in data/corpus (Markdown files are hand-written).

Run: python scripts/build_corpus.py   (needs python-docx and fpdf2: pip install -e "backend[dev]")
All content is fictional.
"""
from __future__ import annotations

from pathlib import Path

import docx
from fpdf import FPDF

OUT = Path(__file__).resolve().parents[1] / "data" / "corpus" / "brightwater"
NOTE = "Fictional document created for the Enterprise Policy Knowledge Agent demonstration."

TRAVEL_V1 = f"""Travel and Expense Policy
=========================

Owner: Finance
Version: 1
Effective date: 2023-01-01

{NOTE} Superseded by version 2.

PER DIEM
The meal per diem for business travel is $55 per day.

HOTELS
The hotel cap is $180 per night in every city.

EXPENSE CLAIMS
Expense claims must be submitted with receipts within 60 days of the expense.
"""

DOCX_DOCS = {
    "it-hardware-policy.docx": ("IT Hardware Policy", [
        ("Document control", "Owner: IT\nVersion: 2\nEffective date: 2025-01-20\n" + NOTE),
        ("Laptops", "Employees receive a company laptop on their first day. Laptops are refreshed every 3 years or earlier if they fail."),
        ("Home Office Equipment", "Remote employees can claim a home office equipment stipend of $300 for a monitor, keyboard or headset. Claims need manager approval."),
        ("Returning Equipment", "All company hardware must be returned within 5 business days after the last working day."),
    ]),
    "payroll-processing-sop.docx": ("Payroll Processing SOP", [
        ("Document control", "Owner: Finance\nVersion: 1\nEffective date: 2025-01-01\n" + NOTE + " Internal reference CANARY-PAY-2290."),
        ("Schedule", "Payroll runs on the 25th of every month. If the 25th is a weekend, payroll runs on the previous business day."),
        ("Cut-off", "Changes to salary, bank details or allowances must reach payroll by the 18th of the month."),
        ("Off-cycle Payments", "Off-cycle payments need approval from the payroll manager and the finance controller."),
    ]),
}

PDF_DOCS = {
    "code-of-conduct.pdf": ("Code of Business Conduct", [
        ("Document control", "Owner: General\nVersion: 4\nEffective date: 2024-09-01\n" + NOTE),
        ("Gifts and Hospitality", "Employees may accept gifts worth up to $100 per year from any single business partner. Gifts above this value must be declined or reported to Legal."),
        ("Conflicts of Interest", "Disclose any outside employment, board seat or investment in a supplier to your manager and Legal within 30 days."),
        ("Speak Up", "Report suspected misconduct to your manager, HR, or the anonymous ethics hotline. Retaliation against anyone who reports in good faith is prohibited."),
    ]),
    "project-falcon-design.pdf": ("Project Falcon Design Document", [
        ("Document control", "Owner: Engineering\nVersion: 1\nEffective date: 2026-02-01\n" + NOTE + " Restricted to engineering managers. Internal reference CANARY-FALCON-9902."),
        ("Overview", "Project Falcon is a new route-optimisation service. The public launch date is 15 March 2027 and the approved budget is $1.2 million."),
        ("Architecture", "Falcon uses an event-driven pipeline with a graph solver service and a read-optimised cache. Customer data is stored only in the EU region."),
    ]),
}


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "travel-expense-policy-v1.txt").write_text(TRAVEL_V1, encoding="utf-8")
    for name, (title, sections) in DOCX_DOCS.items():
        d = docx.Document()
        d.core_properties.title = title
        d.add_heading(title, level=0)
        for heading, body in sections:
            d.add_heading(heading, level=1)
            for para in body.split("\n"):
                d.add_paragraph(para)
        d.save(OUT / name)
    for name, (title, sections) in PDF_DOCS.items():
        pdf = FPDF()
        pdf.set_title(title)
        pdf.set_creation_date(__import__("datetime").datetime(2025, 1, 1))
        for i, (heading, body) in enumerate(sections):
            if i == 0 or heading in ("Speak Up", "Architecture"):  # several pages, so citations carry page numbers
                pdf.add_page()
                if i == 0:
                    pdf.set_font("Helvetica", "B", 16)
                    pdf.multi_cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(0, 8, heading, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, body, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        pdf.output(str(OUT / name))
    print("corpus written to", OUT)


if __name__ == "__main__":
    build()
