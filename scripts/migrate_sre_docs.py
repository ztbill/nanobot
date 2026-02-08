#!/usr/bin/env python3
"""Migrate Redis SRE documentation to nanobot vector knowledge base."""

import asyncio
import hashlib
import json
import logging
import sys
from pathlib import Path
from typing import Optional

import frontmatter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentMigrator:
    """Migrate SRE documentation to vector knowledge base."""

    def __init__(
        self,
        source_dir: str,
        redis_url: str = "redis://localhost:6379",
        prefix: str = "sre_knowledge:",
        batch_size: int = 10,
    ):
        self.source_dir = Path(source_dir)
        self.redis_url = redis_url
        self.prefix = prefix
        self.batch_size = batch_size
        self._client = None

    async def migrate(self) -> dict:
        """Migrate all documents from source directory."""
        logger.info(f"Migrating documents from {self.source_dir}")

        if not self.source_dir.exists():
            logger.error(f"Source directory does not exist: {self.source_dir}")
            return {"status": "error", "error": "Source directory not found"}

        md_files = list(self.source_dir.rglob("*.md"))
        logger.info(f"Found {len(md_files)} markdown files")

        migrated = 0
        errors = []

        for md_file in md_files:
            try:
                result = await self._migrate_file(md_file)
                if result["status"] == "success":
                    migrated += 1
                else:
                    errors.append({"file": str(md_file), "error": result.get("error")})
            except Exception as e:
                logger.error(f"Error migrating {md_file}: {e}")
                errors.append({"file": str(md_file), "error": str(e)})

        await self._close()

        return {
            "status": "success",
            "total_files": len(md_files),
            "migrated": migrated,
            "errors": len(errors),
            "error_details": errors[:10] if errors else [],
        }

    async def _migrate_file(self, md_file: Path) -> dict:
        """Migrate a single markdown file."""
        try:
            post = frontmatter.load(md_file)

            content = post.content
            title = post.get("title", md_file.stem.replace("-", " ").replace("_", " ").title())
            category = post.get("category", "troubleshooting")
            severity = post.get("severity", "info")
            source = str(md_file.relative_to(self.source_dir.parent))
            version = post.get("version", "latest")
            product_labels = post.get("product_labels", [])

            if not content or len(content.strip()) < 10:
                return {"status": "skipped", "reason": "Empty or too short"}

            doc_id = hashlib.md5(content.encode()).hexdigest()[:12]
            timestamp = str(__import__("time").time())

            document_hash = hashlib.md5(content.encode()).hexdigest()
            labels_str = ",".join(product_labels) if product_labels else ""

            doc_key = f"{self.prefix}{doc_id}"

            client = await self._get_client()

            await client.hset(
                doc_key,
                mapping={
                    "id": doc_id,
                    "title": title,
                    "content": content,
                    "source": source,
                    "category": category,
                    "severity": severity,
                    "version": version,
                    "product_labels": labels_str,
                    "document_hash": document_hash,
                    "created_at": timestamp,
                    "chunk_index": "0",
                },
            )

            logger.info(f"Migrated: {title} ({category})")

            return {
                "status": "success",
                "document_id": doc_id,
                "title": title,
                "category": category,
            }

        except ImportError:
            return self._mock_migrate(md_file)
        except Exception as e:
            logger.error(f"Migration failed for {md_file}: {e}")
            return {"status": "error", "error": str(e)}

    async def _get_client(self):
        """Get Redis client."""
        if self._client is None:
            try:
                import redis.asyncio as aioredis

                self._client = await aioredis.from_url(self.redis_url, decode_responses=True)
            except ImportError:
                logger.warning("redis-py not installed, running in mock mode")
                self._client = None
        return self._client

    async def _close(self):
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None

    def _mock_migrate(self, md_file: Path) -> dict:
        """Mock migration when redis-py not available."""
        return {"status": "mock", "file": str(md_file), "title": md_file.stem}


class VectorIndexInitializer:
    """Initialize Redis vector index."""

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        index_name: str = "sre_knowledge",
        prefix: str = "sre_knowledge:",
        vector_dim: int = 1536,
    ):
        self.redis_url = redis_url
        self.index_name = index_name
        self.prefix = prefix
        self.vector_dim = vector_dim
        self._client = None

    async def create_index(self) -> dict:
        """Create vector search index."""
        try:
            from redisvl import AsyncSearchIndex

            schema = self._build_schema()
            index = AsyncSearchIndex.from_dict(schema)
            index.connect(self._client or await self._get_client())

            await index.create(overwrite=True)

            logger.info(f"Created index: {self.index_name}")

            return {
                "status": "success",
                "index_name": self.index_name,
                "message": f"Index '{self.index_name}' created successfully",
            }

        except ImportError:
            return {"status": "mock", "message": "redisvl not installed"}
        except Exception as e:
            logger.error(f"Failed to create index: {e}")
            return {"status": "error", "error": str(e)}

    def _build_schema(self) -> dict:
        """Build index schema."""
        return {
            "index": {
                "name": self.index_name,
                "prefix": self.prefix,
                "storage_type": "hash",
            },
            "fields": [
                {"name": "title", "type": "text"},
                {"name": "content", "type": "text"},
                {"name": "document_hash", "type": "tag"},
                {"name": "source", "type": "tag"},
                {"name": "category", "type": "tag"},
                {"name": "severity", "type": "tag"},
                {"name": "version", "type": "tag"},
                {"name": "product_labels", "type": "tag"},
                {"name": "chunk_index", "type": "numeric"},
                {"name": "created_at", "type": "numeric"},
                {
                    "name": "vector",
                    "type": "vector",
                    "attrs": {
                        "dims": self.vector_dim,
                        "distance_metric": "cosine",
                        "algorithm": "flat",
                        "datatype": "float32",
                    },
                },
            ],
        }

    async def _get_client(self):
        """Get Redis client."""
        if self._client is None:
            try:
                import redis.asyncio as aioredis

                self._client = await aioredis.from_url(self.redis_url, decode_responses=True)
            except ImportError:
                pass
        return self._client


async def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Migrate SRE documentation to vector knowledge base"
    )
    parser.add_argument(
        "--source", "-s", required=True, help="Source directory containing markdown files"
    )
    parser.add_argument("--redis-url", "-r", default="redis://localhost:6379", help="Redis URL")
    parser.add_argument("--index-name", "-i", default="sre_knowledge", help="Vector index name")
    parser.add_argument("--prefix", "-p", default="sre_knowledge:", help="Redis key prefix")
    parser.add_argument("--init-index", action="store_true", help="Initialize vector index first")
    parser.add_argument("--batch-size", "-b", type=int, default=10, help="Batch size for migration")

    args = parser.parse_args()

    if args.init_index:
        logger.info("Initializing vector index...")
        initializer = VectorIndexInitializer(
            redis_url=args.redis_url, index_name=args.index_name, prefix=args.prefix
        )
        result = await initializer.create_index()
        print(json.dumps(result, indent=2))

    logger.info("Migrating documents...")
    migrator = DocumentMigrator(
        source_dir=args.source,
        redis_url=args.redis_url,
        prefix=args.prefix,
        batch_size=args.batch_size,
    )

    result = await migrator.migrate()
    print(json.dumps(result, indent=2))

    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
