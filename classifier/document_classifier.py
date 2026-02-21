def get_document_prompt(context, data):
    return f"Analyze this medical data.\nContext: {context}\nData: {data[:3000]}\nAnalysis:"