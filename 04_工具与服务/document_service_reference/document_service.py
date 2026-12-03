"""Reference document-rendering service for FastGPT workflow V2.

This service never edits FastGPT source code and never overwrites the uploaded
source file. It creates a new PDF, DOCX, or UTF-8 text/code/data file from the
verified content sent by the workflow. It also returns exact metadata for the
generated binary and scoped metadata for parsed source text.
"""

from __future__ import annotations

import json
import hashlib
import mimetypes
import os
import re
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from uuid import uuid4

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


HOST = os.getenv("DOCUMENT_SERVICE_HOST", "0.0.0.0")
PORT = int(os.getenv("DOCUMENT_SERVICE_PORT", "8010"))
TOKEN = os.getenv("DOCUMENT_SERVICE_TOKEN", "")
PUBLIC_BASE_URL = os.getenv("DOCUMENT_SERVICE_PUBLIC_BASE_URL", f"http://127.0.0.1:{PORT}").rstrip("/")
OUTPUT_DIR = Path(os.getenv("DOCUMENT_SERVICE_OUTPUT_DIR", Path(__file__).with_name("generated"))).resolve()
MAX_REQUEST_BYTES = int(os.getenv("DOCUMENT_SERVICE_MAX_REQUEST_MB", "6")) * 1024 * 1024
SUPPORTED_OUTPUT_FORMATS = {
    "pdf", "docx", "md", "txt", "csv", "tsv", "json", "html", "xml",
    "yaml", "yml", "js", "ts", "py", "sql", "log"
}


def safe_filename(value: str, fallback: str = "modified_document.docx") -> str:
    name = Path(str(value or "")).name
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")
    return name[:160] or fallback


def normalize_output(payload: dict) -> tuple[str, str]:
    output = payload.get("output") if isinstance(payload.get("output"), dict) else {}
    fmt = str(output.get("format") or "docx").lower().lstrip(".")
    if fmt not in SUPPORTED_OUTPUT_FORMATS:
        fmt = "docx"
    filename = safe_filename(output.get("filename") or f"modified_document.{fmt}")
    if not filename.lower().endswith(f".{fmt}"):
        filename = f"{filename}.{fmt}"
    return filename, fmt


def resolve_content(payload: dict) -> tuple[str, str, list[str]]:
    final_content = str(payload.get("finalContent") or "").strip()
    notes: list[str] = []
    if final_content:
        return final_content, "rebuilt_new_file", notes

    source_files = payload.get("sourceFiles") if isinstance(payload.get("sourceFiles"), list) else []
    sections = []
    for index, item in enumerate(source_files, start=1):
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        name = safe_filename(item.get("filename") or f"source_{index}.txt")
        sections.append(f"## {name}\n{text}")
    if sections:
        task_spec = payload.get("taskSpec") if isinstance(payload.get("taskSpec"), dict) else {}
        notes.append("终审正文不可用，已按降级策略创建新文件并写入可提取的源正文。")
        fallback = (
            "# 修改未完成 - 源内容备份\n\n"
            "本文件由降级策略生成。下方保留已成功提取的源文件内容，未冒充完成修改。\n\n"
            f"任务规格：{json.dumps(task_spec, ensure_ascii=False)}\n\n"
            + "\n\n".join(sections)
        )
        return fallback, "source_text_fallback_new_file", notes

    raise ValueError("没有终审正文，也没有可提取的源文件内容；需要 OCR、解密或重新上传。")


def set_docx_run_font(run, size: float = 11, bold: bool = False, color: str = "222222") -> None:
    run.font.name = "Arial"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Arial")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Arial")
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def write_docx(path: Path, content: str) -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.85)
    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Arial")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        if line.startswith("### "):
            paragraph = document.add_paragraph(style="Heading 3")
            set_docx_run_font(paragraph.add_run(line[4:]), 12, True, "1F4D78")
        elif line.startswith("## "):
            paragraph = document.add_paragraph(style="Heading 2")
            set_docx_run_font(paragraph.add_run(line[3:]), 14, True, "2E74B5")
        elif line.startswith("# "):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(8)
            paragraph.paragraph_format.space_after = Pt(10)
            set_docx_run_font(paragraph.add_run(line[2:]), 20, True, "17324D")
        elif not line:
            document.add_paragraph()
        else:
            paragraph = document.add_paragraph()
            set_docx_run_font(paragraph.add_run(line))

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_docx_run_font(footer.add_run("Generated by Document Service Reference"), 8.5, False, "6D7885")
    document.save(path)


def write_pdf(path: Path, content: str) -> None:
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    except Exception:
        pass
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "CJKBody",
        parent=styles["BodyText"],
        fontName="STSong-Light",
        fontSize=10.5,
        leading=16,
        textColor=colors.HexColor("#222222"),
        spaceAfter=7,
        alignment=TA_LEFT,
        wordWrap="CJK",
    )
    h1 = ParagraphStyle("CJKH1", parent=body, fontSize=20, leading=28, textColor=colors.HexColor("#17324D"), spaceBefore=8, spaceAfter=10)
    h2 = ParagraphStyle("CJKH2", parent=body, fontSize=14, leading=20, textColor=colors.HexColor("#2E74B5"), spaceBefore=8, spaceAfter=6)
    h3 = ParagraphStyle("CJKH3", parent=body, fontSize=12, leading=18, textColor=colors.HexColor("#1F4D78"), spaceBefore=6, spaceAfter=4)
    document = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=path.stem,
    )
    story = []
    for raw_line in content.splitlines():
        line = raw_line.rstrip()
        if line == "\f":
            story.append(PageBreak())
        elif line.startswith("### "):
            story.append(Paragraph(_escape_xml(line[4:]), h3))
        elif line.startswith("## "):
            story.append(Paragraph(_escape_xml(line[3:]), h2))
        elif line.startswith("# "):
            story.append(Paragraph(_escape_xml(line[2:]), h1))
        elif not line:
            story.append(Spacer(1, 4))
        else:
            story.append(Paragraph(_escape_xml(line), body))
    document.build(story)


def _escape_xml(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def write_output_file(path: Path, fmt: str, content: str) -> None:
    if fmt == "docx":
        write_docx(path, content)
    elif fmt == "pdf":
        write_pdf(path, content)
    else:
        path.write_text(content + ("\n" if not content.endswith("\n") else ""), encoding="utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def iso_time(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def generated_file_metadata(path: Path, filename: str, fmt: str) -> dict:
    stat = path.stat()
    data = path.read_bytes()
    return {
        "name": filename,
        "storedName": path.name,
        "format": fmt,
        "extension": f".{fmt}",
        "mimeType": mimetypes.guess_type(filename)[0] or "application/octet-stream",
        "sizeBytes": stat.st_size,
        "createdTime": iso_time(stat.st_ctime),
        "modifiedTime": iso_time(stat.st_mtime),
        "sha256": sha256_bytes(data),
        "hashScope": "generated_file_binary",
    }


def source_metadata_from_payload(payload: dict) -> list[dict]:
    """Return only metadata the service can prove from the received payload."""
    source_files = payload.get("sourceFiles") if isinstance(payload.get("sourceFiles"), list) else []
    result: list[dict] = []
    for index, item in enumerate(source_files, start=1):
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "")
        name = safe_filename(item.get("filename") or f"source_{index}", f"source_{index}")
        extension = str(item.get("extension") or Path(name).suffix.lstrip(".")).lower()
        text_bytes = text.encode("utf-8")
        result.append({
            "name": name,
            "extension": f".{extension}" if extension else "",
            "mimeType": item.get("mediaType") or mimetypes.guess_type(name)[0] or "application/octet-stream",
            "sourceUrlPresent": bool(item.get("url")),
            "parsedTextChars": len(text),
            "parsedTextBytes": len(text_bytes),
            "parsedTextSha256": sha256_bytes(text_bytes),
            "hashScope": "parsed_text_utf8",
            "originalBinarySizeBytes": item.get("sourceSizeBytes"),
            "originalBinaryModifiedTime": item.get("sourceModifiedTime"),
            "originalBinarySha256": item.get("sourceBinarySha256"),
            "originalBinaryMetadataStatus": (
                "provided_by_upstream" if any(
                    item.get(key) is not None
                    for key in ("sourceSizeBytes", "sourceModifiedTime", "sourceBinarySha256")
                ) else "unavailable_from_fastgpt_readFiles"
            ),
        })
    return result


def render_payload(payload: dict) -> dict:
    if payload.get("taskReady") is not True:
        raise ValueError("taskReady 必须为 true")
    filename, fmt = normalize_output(payload)
    content, status, notes = resolve_content(payload)
    unique_name = f"{uuid4().hex[:12]}_{filename}"
    output_path = OUTPUT_DIR / unique_name
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_output_file(output_path, fmt, content)
    metadata = generated_file_metadata(output_path, filename, fmt)
    source_metadata = source_metadata_from_payload(payload)

    preserve = (payload.get("output") or {}).get("preserveLayout") if isinstance(payload.get("output"), dict) else None
    if preserve in {"required", "preferred"}:
        notes.append("参考服务会重建新文件，不保证保留原 PDF/DOCX 的复杂排版、批注、签名、表单或宏。")
    return {
        "success": True,
        "status": status,
        "filename": filename,
        "downloadUrl": f"{PUBLIC_BASE_URL}/files/{quote(unique_name)}",
        "note": " ".join(notes) if notes else "已生成新的文档文件；源文件未被覆盖。",
        "bytes": metadata["sizeBytes"],
        "metadata": metadata,
        "sourceMetadata": source_metadata,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "DocumentServiceReference/2.0"

    def _json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorized(self) -> bool:
        if not TOKEN:
            return True
        return self.headers.get("Authorization", "") == f"Bearer {TOKEN}"

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/v1/documents/render":
            self._json(HTTPStatus.NOT_FOUND, {"success": False, "error": "not found"})
            return
        if not self._authorized():
            self._json(HTTPStatus.UNAUTHORIZED, {"success": False, "error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REQUEST_BYTES:
                raise ValueError("请求体为空或超过大小限制")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            result = render_payload(payload)
            self._json(HTTPStatus.OK, result)
        except ValueError as error:
            self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"success": False, "error": str(error)})
        except Exception as error:
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"success": False, "error": str(error)})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/files/"):
            self._json(HTTPStatus.NOT_FOUND, {"success": False, "error": "not found"})
            return
        name = safe_filename(unquote(parsed.path.removeprefix("/files/")), "")
        path = (OUTPUT_DIR / name).resolve()
        if not name or path.parent != OUTPUT_DIR or not path.is_file():
            self._json(HTTPStatus.NOT_FOUND, {"success": False, "error": "file not found"})
            return
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(path.name.split('_', 1)[-1])}")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Document service listening on http://{HOST}:{PORT}")
    print(f"Public base URL: {PUBLIC_BASE_URL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
