"""Short-lived pypdf subprocess. Output is either validated page text or a safe code."""

import json
import logging
import sys

from pypdf import PdfReader, overwrite_configuration


def read_pages(max_pages: int, max_chars: int) -> dict:
    limit = 12 * 1024 * 1024
    overwrite_configuration(
        zlib_maximum_output_length=limit,
        lzw_maximum_output_length=limit,
        array_based_stream_maximum_output_length=limit,
        run_length_maximum_output_length=limit,
    )
    stream = sys.stdin.buffer
    reader = PdfReader(stream, strict=True)
    if reader.is_encrypted:
        return {"error": "encrypted_pdf"}
    if not len(reader.pages):
        return {"error": "invalid_pdf"}
    if len(reader.pages) > max_pages:
        return {"error": "too_many_pages"}
    root = reader.root_object
    names: object = root["/Names"] if "/Names" in root else {}  # noqa: SIM401 - resolve indirect PDF objects
    if not isinstance(names, dict):
        return {"error": "invalid_pdf"}
    if any(key in root for key in ("/AA", "/AcroForm", "/AF")) or any(
        key in names for key in ("/JavaScript", "/EmbeddedFiles")
    ):
        return {"error": "active_content"}
    action = root.get("/OpenAction")
    if action and isinstance(action.get_object(), dict):
        return {"error": "active_content"}
    pages = []
    for page in reader.pages:
        if "/AA" in page or "/AF" in page:
            return {"error": "active_content"}
        for ref in page.annotations or []:
            annotation = ref.get_object()
            if (
                "/AA" in annotation
                or "/AF" in annotation
                or annotation.get("/Subtype")
                in {
                    "/FileAttachment",
                    "/RichMedia",
                    "/Screen",
                    "/Movie",
                    "/Sound",
                    "/Widget",
                    "/3D",
                }
            ):
                return {"error": "active_content"}
            if "/A" in annotation:
                link = annotation["/A"]
                if "/Next" in link or link.get("/S") not in {"/GoTo", "/URI"}:
                    return {"error": "active_content"}
                if link.get("/S") == "/URI" and not str(
                    link.get("/URI", "")
                ).lower().startswith(("http://", "https://", "mailto:", "tel:")):
                    return {"error": "active_content"}
        text = page.extract_text().replace("\x00", "")
        max_chars -= len(text)
        if max_chars < 0:
            return {"error": "too_much_text"}
        pages.append(text)
    return {"pages": pages}


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        result = read_pages(int(sys.argv[1]), int(sys.argv[2]))
    except Exception:  # noqa: BLE001 - untrusted document boundary
        # Never echo parser errors, file bytes or filesystem locations.
        result = {"error": "invalid_pdf"}
    print(json.dumps(result, ensure_ascii=True))
