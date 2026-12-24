"""Download only the approved CPU weights. No document data or credentials are sent."""

from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / ".local/models"
MINI = "sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
QWEN = (
    "Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/"
)
FILES = [
    (
        MINI + "tokenizer.json",
        "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
    (
        MINI + "onnx/model.onnx",
        "model.onnx",
        "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    ),
    (
        QWEN + "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "qwen.gguf",
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    ),
]


def download() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    for source, name, expected in FILES:
        target = ROOT / name
        temp = target.with_suffix(".part")
        if not target.exists():
            print("Downloading", name, flush=True)
            with (
                urlopen("https://huggingface.co/" + source, timeout=120) as response,
                temp.open("wb") as output,
            ):
                copyfileobj(response, output, 1024 * 1024)
        with (target if target.exists() else temp).open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        if digest != expected:
            raise SystemExit(f"Checksum mismatch for {name} ({digest})")
        if not target.exists():
            temp.replace(target)
        print("Verified", name, flush=True)


if __name__ == "__main__":
    download()
