from fpdf import FPDF
from src.analysis.llm_auditor import AuditReport

class PDFReport(FPDF):
    def header(self):
        # Professional colored header
        self.set_font("Arial", "B", 18)
        self.set_text_color(26, 82, 118)  # Corporate Dark Blue
        self.cell(0, 10, "Data Privacy Compliance Report", 0, 1, "C")
        
        # Add a sleek underline beneath the header
        self.set_draw_color(26, 82, 118)
        self.set_line_width(0.5)
        self.line(10, 22, 200, 22)
        self.ln(8)
        
        # Reset text color to default black
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-15)
        # Removed italics ("I" changed to "")
        self.set_font("Arial", "", 9)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", 0, 0, "C")

    def section_title(self, title: str):
        self.set_font("Arial", "B", 12)
        self.set_fill_color(26, 82, 118)   # Corporate Dark Blue background
        self.set_text_color(255, 255, 255) # White text
        # Added slight padding with a space string
        self.cell(0, 8, f"  {title}", ln=True, fill=True)
        
        # Reset text color to default black for the body
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def safe_multi_cell(self, text: str, line_height: int = 6):
        """Write multi_cell, stripping non-latin-1 chars to avoid FPDF encoding errors."""
        safe = text.encode("latin-1", errors="replace").decode("latin-1")
        self.multi_cell(0, line_height, safe)

    def key_value_pair(self, label: str, value: str):
        """Helper to format 'Label: Value' neatly."""
        self.set_font("Arial", "B", 9)
        self.cell(25, 6, label, border=0)
        self.set_font("Arial", "", 9)
        self.safe_multi_cell(value)


def _risk_color(risk_level: str):
    """Return (R, G, B) for the risk level badge."""
    mapping = {
        "Critical": (200, 50,  50),  # Red
        "High":     (220, 120, 30),  # Orange
        "Medium":   (200, 160, 30),  # Yellow/Gold
        "Low":      (40,  150, 60),  # Green
    }
    return mapping.get(risk_level, (100, 100, 100))


def generate_pdf_report(report: AuditReport, dataset_name: str, output_path):
    """
    Generate a PDF compliance report from an AuditReport Pydantic object.
    """
    pdf = PDFReport()
    pdf.add_page()

    # ------------------------------------------------------------------ #
    # Header Metadata                                                    #
    # ------------------------------------------------------------------ #
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 6, f"Dataset Analyzed: {dataset_name}", ln=True)

    # Risk level with dynamic color
    r, g, b = _risk_color(report.risk_level)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(25, 6, "Risk Level: ", border=0)
    pdf.set_text_color(r, g, b)
    pdf.cell(0, 6, report.risk_level, ln=True)
    pdf.set_text_color(0, 0, 0) # Reset color

    if report.pre_scan_flags_count:
        # Removed italics
        pdf.set_font("Arial", "", 10)
        pdf.cell(
            0, 6,
            f"Pre-scan Flags: {report.pre_scan_flags_count} column(s) flagged by deterministic scanner",
            ln=True,
        )
    pdf.ln(6)

    # ------------------------------------------------------------------ #
    # Sensitive Fields                                                   #
    # ------------------------------------------------------------------ #
    pdf.section_title("Sensitive Field Recommendations")

    if report.sensitive_fields:
        for sf in report.sensitive_fields:
            # Field name + classification header
            pdf.set_font("Arial", "B", 10)
            pdf.set_text_color(26, 82, 118)
            pdf.safe_multi_cell(f"Field: {sf.field}  |  Classification: {sf.classification}")
            pdf.set_text_color(0, 0, 0)
            
            # Removed italics
            pdf.set_font("Arial", "", 9)
            pdf.cell(0, 6, f"Confidence: {sf.confidence_score}%  |  Detected by: {sf.detected_by}", ln=True)

            # Details
            pdf.key_value_pair("Action:", sf.recommended_action)
            pdf.key_value_pair("Reason:", sf.reason)
            pdf.ln(4)
    else:
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 7, "No sensitive fields detected in this dataset.", ln=True)
        pdf.ln(3)

    # ------------------------------------------------------------------ #
    # Regulatory Violations                                              #
    # ------------------------------------------------------------------ #
    pdf.section_title("Regulatory Violations")

    if report.violations:
        for v in report.violations:
            pdf.set_font("Arial", "B", 10)
            pdf.set_text_color(200, 50, 50) # Red for violations
            pdf.safe_multi_cell(f"Regulation: {v.regulation}  |  Clause: {v.clause}")
            pdf.set_text_color(0, 0, 0)

            pdf.set_font("Arial", "", 10)
            pdf.safe_multi_cell(v.violation)

            if v.fields:
                # Removed italics
                pdf.set_font("Arial", "", 9)
                pdf.cell(0, 6, f"Affected Fields: {', '.join(v.fields)}", ln=True)

            pdf.ln(4)
    else:
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 7, "No explicit regulatory violations found in retrieved context.", ln=True)
        pdf.ln(3)

    # ------------------------------------------------------------------ #
    # Potential Privacy Attacks                                          #
    # ------------------------------------------------------------------ #
    pdf.section_title("Potential Privacy Attacks")

    if report.potential_attacks:
        for a in report.potential_attacks:
            pdf.set_font("Arial", "B", 10)
            pdf.cell(0, 6, a.name, ln=True)

            pdf.set_font("Arial", "", 9)
            pdf.safe_multi_cell(a.description)

            pdf.key_value_pair("Risks:", a.risk_factors)

            if a.affected_fields:
                # Removed italics
                pdf.set_font("Arial", "", 9)
                pdf.cell(0, 6, f"Affected Fields: {', '.join(a.affected_fields)}", ln=True)

            pdf.ln(4)
    else:
        pdf.set_font("Arial", "", 10)
        pdf.cell(0, 7, "No specific attack vectors identified.", ln=True)
        pdf.ln(3)

    # ------------------------------------------------------------------ #
    # Methodology Note                                                   #
    # ------------------------------------------------------------------ #
    pdf.section_title("Methodology")
    # Removed italics
    pdf.set_font("Arial", "", 9)
    pdf.safe_multi_cell(report.methodology_note)

    pdf.output(str(output_path))