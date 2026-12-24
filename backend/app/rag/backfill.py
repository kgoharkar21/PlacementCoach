"""Local operator command, explicitly limited to one owner."""

import argparse
import asyncio
from uuid import UUID

from app.main import create_app
from app.rag.sources import document


async def run(owner: UUID, reindex: bool) -> None:
    app = create_app()
    async with app.router.lifespan_context(app):
        engine = app.state.indexer
        cursor = None
        while True:
            async with app.state.sessions() as db:
                rows, cursor = await engine.backfill(db, owner, cursor, 10)
                await db.commit()
            for row in rows:
                if engine.needs_work(row, reindex):
                    await engine.run(owner, row.id, reindex)
                async with app.state.sessions() as db:
                    state = engine.status(await document(db, owner, row.id))
                    print(state.document_id, state.status, state.chunk_count)
            if cursor is None:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", type=UUID, required=True)
    parser.add_argument("--reindex", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.owner, args.reindex))
