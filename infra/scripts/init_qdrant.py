"""Run once on first deployment to create Qdrant collections."""
import asyncio
import sys


async def main() -> None:
    try:
        from services.memory.semantic_memory import semantic_memory

        await semantic_memory.ensure_collections()
        print("Qdrant collections initialised successfully.")
    except Exception as exc:
        print(f"ERROR: Failed to initialise Qdrant collections: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
