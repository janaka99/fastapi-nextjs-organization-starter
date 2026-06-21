"""
Turns "Acme Inc!" into "acme-inc", and if that's taken, "acme-inc-2",
"acme-inc-3", etc. Used for organization slugs at signup time.
"""

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Organization


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)  # strip anything not alnum/space/hyphen
    text = re.sub(r"[\s_-]+", "-", text)  # collapse whitespace/underscores into single hyphens
    text = text.strip("-")
    return text or "org"  # fallback if the name was e.g. all emoji


async def generate_unique_org_slug(db: AsyncSession, organization_name: str) -> str:
    base_slug = slugify(organization_name)
    candidate = base_slug
    suffix = 2

    while True:
        existing = await db.scalar(
            select(Organization).where(Organization.slug == candidate)
        )
        if existing is None:
            return candidate
        candidate = f"{base_slug}-{suffix}"
        suffix += 1