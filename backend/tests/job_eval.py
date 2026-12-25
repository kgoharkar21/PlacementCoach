"""Offline synthetic end-to-end evaluation. No model calls in ordinary tests."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from app.agents import jobs
from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen
from app.rag.providers import Providers
from fastapi.testclient import TestClient
from sqlalchemy import event

from tests.database import isolated_database
from tests.rag_eval import metrics
from tests.sample_pdf import pdf
from tests.test_accounts import HEADERS, sign_in
from tests.test_resumes import paths, upload

PAGES = (
    "Technical Skills: Python, PostgreSQL, Git\nEducation\nDegree: B.Tech",
    "Projects\nTitle: Weather station\nTechnologies: Flask\nDescription: Built weather dashboards using Flask",
    "Experience\nRole: Intern\nResponsibilities: Wrote tests",
)
JD = """Role: Backend Engineer
Company: Example
Summary: Build web services.
Required skills: Python, PostgreSQL
Preferred skills: Rust
Tools: Flask
Education: B.Tech
Responsibilities: Write tests
Technical requirements: Git and Docker"""
# text, category, priority, expected page, exact fact, expected classification
EXPECTED = [
    ("Python", "skill", "required", 1, "Python", "matched"),
    ("PostgreSQL", "skill", "required", 1, "PostgreSQL", "matched"),
    ("Rust", "skill", "preferred", None, None, "unverified"),
    ("Flask", "tool", "unspecified", 2, "Flask", "matched"),
    ("B.Tech", "education", "unspecified", 1, "B.Tech", "matched"),
    ("Write tests", "responsibility", "unspecified", 3, "Wrote tests", "matched"),
    ("Git and Docker", "technical", "required", 1, "Git", "partial"),
]


def evaluate() -> None:
    with isolated_database(), TemporaryDirectory() as storage:
        cfg = Settings(
            app_env="test",
            cors_origins=[HEADERS["Origin"]],
            resume_storage_dir=Path(storage),
            rag_top_k=2,
        )
        embed = MiniLM()
        usage: list[dict] = []
        app = create_app(cfg, providers=Providers(embed, Qwen(usage.append)))
        with TestClient(app, base_url="https://testserver", headers=HEADERS) as client:
            sign_in(client)
            parent, item = paths(upload(client, pdf(*PAGES)))
            parsed = client.get(item).json()["parsed"]
            assert client.put(
                item + "/extracted-data", json={"confirm": True, "data": parsed}
            ).is_success
            jid = client.post("/api/v1/jobs", json={"description_text": JD}).json()[
                "id"
            ]
            timings: dict[str, float] = {}
            ranks = []
            queries = []

            def count(*args):
                queries.append(1)

            original_embed = embed.embed_documents
            original_search = jobs.search_version
            original_analyze = jobs.analyze
            original_compare = jobs.compare

            def batch(texts):
                start = perf_counter()
                result = original_embed(texts)
                timings["embedding"] = (perf_counter() - start) * 1000
                return result

            async def retrieve(*args):
                start = perf_counter()
                hits = await original_search(*args)
                timings["retrieval"] = (perf_counter() - start) * 1000 - timings[
                    "embedding"
                ]
                for row, results in zip(EXPECTED, hits.values(), strict=True):
                    if row[3]:
                        ranks.append(
                            next(
                                (
                                    i
                                    for i, h in enumerate(results, 1)
                                    if h.page_number == row[3]
                                    and row[4] in h.text
                                    and str(h.source_version_id) == item.split("/")[-1]
                                ),
                                None,
                            )
                        )
                return hits

            async def extract(*args):
                start = perf_counter()
                result = await original_analyze(*args)
                timings["extraction"] = (perf_counter() - start) * 1000
                return result

            def compare(*args):
                start = perf_counter()
                result = original_compare(*args)
                timings["matching"] = (perf_counter() - start) * 1000
                return result

            engine = app.state.sessions.kw["bind"].sync_engine
            event.listen(engine, "before_cursor_execute", count)
            path = f"/api/v1/jobs/{jid}"
            with (
                patch.object(embed, "embed_documents", batch),
                patch.object(jobs, "search_version", retrieve),
                patch.object(jobs, "analyze", extract),
                patch.object(jobs, "compare", compare),
            ):
                start = perf_counter()
                response = client.post(
                    path + "/analyze",
                    json={
                        "request_id": str(uuid4()),
                        "revision": 1,
                        "resume_id": parent.split("/")[-1],
                        "resume_version_id": item.split("/")[-1],
                    },
                )
                timings["total"] = (perf_counter() - start) * 1000
            event.remove(engine, "before_cursor_execute", count)
            assert response.status_code == 202, response.text
            detail = client.get(path + "/matches/" + response.json()["id"]).json()
            assert detail["status"] == "completed", detail.get("error_code")
            result = detail["result"]
            info = result["overview"]
            fields = sum(
                [
                    info["role"] == "Backend Engineer",
                    info["company"] == "Example",
                    info["summary"] == "Build web services.",
                ]
            )
            correct = citations = valid = advice = 0
            for row, f in zip(EXPECTED, result["findings"], strict=True):
                req = f["requirement"]
                fields += sum(
                    req[k] == v
                    for k, v in zip(("text", "category", "importance"), row[:3])
                )
                correct += f["classification"] == row[5]
                prefix = {
                    "matched": "Be ready",
                    "partial": "Add a specific example",
                    "unverified": "Clarify the wording",
                }[row[5]]
                advice += (
                    f["recommendation"].startswith(prefix)
                    and f["classification"] == row[5]
                )
                for e in f["evidence"]:
                    c = e["citation"]
                    if c:
                        citations += 1
                        valid += (
                            c["page_number"] == row[3]
                            and row[4] in e["text"]
                            and e["text"] in PAGES[row[3] - 1]
                            and c["source_version_id"] == item.split("/")[-1]
                        )
            print(
                json.dumps(
                    {
                        "metrics": metrics(ranks, 2),
                        "ranks": ranks,
                        "correct_fields": fields,
                        "fields": 24,
                        "correct": correct,
                        "valid": valid,
                        "citations": citations,
                        "advice": advice,
                        "timings_ms": timings,
                        "sql": len(queries),
                        "usage": usage,
                    },
                    indent=2,
                )
            )


if __name__ == "__main__":
    evaluate()
