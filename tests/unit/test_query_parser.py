"""Tests for query parser."""

import pytest
from pathlib import Path

from pymdbase.query.parser import QueryParser
from pymdbase.query.evaluator import QueryEvaluator
from pymdbase.query.ast_nodes import (
    Comparison,
    BinaryOp,
    UnaryOp,
    InExpression,
    RegexMatch,
    Literal,
    FieldRef,
)
from pymdbase.core.document import Document
from pymdbase.core.errors import InvalidExpressionError


class TestQueryParser:
    """Tests for query parser."""

    def setup_method(self):
        self.parser = QueryParser()

    def test_parse_simple_comparison(self):
        """Test parsing simple comparison."""
        ast = self.parser.parse('status = "published"')
        assert isinstance(ast, Comparison)
        assert ast.operator == "="
        assert isinstance(ast.left, FieldRef)
        assert isinstance(ast.right, Literal)
        assert ast.right.value == "published"

    def test_parse_numeric_comparison(self):
        """Test parsing numeric comparison."""
        ast = self.parser.parse("priority > 3")
        assert isinstance(ast, Comparison)
        assert ast.operator == ">"
        assert ast.right.value == 3

    def test_parse_and_expression(self):
        """Test parsing AND expression."""
        ast = self.parser.parse('status = "published" AND priority > 3')
        assert isinstance(ast, BinaryOp)
        assert ast.operator == "AND"
        assert isinstance(ast.left, Comparison)
        assert isinstance(ast.right, Comparison)

    def test_parse_or_expression(self):
        """Test parsing OR expression."""
        ast = self.parser.parse('status = "draft" OR status = "review"')
        assert isinstance(ast, BinaryOp)
        assert ast.operator == "OR"

    def test_parse_not_expression(self):
        """Test parsing NOT expression."""
        ast = self.parser.parse('NOT status = "deleted"')
        assert isinstance(ast, UnaryOp)
        assert ast.operator == "NOT"
        assert isinstance(ast.operand, Comparison)

    def test_parse_parentheses(self):
        """Test parsing parenthesized expression."""
        ast = self.parser.parse('(status = "a" OR status = "b") AND priority > 3')
        assert isinstance(ast, BinaryOp)
        assert ast.operator == "AND"

    def test_parse_in_expression(self):
        """Test parsing IN expression."""
        ast = self.parser.parse('status IN ["draft", "published"]')
        assert isinstance(ast, InExpression)
        assert ast.negated is False
        assert len(ast.values) == 2

    def test_parse_not_in_expression(self):
        """Test parsing NOT IN expression."""
        ast = self.parser.parse('status NOT IN ["deleted", "archived"]')
        assert isinstance(ast, InExpression)
        assert ast.negated is True

    def test_parse_regex_match(self):
        """Test parsing regex match."""
        ast = self.parser.parse('title ~ ".*test.*"')
        assert isinstance(ast, RegexMatch)
        assert ast.negated is False
        assert ast.pattern == ".*test.*"

    def test_parse_regex_not_match(self):
        """Test parsing regex not match."""
        ast = self.parser.parse('title !~ ".*spam.*"')
        assert isinstance(ast, RegexMatch)
        assert ast.negated is True

    def test_parse_boolean_literal(self):
        """Test parsing boolean literal."""
        ast = self.parser.parse("active = true")
        assert isinstance(ast, Comparison)
        assert ast.right.value is True

    def test_parse_null_literal(self):
        """Test parsing null literal."""
        ast = self.parser.parse("deleted = null")
        assert isinstance(ast, Comparison)
        assert ast.right.value is None

    def test_parse_nested_field(self):
        """Test parsing nested field reference."""
        ast = self.parser.parse("author.name = 'John'")
        assert isinstance(ast, Comparison)
        assert isinstance(ast.left, FieldRef)
        assert ast.left.name == "author.name"

    def test_invalid_expression_raises_error(self):
        """Test that invalid expression raises error."""
        with pytest.raises(InvalidExpressionError):
            self.parser.parse("status =")

    def test_empty_expression_raises_error(self):
        """Test that empty expression raises error."""
        with pytest.raises(InvalidExpressionError):
            self.parser.parse("")


class TestQueryEvaluator:
    """Tests for query evaluator."""

    def setup_method(self):
        self.parser = QueryParser()
        self.evaluator = QueryEvaluator()

    def make_doc(self, **frontmatter) -> Document:
        """Helper to create test documents."""
        return Document(
            path=Path("test.md"),
            frontmatter=frontmatter,
        )

    def test_evaluate_string_equality(self):
        """Test string equality comparison."""
        ast = self.parser.parse('status = "published"')
        doc = self.make_doc(status="published")
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(status="draft")
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_numeric_comparison(self):
        """Test numeric comparison."""
        ast = self.parser.parse("priority > 3")
        doc = self.make_doc(priority=5)
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(priority=2)
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_and_expression(self):
        """Test AND expression."""
        ast = self.parser.parse('status = "published" AND priority > 3')
        doc = self.make_doc(status="published", priority=5)
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(status="published", priority=2)
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_or_expression(self):
        """Test OR expression."""
        ast = self.parser.parse('status = "draft" OR status = "review"')
        doc = self.make_doc(status="draft")
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(status="published")
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_not_expression(self):
        """Test NOT expression."""
        ast = self.parser.parse('NOT status = "deleted"')
        doc = self.make_doc(status="published")
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(status="deleted")
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_in_expression(self):
        """Test IN expression."""
        ast = self.parser.parse('status IN ["draft", "published"]')
        doc = self.make_doc(status="draft")
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(status="review")
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_regex_match(self):
        """Test regex match."""
        ast = self.parser.parse('title ~ ".*test.*"')
        doc = self.make_doc(title="This is a test")
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(title="No match here")
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_null_field(self):
        """Test comparison with null field."""
        ast = self.parser.parse("deleted = null")
        doc = self.make_doc(deleted=None)
        assert self.evaluator.matches(ast, doc) is True

        doc2 = self.make_doc(deleted=False)
        assert self.evaluator.matches(ast, doc2) is False

    def test_evaluate_missing_field(self):
        """Test comparison with missing field."""
        ast = self.parser.parse("missing = null")
        doc = self.make_doc()
        assert self.evaluator.matches(ast, doc) is True
