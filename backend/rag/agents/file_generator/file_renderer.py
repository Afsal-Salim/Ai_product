from __future__ import annotations

import csv
import html
import re
from datetime import datetime
from pathlib import Path

from backend.rag.config import settings


SUPPORTED_FORMATS = {
    "docx",
    "pdf",
    "pptx",
    "xlsx",
    "csv",
    "md",
    "html",
    "txt",
}


class FileRenderer:
    """Render structured document content into a file on disk."""

    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir or settings.GENERATED_DOCUMENTS_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def render(self, content: dict, output_format: str) -> Path:
        normalized_format = output_format.lower().lstrip(".")
        if normalized_format not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported output format: {output_format}")

        file_path = self.output_dir / self._build_file_name(
            content.get("document_title"),
            normalized_format,
        )

        renderer = getattr(self, f"_render_{normalized_format}")
        renderer(content, file_path)
        self._validate_file(file_path, normalized_format)
        return file_path

    def _render_txt(self, content: dict, file_path: Path) -> None:
        file_path.write_text(self._sections_to_text(content), encoding="utf-8")

    def _render_md(self, content: dict, file_path: Path) -> None:
        file_path.write_text(self._sections_to_markdown(content), encoding="utf-8")

    def _render_html(self, content: dict, file_path: Path) -> None:
        file_path.write_text(self._sections_to_html(content), encoding="utf-8")

    def _render_csv(self, content: dict, file_path: Path) -> None:
        worksheet = self._first_worksheet(content)
        with file_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            columns = worksheet.get("columns") or []
            if columns:
                writer.writerow(columns)
            for row in worksheet.get("rows") or []:
                writer.writerow(self._normalize_row(row, columns))

    def _render_xlsx(self, content: dict, file_path: Path) -> None:
        from openpyxl import Workbook

        workbook = Workbook()
        worksheets = content.get("worksheets") or [self._first_worksheet(content)]

        for index, worksheet_data in enumerate(worksheets):
            sheet = workbook.active if index == 0 else workbook.create_sheet()
            sheet.title = self._sheet_name(
                worksheet_data.get("sheet_name"),
                index,
            )
            columns = worksheet_data.get("columns") or []
            if columns:
                sheet.append(columns)
            for row in worksheet_data.get("rows") or []:
                sheet.append(self._normalize_row(row, columns))

        workbook.save(file_path)

    def _render_docx(self, content: dict, file_path: Path) -> None:
        from docx import Document

        document = Document()
        title = content.get("document_title")
        if title:
            document.add_heading(str(title), level=0)

        subtitle = content.get("document_subtitle")
        if subtitle:
            document.add_paragraph(str(subtitle))

        for section in content.get("sections") or []:
            heading = section.get("heading")
            if heading:
                document.add_heading(str(heading), level=1)
            subheading = section.get("subheading")
            if subheading:
                document.add_heading(str(subheading), level=2)

            for paragraph in self._as_list(section.get("content")):
                document.add_paragraph(self._as_text(paragraph))

            for item in self._as_list(section.get("bullet_points")):
                document.add_paragraph(self._as_text(item), style="List Bullet")

            for item in self._as_list(section.get("numbered_points")):
                document.add_paragraph(self._as_text(item), style="List Number")

            for table_data in self._as_list(section.get("tables")):
                self._add_docx_table(document, table_data)

        conclusion = content.get("conclusion")
        if conclusion:
            document.add_heading("Conclusion", level=1)
            document.add_paragraph(self._as_text(conclusion))

        for note in self._as_list(content.get("additional_notes")):
            document.add_paragraph(self._as_text(note))

        document.save(file_path)

    def _render_pptx(self, content: dict, file_path: Path) -> None:
        from pptx import Presentation

        presentation = Presentation()
        title = content.get("document_title") or "Presentation"
        slides = content.get("slides") or []

        title_slide = presentation.slides.add_slide(presentation.slide_layouts[0])
        title_slide.shapes.title.text = str(title)

        for slide_data in slides:
            slide = presentation.slides.add_slide(presentation.slide_layouts[1])
            slide.shapes.title.text = str(slide_data.get("slide_title") or "")
            body = slide.shapes.placeholders[1].text_frame
            body.clear()

            lines = [
                self._as_text(item)
                for item in (
                    self._as_list(slide_data.get("content"))
                    + self._as_list(slide_data.get("bullet_points"))
                )
                if self._as_text(item)
            ]
            if not lines:
                lines = [""]

            body.text = lines[0]
            for line in lines[1:]:
                paragraph = body.add_paragraph()
                paragraph.text = line
                paragraph.level = 0

            notes = slide_data.get("speaker_notes")
            if notes:
                slide.notes_slide.notes_text_frame.text = str(notes)

        presentation.save(file_path)

    def _render_pdf(self, content: dict, file_path: Path) -> None:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import (
            ListFlowable,
            ListItem,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
        from reportlab.lib import colors

        styles = getSampleStyleSheet()
        story = []

        title = content.get("document_title")
        if title:
            story.append(Paragraph(html.escape(str(title)), styles["Title"]))
            story.append(Spacer(1, 12))

        subtitle = content.get("document_subtitle")
        if subtitle:
            story.append(Paragraph(html.escape(str(subtitle)), styles["Heading2"]))
            story.append(Spacer(1, 12))

        for section in content.get("sections") or []:
            heading = section.get("heading")
            if heading:
                story.append(Paragraph(html.escape(str(heading)), styles["Heading1"]))
            subheading = section.get("subheading")
            if subheading:
                story.append(Paragraph(html.escape(str(subheading)), styles["Heading2"]))

            for paragraph in self._as_list(section.get("content")):
                story.append(
                    Paragraph(html.escape(self._as_text(paragraph)), styles["BodyText"])
                )
                story.append(Spacer(1, 6))

            bullets = [
                ListItem(Paragraph(html.escape(self._as_text(item)), styles["BodyText"]))
                for item in self._as_list(section.get("bullet_points"))
            ]
            if bullets:
                story.append(ListFlowable(bullets, bulletType="bullet"))

            numbered = [
                ListItem(Paragraph(html.escape(self._as_text(item)), styles["BodyText"]))
                for item in self._as_list(section.get("numbered_points"))
            ]
            if numbered:
                story.append(ListFlowable(numbered, bulletType="1"))

            for table_data in self._as_list(section.get("tables")):
                table = self._build_pdf_table(table_data)
                if table is not None:
                    story.append(Spacer(1, 8))
                    story.append(table)

            story.append(Spacer(1, 12))

        conclusion = content.get("conclusion")
        if conclusion:
            story.append(Paragraph("Conclusion", styles["Heading1"]))
            story.append(Paragraph(html.escape(self._as_text(conclusion)), styles["BodyText"]))

        for note in self._as_list(content.get("additional_notes")):
            story.append(Paragraph(html.escape(self._as_text(note)), styles["Italic"]))

        document = SimpleDocTemplate(str(file_path), pagesize=A4)
        document.build(story or [Paragraph(" ", styles["BodyText"])])

    def _sections_to_text(self, content: dict) -> str:
        lines = []
        title = content.get("document_title")
        if title:
            lines.extend([str(title), ""])
        subtitle = content.get("document_subtitle")
        if subtitle:
            lines.extend([str(subtitle), ""])

        for section in content.get("sections") or []:
            if section.get("heading"):
                lines.extend([str(section["heading"]), ""])
            if section.get("subheading"):
                lines.extend([str(section["subheading"]), ""])
            for paragraph in self._as_list(section.get("content")):
                lines.extend([self._as_text(paragraph), ""])
            for item in self._as_list(section.get("bullet_points")):
                lines.append(f"- {self._as_text(item)}")
            for index, item in enumerate(self._as_list(section.get("numbered_points")), start=1):
                lines.append(f"{index}. {self._as_text(item)}")
            for table_data in self._as_list(section.get("tables")):
                lines.extend(self._table_to_text_lines(table_data))
            lines.append("")

        if content.get("conclusion"):
            lines.extend(["Conclusion", self._as_text(content["conclusion"]), ""])
        for note in self._as_list(content.get("additional_notes")):
            lines.append(self._as_text(note))

        return "\n".join(lines).strip() + "\n"

    def _sections_to_markdown(self, content: dict) -> str:
        lines = []
        title = content.get("document_title")
        if title:
            lines.extend([f"# {title}", ""])
        subtitle = content.get("document_subtitle")
        if subtitle:
            lines.extend([f"*{subtitle}*", ""])

        for section in content.get("sections") or []:
            if section.get("heading"):
                lines.extend([f"## {section['heading']}", ""])
            if section.get("subheading"):
                lines.extend([f"### {section['subheading']}", ""])
            for paragraph in self._as_list(section.get("content")):
                lines.extend([self._as_text(paragraph), ""])
            for item in self._as_list(section.get("bullet_points")):
                lines.append(f"- {self._as_text(item)}")
            if section.get("bullet_points"):
                lines.append("")
            for index, item in enumerate(self._as_list(section.get("numbered_points")), start=1):
                lines.append(f"{index}. {self._as_text(item)}")
            if section.get("numbered_points"):
                lines.append("")
            for table_data in self._as_list(section.get("tables")):
                lines.extend(self._table_to_markdown_lines(table_data))
                lines.append("")

        if content.get("conclusion"):
            lines.extend(["## Conclusion", "", self._as_text(content["conclusion"]), ""])
        for note in self._as_list(content.get("additional_notes")):
            lines.append(f"> {self._as_text(note)}")

        return "\n".join(lines).strip() + "\n"

    def _sections_to_html(self, content: dict) -> str:
        parts = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            '<meta charset="utf-8">',
            f"<title>{html.escape(str(content.get('document_title') or 'Document'))}</title>",
            "</head>",
            "<body>",
        ]
        if content.get("document_title"):
            parts.append(f"<h1>{html.escape(str(content['document_title']))}</h1>")
        if content.get("document_subtitle"):
            parts.append(f"<p><em>{html.escape(str(content['document_subtitle']))}</em></p>")

        for section in content.get("sections") or []:
            if section.get("heading"):
                parts.append(f"<h2>{html.escape(str(section['heading']))}</h2>")
            if section.get("subheading"):
                parts.append(f"<h3>{html.escape(str(section['subheading']))}</h3>")
            for paragraph in self._as_list(section.get("content")):
                parts.append(f"<p>{html.escape(self._as_text(paragraph))}</p>")
            bullets = self._as_list(section.get("bullet_points"))
            if bullets:
                parts.append("<ul>")
                parts.extend(
                    f"<li>{html.escape(self._as_text(item))}</li>" for item in bullets
                )
                parts.append("</ul>")
            numbered = self._as_list(section.get("numbered_points"))
            if numbered:
                parts.append("<ol>")
                parts.extend(
                    f"<li>{html.escape(self._as_text(item))}</li>" for item in numbered
                )
                parts.append("</ol>")
            for table_data in self._as_list(section.get("tables")):
                parts.append(self._table_to_html(table_data))

        if content.get("conclusion"):
            parts.append("<h2>Conclusion</h2>")
            parts.append(f"<p>{html.escape(self._as_text(content['conclusion']))}</p>")
        for note in self._as_list(content.get("additional_notes")):
            parts.append(f"<p><em>{html.escape(self._as_text(note))}</em></p>")

        parts.extend(["</body>", "</html>", ""])
        return "\n".join(parts)

    def _add_docx_table(self, document, table_data) -> None:
        columns, rows = self._normalize_table(table_data)
        if not columns and not rows:
            return

        table = document.add_table(rows=1 + len(rows), cols=max(len(columns), 1))
        table.style = "Table Grid"
        header_cells = table.rows[0].cells
        for index, column in enumerate(columns or ["Value"]):
            header_cells[index].text = str(column)
        for row_index, row in enumerate(rows, start=1):
            for col_index, value in enumerate(row):
                table.rows[row_index].cells[col_index].text = str(value)

    def _build_pdf_table(self, table_data):
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle

        columns, rows = self._normalize_table(table_data)
        if not columns and not rows:
            return None

        data = [columns or ["Value"], *rows]
        table = Table(data)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return table

    def _table_to_text_lines(self, table_data) -> list[str]:
        columns, rows = self._normalize_table(table_data)
        lines = []
        if columns:
            lines.append(" | ".join(str(column) for column in columns))
        for row in rows:
            lines.append(" | ".join(str(value) for value in row))
        return lines

    def _table_to_markdown_lines(self, table_data) -> list[str]:
        columns, rows = self._normalize_table(table_data)
        if not columns and not rows:
            return []
        header = columns or ["Value"]
        lines = [
            "| " + " | ".join(str(column) for column in header) + " |",
            "| " + " | ".join("---" for _ in header) + " |",
        ]
        for row in rows:
            padded = list(row) + [""] * (len(header) - len(row))
            lines.append("| " + " | ".join(str(value) for value in padded[: len(header)]) + " |")
        return lines

    def _table_to_html(self, table_data) -> str:
        columns, rows = self._normalize_table(table_data)
        parts = ["<table border='1'>"]
        if columns:
            parts.append("<tr>" + "".join(f"<th>{html.escape(str(column))}</th>" for column in columns) + "</tr>")
        for row in rows:
            parts.append("<tr>" + "".join(f"<td>{html.escape(str(value))}</td>" for value in row) + "</tr>")
        parts.append("</table>")
        return "".join(parts)

    def _first_worksheet(self, content: dict) -> dict:
        worksheets = content.get("worksheets") or []
        if worksheets:
            return worksheets[0]
        return {
            "sheet_name": content.get("document_title") or "Sheet1",
            "columns": content.get("columns") or [],
            "rows": content.get("rows") or [],
        }

    def _normalize_table(self, table_data) -> tuple[list, list]:
        if isinstance(table_data, dict):
            columns = list(table_data.get("columns") or [])
            rows = [self._normalize_row(row, columns) for row in table_data.get("rows") or []]
            return columns, rows

        if isinstance(table_data, list) and table_data:
            if all(isinstance(row, dict) for row in table_data):
                columns = list(table_data[0].keys())
                rows = [[row.get(column, "") for column in columns] for row in table_data]
                return columns, rows
            if all(isinstance(row, list) for row in table_data):
                return list(table_data[0]), [list(row) for row in table_data[1:]]

        return [], []

    @staticmethod
    def _normalize_row(row, columns: list) -> list:
        if isinstance(row, dict):
            if columns:
                return [row.get(column, "") for column in columns]
            return list(row.values())
        if isinstance(row, list):
            return row
        return [row]

    @staticmethod
    def _sheet_name(name: str | None, index: int) -> str:
        cleaned = re.sub(r"[\\/*?:\[\]]", "", str(name or f"Sheet{index + 1}"))
        return (cleaned or f"Sheet{index + 1}")[:31]

    @staticmethod
    def _build_file_name(title: str | None, output_format: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", str(title or "document")).strip("_").lower()
        slug = slug[:60] or "document"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{slug}_{stamp}.{output_format}"

    @staticmethod
    def _validate_file(file_path: Path, output_format: str) -> None:
        if not file_path.exists():
            raise ValueError("Generated file was not created.")
        if file_path.stat().st_size <= 0:
            raise ValueError("Generated file is empty.")
        if file_path.suffix.lower() != f".{output_format}":
            raise ValueError("Generated file extension does not match the output format.")

    @staticmethod
    def _as_list(value) -> list:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]

    @staticmethod
    def _as_text(value) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        return str(value)
