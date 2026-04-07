import os
from services.pdf_parser import parse_pdf
from services.excel_parser import parse_excel


def parse_document(file_path, doc_type):
    """
    Dispatch to the correct parser based on file extension.
    doc_type: 'po', 'invoice', or 'gr'
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return parse_pdf(file_path, doc_type)
    elif ext in ('.xlsx', '.xls', '.csv'):
        return parse_excel(file_path, doc_type)
    else:
        raise ValueError(f'Unsupported file type: {ext}')
