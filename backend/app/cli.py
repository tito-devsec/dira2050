"""Command-line tools for the Sauti 2050 team.

  python -m app.cli migrate
  python -m app.cli create-admin <username> [--role admin|staff]
  python -m app.cli seed [--demo-poll]
  python -m app.cli ingest <file.pdf|txt|md> --title "..." --short-title "Dira 2050" [--page-offset 3] [--approve]
  python -m app.cli embed
  python -m app.cli reminders [--dry-run] [--force]
  python -m app.cli eval questions.csv [--out answers.csv] [--model gpt-6-luna]
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import getpass
import sys
import time
from pathlib import Path

from sqlalchemy import select

from .config import get_settings
from .db import dispose_engine, get_engine, init_engine, session_factory
from .logging_setup import setup_logging


async def _boot(migrate: bool = True):  # noqa: ANN202
    settings = get_settings()
    setup_logging("WARNING")
    init_engine(settings.database_url)
    if migrate:
        from .runtime import migrate as run_migrations

        await run_migrations(get_engine())
    return settings


async def cmd_migrate(_: argparse.Namespace) -> None:
    await _boot()
    print("✅ Database is up to date.")


async def cmd_create_admin(args: argparse.Namespace) -> None:
    from .admin.auth import hash_password
    from .db.models import AdminUser

    await _boot()
    password = sys.stdin.readline().strip() if args.password_stdin else getpass.getpass("Nenosiri jipya: ")
    if len(password) < 10:
        raise SystemExit("Nenosiri liwe na angalau herufi 10.")
    async with session_factory()() as s:
        existing = (await s.execute(select(AdminUser).where(AdminUser.username == args.username.lower()))).scalar_one_or_none()
        if existing:
            existing.password_hash, existing.role, existing.is_active = hash_password(password), args.role, True
            print(f"🔑 Password updated for {args.username}.")
        else:
            s.add(AdminUser(username=args.username.lower(), password_hash=hash_password(password), role=args.role))
            print(f"✅ Admin {args.username} created.")
        await s.commit()


async def cmd_seed(args: argparse.Namespace) -> None:
    from .knowledge.seed import seed_all

    await _boot()
    async with session_factory()() as s:
        created = await seed_all(s, demo_poll=args.demo_poll)
        await s.commit()
    print(f"🌱 Seeded: {created}")


async def cmd_ingest(args: argparse.Namespace) -> None:
    from .knowledge.ingest import IngestError, create_document

    await _boot()
    path = Path(args.file)
    async with session_factory()() as s:
        try:
            doc = await create_document(
                s, data=path.read_bytes(), filename=path.name, title=args.title, short_title=args.short_title,
                language=args.lang, page_offset=args.page_offset, source_url=args.source_url, uploaded_by="cli",
                approve=args.approve,
            )
            await s.commit()
        except IngestError as exc:
            raise SystemExit(f"❌ {exc}") from exc
    print(f"📄 #{doc.id} “{doc.title}”: {doc.page_count} pages, {doc.chunk_count} passages, status={doc.status}")
    if doc.quality_note:
        print(f"⚠️  {doc.quality_note}")
    if not args.approve:
        print("   Approve it in the dashboard (Nyaraka) or re-run with --approve.")


async def cmd_embed(_: argparse.Namespace) -> None:
    from .ai import build_provider
    from .knowledge.ingest import embed_missing

    settings = await _boot()
    ai = build_provider(settings)
    if not ai.supports_embeddings:
        raise SystemExit("The current AI provider has no embeddings (set AI_PROVIDER=openai, or AI_MODULE_EMBED_URL).")
    async with session_factory()() as s:
        n = await embed_missing(s, ai)
        await s.commit()
    await ai.aclose()
    print(f"🧭 Embedded {n} passages with {ai.embedding_model}.")


async def cmd_reminders(args: argparse.Namespace) -> None:
    from .services.reminders import send_weekly
    from .whatsapp import build_transport

    settings = await _boot()
    transport = build_transport(settings)
    report = await send_weekly(settings, session_factory(), transport, started_by="cli", dry_run=args.dry_run, force=args.force)
    await transport.aclose()
    print(f"🔔 {report}")


async def cmd_eval(args: argparse.Namespace) -> None:
    """Run test questions through retrieval + the AI module; write a CSV for the content lead to grade."""
    from .ai import build_provider
    from .ai.base import AIError, AnswerRequest, SourcePassage
    from .bot.dira_ai import format_citation
    from .knowledge.index import KnowledgeIndex

    settings = await _boot()
    if args.model:
        settings.openai_model, settings.openai_fallback_model = args.model, None
    ai = build_provider(settings)
    knowledge = KnowledgeIndex()
    await knowledge.refresh(session_factory(), force=True)
    with open(args.questions, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    questions = [r[0].strip() for r in rows if r and r[0].strip() and r[0].strip().lower() not in ("question", "swali")]
    out_path = Path(args.out or f"eval-{ai.name}-{time.strftime('%Y%m%d-%H%M')}.csv")
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["swali", "jibu", "on_topic", "vyanzo", "sekunde", "modeli", "sahihi? (ndiyo/hapana)", "maoni"])
        for i, q in enumerate(questions, 1):
            started = time.monotonic()
            vector = None
            if ai.supports_embeddings and knowledge.has_vectors:
                try:
                    vector = (await ai.embed([q]))[0]
                except AIError:
                    vector = None
            hits = knowledge.search(q, vector, k=settings.retrieval_top_k)
            passages = [SourcePassage(number=n + 1, chunk_id=h.passage.chunk_id, short_title=h.passage.short_title,
                                      page_label=h.passage.page_label, text=h.passage.text, keyword=h.keyword, vector=h.vector)
                        for n, h in enumerate(hits)]
            try:
                draft = await ai.answer(AnswerRequest(question=q, passages=passages))
                used = [p for p in passages if p.number in set(draft.used_passages)]
                w.writerow([q, draft.answer, draft.on_topic, format_citation(used), round(time.monotonic() - started, 1), draft.model, "", ""])
            except AIError as exc:
                w.writerow([q, f"ERROR: {exc}", "", "", round(time.monotonic() - started, 1), "", "", ""])
            print(f"  {i}/{len(questions)}", end="\r")
    await ai.aclose()
    print(f"\n📊 Wrote {len(questions)} answers to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Sauti 2050 backend tools")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("migrate", help="apply database migrations")
    p = sub.add_parser("create-admin", help="create or reset a dashboard account")
    p.add_argument("username")
    p.add_argument("--role", choices=["admin", "staff"], default="admin")
    p.add_argument("--password-stdin", action="store_true", help="read the password from stdin")
    p = sub.add_parser("seed", help="load starter knowledge, tracker sectors and approved answers")
    p.add_argument("--demo-poll", action="store_true")
    p = sub.add_parser("ingest", help="add an official document")
    p.add_argument("file")
    p.add_argument("--title", required=True)
    p.add_argument("--short-title", required=True, help='name shown in citations, e.g. "Dira 2050"')
    p.add_argument("--lang", default="sw")
    p.add_argument("--page-offset", type=int, default=0)
    p.add_argument("--source-url")
    p.add_argument("--approve", action="store_true")
    sub.add_parser("embed", help="compute embeddings for passages that have none")
    p = sub.add_parser("reminders", help="send this week's poll reminders")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true", help="send even if this week's run already happened")
    p = sub.add_parser("eval", help="answer a CSV of test questions (first column) for grading")
    p.add_argument("questions")
    p.add_argument("--out")
    p.add_argument("--model", help="override OPENAI_MODEL for this run, e.g. gpt-6-luna")
    args = parser.parse_args()
    handler = {"migrate": cmd_migrate, "create-admin": cmd_create_admin, "seed": cmd_seed, "ingest": cmd_ingest,
               "embed": cmd_embed, "reminders": cmd_reminders, "eval": cmd_eval}[args.cmd]

    async def run() -> None:
        try:
            await handler(args)
        finally:
            await dispose_engine()

    asyncio.run(run())


if __name__ == "__main__":
    main()
