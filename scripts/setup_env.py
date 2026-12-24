"""Prepare local configuration once, without overwriting developer settings."""

from pathlib import Path
from secrets import token_hex

ROOT = Path(__file__).resolve().parents[1]


def prepare(directory: str, filename: str) -> None:
    folder = ROOT / directory
    path = folder / filename
    if path.exists():
        print(f"Keeping existing {directory}/{filename}")
        return
    contents = (folder / ".env.example").read_text(encoding="utf-8")
    if directory == "backend":
        password = token_hex(24)
        url = f"postgresql+psycopg://careerpilot:{password}@127.0.0.1:5432/careerpilot"
        contents = contents.replace("DATABASE_URL=", f"DATABASE_URL={url}")
        contents = contents.replace(
            "POSTGRES_PASSWORD=", f"POSTGRES_PASSWORD={password}"
        )
    with path.open("x", encoding="utf-8") as output:
        output.write(contents)
    print(f"Created {directory}/{filename}")


if __name__ == "__main__":
    prepare("backend", ".env")
    prepare("frontend", ".env.local")
