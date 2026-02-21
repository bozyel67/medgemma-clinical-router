import json
import os
from fpdf import FPDF
from PIL import Image

class MedicalReportPDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.set_text_color(2, 119, 189)
        self.cell(0, 10, 'MedGemma Clinical Diagnostic Report', 0, 1, 'L')
        self.line(10, 22, 200, 22)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.set_text_color(128)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def generate_pdf_report(record_id, timestamp, file_path, context, ai_json_str):
    pdf = MedicalReportPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # 1. Reoport Info
    pdf.set_font('Arial', 'B', 10)
    pdf.set_text_color(0)
    pdf.cell(0, 6, f'Report ID: #{record_id}', 0, 1)
    pdf.cell(0, 6, f'Date: {timestamp}', 0, 1)
    pdf.ln(5)

    # 2. Patient Context
    pdf.set_font('Arial', 'B', 12)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(0, 8, ' PATIENT CONTEXT ', 0, 1, 'L', fill=True)
    pdf.set_font('Arial', '', 10)
    safe_context = str(context).encode('latin-1', 'replace').decode('latin-1') if context else "No context provided."
    pdf.multi_cell(0, 6, safe_context)
    pdf.ln(5)

    # 3. Media 
    if file_path and file_path != "N/A" and os.path.exists(file_path):
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 8, ' CLINICAL MEDIA ', 0, 1, 'L', fill=True)
        pdf.ln(2)
        
        temp_img_path = None
        try:
            # Open the image with PIL and convert it to standard RGB format 
            # This handles complex formats like WEBP or transparent PNGs (RGBA/P)
            img = Image.open(file_path)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            
            # Save the processed image as a temporary JPEG file to ensure FPDF compatibility
            temp_img_path = os.path.join(os.path.dirname(file_path), "temp_medgemma_export.jpg")
            img.save(temp_img_path, "JPEG")
            
            # Embed the sanitized JPEG image into the PDF report
            pdf.image(temp_img_path, w=100)
            
        except Exception as e:
            pdf.set_font('Arial', 'I', 10)
            pdf.cell(0, 6, f'[Image could not be loaded: {str(e)}]', 0, 1)
        finally:
            if temp_img_path and os.path.exists(temp_img_path):
                try:
                    os.remove(temp_img_path)
                except:
                    pass
        pdf.ln(5)

    # 4. STRUCTURED CLINICAL SYNTHESIS
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, ' CLINICAL SYNTHESIS & FINDINGS ', 0, 1, 'L', fill=True)
    pdf.ln(3)

    try:
        parsed_json = json.loads(ai_json_str)

        raw_category = parsed_json.get("category", "Unspecified Category")
        if isinstance(raw_category, list) and len(raw_category) > 0 and isinstance(raw_category[0], dict):
            category = raw_category[0].get("text", "COMPLEX_CATEGORY_DATA")
        else:
            category = str(raw_category)
            
        conclusion = parsed_json.get("conclusion", "No conclusion provided.")
        results = parsed_json.get("result", [])
        
        performers = parsed_json.get("performer", [])
        performer_name = performers[0].get("display", "N/A") if performers else "N/A"
        
        interpreters = parsed_json.get("resultsInterpreter", [])
        interpreter_name = interpreters[0].get("display", "N/A") if interpreters else "N/A"

        pdf.set_font('Arial', 'B', 10)
        pdf.set_text_color(2, 119, 189)
        pdf.cell(25, 6, "Category: ", 0, 0)
        pdf.set_font('Arial', '', 10)
        pdf.set_text_color(0)
        pdf.cell(0, 6, str(category).upper(), 0, 1)
        pdf.ln(1)
        
        # AI Models
        pdf.set_font('Arial', 'B', 9)
        pdf.set_text_color(80, 80, 80)
        pdf.cell(35, 5, "Primary Analyst: ", 0, 0)
        pdf.set_font('Arial', 'I', 9)
        pdf.cell(0, 5, str(performer_name), 0, 1)

        pdf.set_font('Arial', 'B', 9)
        pdf.cell(35, 5, "Synthesized By: ", 0, 0)
        pdf.set_font('Arial', 'I', 9)
        pdf.cell(0, 5, str(interpreter_name), 0, 1)
        pdf.set_text_color(0)
        pdf.ln(3)

        # Impression
        pdf.set_font('Arial', 'B', 10)
        pdf.cell(0, 6, "Impression / Conclusion:", 0, 1)
        pdf.set_font('Arial', '', 10)
        safe_conclusion = str(conclusion).encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(0, 6, safe_conclusion)
        pdf.ln(4)

        # Findings
        if results:
            pdf.set_font('Arial', 'B', 10)
            pdf.cell(0, 6, "Detailed Observations:", 0, 1)
            pdf.set_font('Arial', '', 10)
            
            for item in results:
                val = item.get("valueString", "")
                code = item.get("code", "")
                
                if not val and "interpretation" in item:
                    val = item["interpretation"].get("summary", "")
                
                if val:
                    if code and code != "Finding":
                        display_text = f"{code}: {val}"
                    else:
                        display_text = str(val)
                        
                    safe_val = str(display_text).encode('latin-1', 'replace').decode('latin-1')
                    pdf.multi_cell(0, 6, f" {chr(149)}  {safe_val}")
            pdf.ln(5)

        # Orijinal Expert Report
        presented_form = parsed_json.get("presentedForm", [])
        if presented_form:
            raw_text = presented_form[0].get("data", "")
            if raw_text:
                pdf.set_font('Arial', 'B', 10)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(0, 6, "Raw Specialist Report:", 0, 1)
                
                pdf.set_font('Arial', '', 9)
                pdf.set_text_color(0, 0, 0)
                
                safe_raw = str(raw_text).encode('latin-1', 'replace').decode('latin-1')
                pdf.multi_cell(0, 5, safe_raw)

    except Exception as e:
        pdf.set_font('Courier', '', 9)
        safe_text = str(ai_json_str).encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(0, 5, safe_text)

    output_dir = "exported_reports"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    output_path = os.path.join(output_dir, f"MedGemma_Report_{record_id}.pdf")
    pdf.output(output_path)
    return output_path