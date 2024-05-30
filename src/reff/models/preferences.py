from typing import Self, Sequence

from sqlalchemy import BigInteger, String, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(BigInteger(), primary_key=True, autoincrement=False)
    timezone: Mapped[str | None] = mapped_column(String())
    trakt: Mapped[str | None] = mapped_column(String())

    @classmethod
    async def upsert(cls, session: AsyncSession, **kwargs):
        # TODO: this function should return something, not an exception tho that's for *_or_fail
        async with session as conn:
            stmt = insert(cls).values(kwargs)
            # TODO: maybe shouldn't include `id`, but it works anyway
            excluded = {
                k: stmt.excluded[k] for k in stmt.excluded.keys() & kwargs.keys()
            }
            stmt = stmt.on_conflict_do_update(
                index_elements=[cls.id],
                set_=excluded,
            )
            await conn.execute(stmt)
            await conn.commit()

    @classmethod
    async def all(cls, session: AsyncSession) -> Sequence[Self]:
        async with session as conn:
            return (await conn.scalars(select(cls))).all()

    @classmethod
    async def get(cls, session: AsyncSession, id: int) -> Self | None:
        async with session as conn:
            return await conn.scalar(select(cls).where(cls.id == id))
