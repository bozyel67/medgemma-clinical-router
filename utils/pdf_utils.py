import pypdf

def extract_pdf_text(path):
    try:
        return "\n".join([p.extract_text() for p in pypdf.PdfReader(path).pages])
    except:
        return ""