"""
Run with: make seed   (which runs: docker compose exec server python -m app.db.seed)

Creates:
  - one organization ("Acme Support", slug "acme-support")
  - one user (owner role): admin@example.com / password: DevPassword123!
    already marked is_email_verified=True so you can log in immediately
    without needing real email sending wired up yet.
  - one platform admin: superadmin@example.com / password: SuperDev123!
    (there is deliberately no signup endpoint for this — see
    app/api/routes/platform_admin.py — so seeding/direct DB insert is the
    only way to create one locally)

Safe to re-run: checks for existing rows by unique key (slug / email)
before inserting, so it won't create duplicates if you run `make seed` twice.
"""

import asyncio

from sqlalchemy import select

from app.core.security import hash_password
from app.db.database import async_session_maker
from app.models import Organization, OrganizationMember, PlatformAdmin, User

SEED_ORG_SLUG = "acme-support"
SEED_ORG_NAME = "Acme Support"
SEED_USER_EMAIL = "admin@example.com"
SEED_USER_PASSWORD = "DevPassword123!"
SEED_PLATFORM_ADMIN_EMAIL = "superadmin@example.com"
SEED_PLATFORM_ADMIN_PASSWORD = "SuperDev123!"


async def seed() -> None:
    async with async_session_maker() as session:
        # --- organization ---
        existing_org = await session.scalar(
            select(Organization).where(Organization.slug == SEED_ORG_SLUG)
        )
        if existing_org:
            org = existing_org
            print(f"Organization already exists: {org.slug}")
        else:
            org = Organization(name=SEED_ORG_NAME, slug=SEED_ORG_SLUG, plan="free")
            session.add(org)
            await session.flush()  # assigns org.id without committing yet
            print(f"Created organization: {org.slug}")

        # --- user ---
        existing_user = await session.scalar(
            select(User).where(User.email == SEED_USER_EMAIL)
        )
        if existing_user:
            user = existing_user
            print(f"User already exists: {user.email}")
        else:
            user = User(
                email=SEED_USER_EMAIL,
                name="Admin User",
                password_hash=hash_password(SEED_USER_PASSWORD),
                is_email_verified=True,
            )
            session.add(user)
            await session.flush()
            print(f"Created user: {user.email} (password: {SEED_USER_PASSWORD})")

        # --- membership ---
        existing_membership = await session.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == org.id,
                OrganizationMember.user_id == user.id,
            )
        )
        if not existing_membership:
            membership = OrganizationMember(
                organization_id=org.id, user_id=user.id, role="owner"
            )
            session.add(membership)
            print(f"Added {user.email} as owner of {org.slug}")
        else:
            print(f"Membership already exists ({existing_membership.role})")

        # --- platform admin ---
        existing_admin = await session.scalar(
            select(PlatformAdmin).where(PlatformAdmin.email == SEED_PLATFORM_ADMIN_EMAIL)
        )
        if existing_admin:
            print(f"Platform admin already exists: {existing_admin.email}")
        else:
            admin = PlatformAdmin(
                email=SEED_PLATFORM_ADMIN_EMAIL,
                name="Super Admin",
                password_hash=hash_password(SEED_PLATFORM_ADMIN_PASSWORD),
                is_active=True,
            )
            session.add(admin)
            print(f"Created platform admin: {admin.email} (password: {SEED_PLATFORM_ADMIN_PASSWORD})")

        await session.commit()
        print("\nSeed complete. Log in with:")
        print(f"  [user]           email: {SEED_USER_EMAIL}  password: {SEED_USER_PASSWORD}")
        print(f"  [platform admin] email: {SEED_PLATFORM_ADMIN_EMAIL}  password: {SEED_PLATFORM_ADMIN_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())