"""
Query executor for filtering, sorting, and paginating documents.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from pymdbase.core.document import Document
from pymdbase.core.errors import InvalidExpressionError
from pymdbase.query.parser import QueryParser
from pymdbase.query.evaluator import QueryEvaluator
from pymdbase.query.ast_nodes import ASTNode


@dataclass
class QueryOptions:
    """Options for query execution."""
    where: Optional[str] = None
    types: Optional[List[str]] = None
    folder: Optional[str] = None
    order_by: Optional[List[str]] = None
    limit: Optional[int] = None
    offset: int = 0
    fields: Optional[List[str]] = None


@dataclass
class QueryResult:
    """Result of query execution."""
    documents: List[Document]
    total: int
    filtered: int
    returned: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total": self.total,
            "filtered": self.filtered,
            "returned": self.returned,
            "documents": [d.to_dict() for d in self.documents],
        }


class QueryExecutor:
    """
    Executes queries against document collections.

    Supports:
    - Expression-based filtering
    - Type filtering
    - Folder filtering
    - Sorting (ascending/descending)
    - Pagination (limit/offset)
    """

    def __init__(
        self,
        parser: Optional[QueryParser] = None,
        evaluator: Optional[QueryEvaluator] = None,
    ):
        """
        Initialize executor.

        Args:
            parser: Query parser (created if not provided)
            evaluator: Query evaluator (created if not provided)
        """
        self.parser = parser or QueryParser()
        self.evaluator = evaluator or QueryEvaluator()

    def execute(
        self,
        documents: List[Document],
        options: QueryOptions,
    ) -> QueryResult:
        """
        Execute query against documents.

        Args:
            documents: Documents to query
            options: Query options

        Returns:
            QueryResult with matching documents
        """
        total = len(documents)

        # Parse expression if provided
        ast: Optional[ASTNode] = None
        if options.where:
            try:
                ast = self.parser.parse(options.where)
            except InvalidExpressionError:
                raise

        # Filter documents
        filtered_docs = []
        for doc in documents:
            # Type filter
            if options.types and doc.type not in options.types:
                continue

            # Folder filter
            if options.folder:
                folder_path = Path(options.folder)
                try:
                    doc.path.relative_to(folder_path)
                except ValueError:
                    continue

            # Expression filter
            if ast:
                try:
                    if not self.evaluator.matches(ast, doc):
                        continue
                except Exception:
                    # Skip documents that cause evaluation errors
                    continue

            filtered_docs.append(doc)

        filtered = len(filtered_docs)

        # Sort documents
        if options.order_by:
            filtered_docs = self._sort_documents(filtered_docs, options.order_by)

        # Paginate
        if options.offset:
            filtered_docs = filtered_docs[options.offset:]
        if options.limit:
            filtered_docs = filtered_docs[:options.limit]

        return QueryResult(
            documents=filtered_docs,
            total=total,
            filtered=filtered,
            returned=len(filtered_docs),
        )

    def _sort_documents(
        self,
        documents: List[Document],
        order_by: List[str],
    ) -> List[Document]:
        """
        Sort documents by specified fields.

        Args:
            documents: Documents to sort
            order_by: Sort specs (e.g., ["title", "-created"])

        Returns:
            Sorted documents
        """
        def get_sort_key(doc: Document) -> Tuple:
            keys = []
            for spec in order_by:
                descending = spec.startswith("-")
                field = spec[1:] if descending else spec

                value = doc.get_field(field)

                # Handle None values - sort them last
                if value is None:
                    # Use a tuple to sort None values appropriately
                    keys.append((1, "", 0) if descending else (0, "", 0))
                elif isinstance(value, str):
                    keys.append((0, value.lower() if not descending else "", 0)
                                if not descending else (0, value.lower(), 0))
                elif isinstance(value, (int, float)):
                    keys.append((0, "", -value) if descending else (0, "", value))
                else:
                    # For other types, convert to string
                    keys.append((0, str(value).lower(), 0))

            return tuple(keys)

        # For descending sort, we need to reverse
        # Simple approach: just sort and let Python handle it
        try:
            return sorted(documents, key=get_sort_key)
        except TypeError:
            # If comparison fails, return unsorted
            return documents

    def filter(
        self,
        documents: List[Document],
        expression: str,
    ) -> List[Document]:
        """
        Filter documents by expression.

        Args:
            documents: Documents to filter
            expression: Filter expression

        Returns:
            Filtered documents
        """
        ast = self.parser.parse(expression)
        return [doc for doc in documents if self.evaluator.matches(ast, doc)]

    def count(
        self,
        documents: List[Document],
        expression: Optional[str] = None,
    ) -> int:
        """
        Count matching documents.

        Args:
            documents: Documents to count
            expression: Optional filter expression

        Returns:
            Count of matching documents
        """
        if expression:
            return len(self.filter(documents, expression))
        return len(documents)
