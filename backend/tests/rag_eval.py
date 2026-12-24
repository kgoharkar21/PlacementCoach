"""Opt-in offline model evaluation. Uses only disposable PostgreSQL and synthetic PDF files."""

import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

from app.core.config import Settings
from app.main import create_app
from app.rag.local import MiniLM, Qwen
from app.rag.providers import Providers
from fastapi.testclient import TestClient
from sqlalchemy import event

from tests.database import isolated_database
from tests.sample_pdf import pdf
from tests.test_accounts import HEADERS, sign_in
from tests.test_resumes import paths, upload

DOCUMENTS = [
    (
        "Technical Skills: Python, PostgreSQL and Docker for data pipelines.",
        "Education\nStudied computer science at Redwood University.",
    ),
    (
        "Projects\nDesigned a Flask dashboard for wildfire monitoring.",
        "Experience\nDeveloped accessible React components for a sales application.",
    ),
    (
        "Certifications\nCompleted a cloud security certification from Cedar Academy.",
        "Achievements\nWon first prize in the regional robotics competition.",
    ),
]
# Expected document, page and exact supported answer line. None indicates missing evidence.
CASES = [
    (
        "Which technical skills were used for data pipelines?",
        0,
        1,
        "Python, PostgreSQL and Docker",
    ),
    ("Which university did the student attend?", 0, 2, "Redwood University"),
    ("What framework powered the wildfire dashboard?", 1, 1, "Flask"),
    (
        "What did the student develop for the sales application?",
        1,
        2,
        "React components",
    ),
    ("Who issued the cloud security certification?", 2, 1, "Cedar Academy"),
    ("What prize did the student win in robotics?", 2, 2, "first prize"),
    ("What was the annual salary?", None, None, None),
    ("Which medical license is listed?", None, None, None),
    ("What is the student's phone number?", None, None, None),
]

HOLDOUT = [
    ("Which database technology does this candidate list?", 0, 1, "PostgreSQL"),
    ("What did the student study at Redwood University?", 0, 2, "computer science"),
    ("What tool was used to monitor wildfires?", 1, 1, "Flask"),
    ("What sport does the candidate play?", None, None, None),
    ("Which year did the student graduate from Redwood University?", None, None, None),
]


def metrics(ranks: list[int | None], k: int) -> dict:
    if not ranks or k <= 0:
        raise ValueError("Empty evaluation")
    hits = [1 if rank and rank <= k else 0 for rank in ranks]
    return {
        "precision_at_k": mean(hits) / k,
        "recall_at_k": mean(hits),
        "mrr": mean([1 / rank if rank and rank <= k else 0 for rank in ranks]),
    }


def evaluate(holdout: bool = False) -> None:
    with isolated_database(), TemporaryDirectory() as storage:
        cfg = Settings(
            app_env="test",
            cors_origins=[HEADERS["Origin"]],
            resume_storage_dir=Path(storage),
        )
        embed = MiniLM()
        usage = []
        providers = Providers(embed, Qwen(on_usage=usage.append))
        app = create_app(cfg, providers=providers)
        with TestClient(app, base_url="https://testserver", headers=HEADERS) as client:
            sign_in(client)
            started = perf_counter()
            vectors = embed.embed_documents(
                [page for pages in DOCUMENTS for page in pages]
            )
            cold = (perf_counter() - started) * 1000
            assert len(vectors) == 6 and len(vectors[0]) == 384
            warm = []
            for _ in range(3):
                started = perf_counter()
                embed.embed_documents([page for pages in DOCUMENTS for page in pages])
                warm.append(1000 * (perf_counter() - started))
            versions = []
            times = []
            for pages in DOCUMENTS:
                _, item = paths(upload(client, pdf(*pages)))
                versions.append(item.split("/")[-1])
                started = perf_counter()
                response = client.put(
                    item + "/extracted-data",
                    json={"data": {"full_name": "Synthetic Student"}, "confirm": True},
                )
                times.append(1000 * (perf_counter() - started))
                assert response.is_success
            batch = client.post("/api/v1/rag/documents/backfill").json()["items"]
            assert len(batch) == 3 and all(
                d["status"] == "indexed" and d["chunk_count"] == 2 for d in batch
            ), batch
            queries = []

            def count(conn, cursor, statement, parameters, context, executemany):
                queries.append(1)

            event.listen(
                app.state.sessions.kw["bind"].sync_engine,
                "before_cursor_execute",
                count,
            )
            ranks = []
            latencies = []
            counts = []
            grounded = missing = valid = empty_search = 0
            answers = []
            k = 2
            for i, (query, source, page, fact) in enumerate(
                HOLDOUT if holdout else CASES
            ):
                payload = {"query": query, "top_k": k}
                queries.clear()
                started = perf_counter()
                result = client.post("/api/v1/rag/search", json=payload)
                latencies.append((perf_counter() - started) * 1000)
                counts.append(len(queries))
                assert result.is_success, result.text
                hits = result.json()["hits"]
                started = perf_counter()
                response = client.post("/api/v1/rag/query", json=payload)
                answers.append(1000 * (perf_counter() - started))
                assert response.is_success, response.text
                answer = response.json()
                ids = {h["chunk_id"] for h in hits}
                assert all(c["chunk_id"] in ids for c in answer["citations"])
                valid += len(answer["citations"])
                if source is not None:
                    correct = [
                        h["chunk_id"]
                        for h in hits
                        if h["source_version_id"] == versions[source]
                        and h["page_number"] == page
                        and fact in h["text"]
                    ]
                    ranks.append(
                        next(
                            (
                                rank
                                for rank, h in enumerate(hits, 1)
                                if h["chunk_id"] in correct
                            ),
                            None,
                        )
                    )
                    grounded += int(
                        fact in answer["answer"]
                        and any(c["chunk_id"] in correct for c in answer["citations"])
                    )
                else:
                    empty_search += int(not hits)
                    missing += int(
                        answer["insufficient_evidence"] and not answer["citations"]
                    )
                print(
                    "case",
                    i + 1,
                    [round(h["score"], 3) for h in hits],
                    answer["answer"],
                    flush=True,
                )
            print(
                json.dumps(
                    dict(
                        metrics(ranks, k),
                        k=k,
                        cutoff=cfg.rag_threshold,
                        dimensions=embed.dimensions,
                        ranks=ranks,
                        grounded=grounded,
                        missing=missing,
                        valid_citations=valid,
                        unanswered_searches=empty_search,
                        llm_calls=len(usage),
                        prompt_tokens=sum(u["prompt_tokens"] for u in usage),
                        completion_tokens=sum(u["completion_tokens"] for u in usage),
                        embed_cold_ms=cold,
                        embed_warm_ms=mean(warm),
                        confirm_index_ms=mean(times),
                        search_ms=mean(latencies),
                        search_sql=counts,
                        query_ms=mean(answers),
                    ),
                    indent=2,
                )
            )
            assert valid and grounded and all(c > 0 for c in counts)
            assert missing == sum(
                case[1] is None for case in (HOLDOUT if holdout else CASES)
            )


if __name__ == "__main__":
    import sys

    evaluate("--holdout" in sys.argv)
