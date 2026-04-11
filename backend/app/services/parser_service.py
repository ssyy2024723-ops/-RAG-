from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass
class ParsedPage:
    page_no: int
    text: str


@dataclass
class ParsedDocument:
    text: str
    pages: list[ParsedPage]


class ParserService:
    def parse(self, file_path: Path, parser_name: str) -> ParsedDocument:
        del parser_name
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            return self._parse_pdf(file_path)
        if suffix == ".docx":
            return self._parse_docx(file_path)
        if suffix == ".json":
            return self._parse_json(file_path)
        return self._parse_text(file_path)

    def _parse_pdf(self, file_path: Path) -> ParsedDocument:
        reader = PdfReader(str(file_path))
        pages = [
            ParsedPage(page_no=index + 1, text=(page.extract_text() or "").strip())
            for index, page in enumerate(reader.pages)
        ]
        text = "\n\n".join(page.text for page in pages if page.text)
        return ParsedDocument(text=text, pages=pages or [ParsedPage(page_no=1, text="")])

    def _parse_docx(self, file_path: Path) -> ParsedDocument:
        document = DocxDocument(str(file_path))
        text = "\n".join(paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip())
        return ParsedDocument(text=text, pages=[ParsedPage(page_no=1, text=text)])

    def _parse_json(self, file_path: Path) -> ParsedDocument:
        content = json.loads(file_path.read_text(encoding="utf-8", errors="ignore"))
        text = json.dumps(content, ensure_ascii=False, indent=2)
        return ParsedDocument(text=text, pages=[ParsedPage(page_no=1, text=text)])

    def _parse_text(self, file_path: Path) -> ParsedDocument:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        return ParsedDocument(text=text, pages=[ParsedPage(page_no=1, text=text)])
