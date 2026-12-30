"""Daily limits for the public demo.

Every analysis costs real money, so the public site allows a few per visitor and
a fixed number per day in total. We count in Postgres because serverless copies
of this app do not share memory.

We never store a visitor's IP address: only a keyed hash of it, which is deleted
when the day is over.
"""

import hashlib
import hmac
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings


class LimitReached(Exception):
    """The message is safe to show to the visitor."""


def visitor_key(ip: str) -> str:
    digest = hmac.new(settings.service_token.encode(), ip.encode(), hashlib.sha256)
    return "v:" + digest.hexdigest()[:32]


# One statement that adds 1 and returns the new total, so two requests arriving
# together can never both take the last place.
_COUNT = text(
    "INSERT INTO demo_usage (day, key, count) VALUES (:day, :key, 1) "
    "ON CONFLICT (day, key) DO UPDATE SET count = demo_usage.count + 1 "
    "RETURNING count"
)


async def take_one(session: AsyncSession, ip: str) -> None:
    """Use up one analysis for this visitor, or raise LimitReached."""
    day = datetime.now(timezone.utc).date()
    await session.execute(text("DELETE FROM demo_usage WHERE day < :day"), {"day": day})

    mine = (await session.execute(_COUNT, {"day": day, "key": visitor_key(ip)})).scalar_one()
    if mine > settings.demo_visitor_limit:
        await session.commit()
        raise LimitReached("You have used today's free analyses. Please come back tomorrow.")

    total = (await session.execute(_COUNT, {"day": day, "key": "all"})).scalar_one()
    await session.commit()
    if total > settings.demo_daily_limit:
        raise LimitReached("The demo has reached its limit for today. Please come back tomorrow.")
