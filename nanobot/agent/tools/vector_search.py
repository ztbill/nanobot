"""Vector search tool for Redis SRE knowledge base."""

import json
import logging
from enum import Enum
from typing import Any, Optional
import asyncio

from nanobot.config.schema import BaseModel
from .base import Tool

logger = logging.getLogger(__name__)


class VectorSearchConfig(BaseModel):
    """Vector search configuration."""

    enabled: bool = True
    redis_url: str = "redis://localhost:6379"
    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    vector_dim: int = 1536
    index_name: str = "sre_knowledge"
    prefix: str = "sre_knowledge:"
    cache_ttl: int = 604800


class SearchCategory(str, Enum):
    """Knowledge base categories."""

    INCIDENT = "incident"
    RUNBOOK = "runbook"
    MONITORING = "monitoring"
    TROUBLESHOOTING = "troubleshooting"
    BEST_PRACTICES = "best_practices"
    REDIS_COMMANDS = "redis_commands"
    REDIS_CONFIG = "redis_config"


class SeverityLevel(str, Enum):
    """Document severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class VectorSearchTool(Tool):
    """
    Vector search tool for Redis SRE knowledge base.

    This tool enables semantic search across Redis SRE documentation,
    troubleshooting guides, and operational runbooks using vector embeddings.
    """

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        index_name: str = "sre_knowledge",
        prefix: str = "sre_knowledge:",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.redis_url = redis_url
        self.index_name = index_name
        self.prefix = prefix
        self._client = None
        self._index = None

    @property
    def name(self) -> str:
        return "vector_search"

    @property
    def description(self) -> str:
        return (
            "Search the Redis SRE knowledge base using semantic vector search. "
            "Use this to find troubleshooting guides, runbooks, and documentation "
            "for Redis operations, performance issues, and error resolution. "
            "Supports filtering by category (troubleshooting, runbook, monitoring), "
            "severity level, and Redis version."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query text describing what you're looking for",
                },
                "category": {
                    "type": "string",
                    "enum": [c.value for c in SearchCategory],
                    "description": "Filter by document category",
                },
                "severity": {
                    "type": "string",
                    "enum": [s.value for s in SeverityLevel],
                    "description": "Filter by severity level",
                },
                "version": {
                    "type": "string",
                    "description": "Redis version filter (e.g., '7.8', '7.4', 'latest')",
                    "default": "latest",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 50,
                },
                "distance_threshold": {
                    "type": "number",
                    "description": "Cosine distance threshold (0.0-2.0, lower is more similar). Set to None for pure KNN.",
                    "default": 0.8,
                    "minimum": 0.0,
                    "maximum": 2.0,
                },
                "hybrid_search": {
                    "type": "boolean",
                    "description": "Enable hybrid search (combines vector + full-text search)",
                    "default": False,
                },
                "product_labels": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by product labels (e.g., 'Redis Enterprise Software', 'Redis Cloud')",
                },
            },
            "required": ["query"],
        }

    async def _get_redis_client(self):
        """Get or create Redis client."""
        if self._client is None:
            try:
                import redis.asyncio as aioredis

                self._client = await aioredis.from_url(self.redis_url, decode_responses=True)
            except ImportError:
                logger.warning("redis-py not installed, using mock mode")
                self._client = None
        return self._client

    async def _get_index(self):
        """Get or create search index."""
        if self._index is None and self._client:
            try:
                from redisvl import AsyncSearchIndex

                schema = self._build_schema()
                self._index = AsyncSearchIndex.from_dict(schema)
                self._index.connect(self._client)
            except ImportError:
                logger.warning("redisvl not installed, using mock mode")
                self._index = None
        return self._index

    def _build_schema(self) -> dict:
        """Build the search index schema."""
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
                {
                    "name": "vector",
                    "type": "vector",
                    "attrs": {
                        "dims": 1536,
                        "distance_metric": "cosine",
                        "algorithm": "flat",
                        "datatype": "float32",
                    },
                },
            ],
        }

    async def execute(
        self,
        query: str,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        version: str = "latest",
        limit: int = 10,
        distance_threshold: float = 0.8,
        hybrid_search: bool = False,
        product_labels: Optional[list[str]] = None,
        **kwargs,
    ) -> str:
        """
        Execute vector search against the knowledge base.

        Args:
            query: The search query
            category: Optional category filter
            severity: Optional severity filter
            version: Redis version filter
            limit: Maximum results
            distance_threshold: Cosine distance threshold
            hybrid_search: Enable hybrid search
            product_labels: Optional product label filters

        Returns:
            JSON string containing search results
        """
        client = await self._get_redis_client()

        if client is None:
            return self._mock_search(
                query=query,
                category=category,
                severity=severity,
                version=version,
                limit=limit,
                hybrid_search=hybrid_search,
                product_labels=product_labels,
            )

        try:
            from redisvl.query import VectorRangeQuery, HybridQuery

            filter_expr = self._build_filter(category, severity, version, product_labels)

            if hybrid_search:
                query_obj = HybridQuery(
                    vector_query=VectorRangeQuery(
                        vector=[0.0] * 1536,
                        vector_field="vector",
                        distance_threshold=distance_threshold if distance_threshold else 1.0,
                    ),
                    text_query=query,
                    filter_expression=filter_expr,
                )
            else:
                query_obj = VectorRangeQuery(
                    vector=[0.0] * 1536,
                    vector_field="vector",
                    distance_threshold=distance_threshold if distance_threshold else 1.0,
                    filter_expression=filter_expr,
                )

            query_obj.num_results = limit

            index = await self._get_index()
            if index is None:
                return self._mock_search(
                    query=query,
                    category=category,
                    severity=severity,
                    version=version,
                    limit=limit,
                    hybrid_search=hybrid_search,
                    product_labels=product_labels,
                )

            results = await index.query(query_obj, query_vector=query)

            formatted_results = self._format_results(results, limit)
            return json.dumps(formatted_results, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return json.dumps(
                {
                    "status": "error",
                    "error": str(e),
                    "query": query,
                    "message": "Search failed, see logs for details",
                },
                ensure_ascii=False,
            )

    def _build_filter(
        self,
        category: Optional[str],
        severity: Optional[str],
        version: str,
        product_labels: Optional[list[str]],
    ) -> Optional[str]:
        """Build filter expression for query."""
        filters = []

        if category:
            filters.append(f"@category:{{{category}}}")

        if severity:
            filters.append(f"@severity:{{{severity}}}")

        if version and version != "all":
            if version == "latest":
                filters.append("@version:{latest}")
            else:
                filters.append(f"@version:{{{version}}}")

        if product_labels:
            for label in product_labels:
                filters.append(f"@product_labels:{{{label}}}")

        return " & ".join(filters) if filters else None

    def _format_results(self, results: list, limit: int) -> dict:
        """Format search results."""
        formatted = []
        for i, r in enumerate(results[:limit]):
            formatted.append(
                {
                    "rank": i + 1,
                    "id": r.get("id", ""),
                    "title": r.get("title", ""),
                    "content": r.get("content", "")[:500],
                    "category": r.get("category", ""),
                    "severity": r.get("severity", ""),
                    "source": r.get("source", ""),
                    "score": r.get("score", 0.0),
                }
            )

        return {
            "status": "success",
            "total_results": len(results),
            "returned_results": len(formatted),
            "results": formatted,
        }

    def _mock_search(
        self,
        query: str,
        category: Optional[str],
        severity: Optional[str],
        version: str,
        limit: int,
        hybrid_search: bool,
        product_labels: Optional[list[str]],
    ) -> str:
        """Return mock results when Redis is not available."""
        return json.dumps(
            {
                "status": "mock_mode",
                "message": "Vector search running in mock mode (Redis not connected)",
                "query": query,
                "filters": {
                    "category": category,
                    "severity": severity,
                    "version": version,
                    "hybrid_search": hybrid_search,
                    "product_labels": product_labels,
                },
                "limit": limit,
                "available_categories": [c.value for c in SearchCategory],
                "available_severities": [s.value for s in SeverityLevel],
                "hint": "Configure REDIS_URL and install redisvl to enable real vector search",
            },
            ensure_ascii=False,
            indent=2,
        )

    async def close(self):
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            self._client = None
            self._index = None


class VectorIngestTool(Tool):
    """
    Tool for ingesting documents into the vector knowledge base.
    """

    def __init__(
        self, redis_url: str = "redis://localhost:6379", prefix: str = "sre_knowledge:", **kwargs
    ):
        super().__init__(**kwargs)
        self.redis_url = redis_url
        self.prefix = prefix
        self._client = None

    @property
    def name(self) -> str:
        return "vector_ingest"

    @property
    def description(self) -> str:
        return (
            "Ingest documents into the Redis SRE vector knowledge base. "
            "Use this to add new troubleshooting guides, runbooks, or documentation "
            "to make them searchable via vector search."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Document title"},
                "content": {"type": "string", "description": "Document content"},
                "source": {
                    "type": "string",
                    "description": "Source of the document (e.g., filename, URL)",
                },
                "category": {
                    "type": "string",
                    "enum": [c.value for c in SearchCategory],
                    "description": "Document category",
                },
                "severity": {
                    "type": "string",
                    "enum": [s.value for s in SeverityLevel],
                    "description": "Document severity level",
                },
                "version": {
                    "type": "string",
                    "description": "Redis version this document applies to",
                    "default": "latest",
                },
                "product_labels": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Product labels (e.g., 'Redis Enterprise Software')",
                },
            },
            "required": ["title", "content", "source", "category"],
        }

    async def execute(
        self,
        title: str,
        content: str,
        source: str,
        category: str,
        severity: str = "info",
        version: str = "latest",
        product_labels: Optional[list[str]] = None,
        **kwargs,
    ) -> str:
        """
        Ingest a document into the vector knowledge base.

        Args:
            title: Document title
            content: Document content
            source: Document source
            category: Category
            severity: Severity level
            version: Redis version
            product_labels: Product labels

        Returns:
            JSON result of the ingest operation
        """
        try:
            import hashlib
            import time
            from redis import asyncio as aioredis

            client = await aioredis.from_url(self.redis_url, decode_responses=True)

            doc_id = hashlib.md5(f"{title}{content}".encode()).hexdigest()[:12]
            timestamp = str(time.time())

            document_hash = hashlib.md5(content.encode()).hexdigest()
            labels = ",".join(product_labels) if product_labels else ""

            doc_key = f"{self.prefix}{doc_id}"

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
                    "product_labels": labels,
                    "document_hash": document_hash,
                    "created_at": timestamp,
                    "chunk_index": "0",
                },
            )

            await client.close()

            return json.dumps(
                {
                    "status": "success",
                    "document_id": doc_id,
                    "title": title,
                    "category": category,
                    "message": f"Document '{title}' ingested successfully",
                },
                ensure_ascii=False,
            )

        except ImportError:
            return json.dumps(
                {
                    "status": "mock_mode",
                    "message": "Vector ingest running in mock mode",
                    "document": {
                        "title": title,
                        "source": source,
                        "category": category,
                        "severity": severity,
                    },
                },
                ensure_ascii=False,
            )

        except Exception as e:
            logger.error(f"Vector ingest error: {e}")
            return json.dumps(
                {"status": "error", "error": str(e), "title": title}, ensure_ascii=False
            )
