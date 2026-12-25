from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def load_document(filename: str, raw: bytes) -> list[tuple[int | None, str]]:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        try:
            return [(None, raw.decode("utf-8-sig"))]
        except UnicodeDecodeError as exc:
            raise ValueError("请上传 UTF-8 编码的文本") from exc
    if suffix != ".pdf":
        raise ValueError("仅支持 PDF、TXT 和 Markdown 文件")
    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("暂不支持需要密码的 PDF")
        pages = [
            (number, page.extract_text() or "")
            for number, page in enumerate(reader.pages, start=1)
        ]
    except (PdfReadError, KeyError, TypeError) as exc:
        raise ValueError("PDF 文件损坏或无法解析") from exc
    if not any(text.strip() for _, text in pages):
        raise ValueError("PDF 未提取到文字，扫描版请先进行 OCR")
    return pages
