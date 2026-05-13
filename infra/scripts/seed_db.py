"""Seed development database with test data."""
import asyncio
import sys


async def main() -> None:
    from shared.db.repositories import user_repo
    from shared.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        phone = "+919999999999"

        existing = await user_repo.get_by_phone(db, phone)
        if existing:
            print(f"Test user already exists: {existing.id} ({existing.wa_phone_number})")
            return

        user = await user_repo.create(db, phone, "Test User")
        await db.commit()
        print(f"Created test user: id={user.id} phone={user.wa_phone_number}")


if __name__ == "__main__":
    asyncio.run(main())
