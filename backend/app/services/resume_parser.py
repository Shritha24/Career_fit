import io
from pathlib import Path
from typing import Tuple
from pypdf import PdfReader
import docx

class ResumeParser:
    @staticmethod
    def extract_text_from_file(file_bytes: bytes, filename: str) -> Tuple[str, str]:
        """
        Extracts raw text from PDF or DOCX file bytes.
        Returns: (extracted_text, error_message)
        """
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            try:
                reader = PdfReader(io.BytesIO(file_bytes))
                text_list = []
                for page in reader.pages:
                    t = page.extract_text()
                    if t:
                        text_list.append(t)
                full_text = "\n".join(text_list).strip()
                if not full_text:
                    return "", "PDF was parsed but contained no readable text (it may be scanned/image-based)."
                return full_text, ""
            except Exception as e:
                return "", f"Failed to extract text from PDF: {str(e)}"

        elif ext in [".docx", ".doc"]:
            try:
                doc = docx.Document(io.BytesIO(file_bytes))
                paragraphs = [p.text for p in doc.paragraphs if p.text]
                for table in doc.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            if cell.text:
                                paragraphs.append(cell.text)
                full_text = "\n".join(paragraphs).strip()
                if not full_text:
                    return "", "Document was parsed but contained no readable text."
                return full_text, ""
            except Exception as e:
                return "", f"Failed to extract text from DOCX: {str(e)}"
        else:
            return "", f"Unsupported file type: {ext}. Only PDF and DOCX files are supported."
