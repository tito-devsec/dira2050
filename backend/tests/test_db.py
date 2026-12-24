"""Database behaviour that must hold on PostgreSQL as well as SQLite."""

from __future__ import annotations

from sqlalchemy import select

from app.db.models import Document, User


async def test_overlong_text_is_clipped_instead_of_failing_on_postgres(bot):
    async with bot.db() as s:
        s.add(User(wa_id="255700000777", display_name="Neema " * 60, username="u" * 200))
        await s.commit()
    async with bot.db() as s:
        user = (await s.execute(select(User).where(User.wa_id == "255700000777"))).scalar_one()
        assert len(user.display_name) == 120 and user.display_name.endswith("…")
        assert len(user.username) == 64
        user.display_name = "Neema Mushi"  # normal values are untouched
        await s.commit()
    async with bot.db() as s:
        assert (await s.execute(select(User.display_name).where(User.wa_id == "255700000777"))).scalar_one() == "Neema Mushi"


async def test_document_titles_from_forms_are_clipped(bot):
    async with bot.db() as s:
        s.add(Document(title="T" * 500, short_title="S" * 100, language="sw", sha256="0" * 64, status="pending",
                       file_name="f" * 400 + ".pdf"))
        await s.commit()
        doc = (await s.execute(select(Document).where(Document.sha256 == "0" * 64))).scalar_one()
        assert (len(doc.title), len(doc.short_title), len(doc.file_name)) == (200, 60, 255)
