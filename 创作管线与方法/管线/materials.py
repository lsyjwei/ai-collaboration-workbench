"""Bounded lookup of local creative reference material."""

from io import BytesIO
import json
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile


DEFAULT_CONTEXT_CHARS = 10_000
MAX_EXCERPT_CHARS = 2_500
MAX_MATCHES = 6
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def load_source(root, source_id):
    sources = json.loads((root / "material-sources.json").read_text(encoding="utf-8-sig"))
    if source_id not in sources:
        raise ValueError(f"未登记的素材来源：{source_id}")
    source = sources[source_id]
    path = (root / source["path"]).resolve(strict=True)
    return path, source["kind"], path.read_bytes()


def word_text(paragraph):
    text = []
    for child in paragraph:
        if child.tag in {WORD + "p", WORD + "del", WORD + "moveFrom"}:
            continue
        if child.tag == WORD + "t":
            text.append(child.text or "")
        elif child.tag == WORD + "tab":
            text.append("\t")
        elif child.tag in {WORD + "br", WORD + "cr"}:
            text.append("\n")
        else:
            text.append(word_text(child))
    return "".join(text)


def source_units(path, data):
    if path.suffix.lower() == ".docx":
        try:
            with ZipFile(BytesIO(data)) as archive:
                document = ElementTree.fromstring(archive.read("word/document.xml"))
        except (BadZipFile, ElementTree.ParseError, KeyError) as error:
            raise ValueError(f"无法读取 Word 正文：{path.name}") from error
        body = document.find(WORD + "body")
        if body is None:
            raise ValueError(f"Word 文档缺少正文：{path.name}")
        return "Word 正文段落", [word_text(p) for p in body.iter(WORD + "p")]
    if path.suffix.lower() in {".md", ".txt"}:
        return "行", data.decode("utf-8-sig").splitlines()
    raise ValueError(f"素材格式需为 .docx、.md 或 .txt：{path.name}")


def find_matches(units, query):
    query = query.strip().casefold()
    if not query:
        raise ValueError("请提供人物、事件或条目名")
    matches = []
    total = 0
    for number, text in enumerate(units, 1):
        offset = text.casefold().find(query)
        if offset < 0:
            continue
        total += 1
        if len(matches) < MAX_MATCHES:
            start = max(0, offset - 30)
            preview = " ".join(text[start:start + 100].split())
            matches.append({"position": number, "preview": preview})
    return matches, total


def excerpt(units, start, end):
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(units):
        raise ValueError(f"素材范围须在 1–{len(units)} 内，起止位置均包含")
    text = "\n".join(units[start - 1:end])
    if len(text) > MAX_EXCERPT_CHARS:
        raise ValueError(f"选段有 {len(text):,} 字符，超过单段 {MAX_EXCERPT_CHARS:,} 字符。请缩小范围或分段读取。")
    return text
