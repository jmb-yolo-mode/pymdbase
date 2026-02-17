"""
AST node definitions for query expressions.
"""

from dataclasses import dataclass
from typing import Any, List, Optional, Union
from abc import ABC, abstractmethod


@dataclass
class ASTNode(ABC):
    """Base class for AST nodes."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Convert node to dictionary representation."""
        pass


@dataclass
class Literal(ASTNode):
    """Literal value (string, number, boolean, null)."""
    value: Any

    def to_dict(self) -> dict:
        return {"type": "literal", "value": self.value}


@dataclass
class FieldRef(ASTNode):
    """Reference to a document field."""
    name: str
    parts: List[str]

    def to_dict(self) -> dict:
        return {"type": "field", "name": self.name, "parts": self.parts}


@dataclass
class FunctionCall(ASTNode):
    """Function call expression."""
    name: str
    args: List[ASTNode]

    def to_dict(self) -> dict:
        return {
            "type": "function",
            "name": self.name,
            "args": [arg.to_dict() for arg in self.args],
        }


@dataclass
class Comparison(ASTNode):
    """Comparison expression (field op value)."""
    left: ASTNode
    operator: str
    right: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "comparison",
            "operator": self.operator,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
        }


@dataclass
class InExpression(ASTNode):
    """IN/NOT IN expression."""
    field: ASTNode
    values: List[ASTNode]
    negated: bool = False

    def to_dict(self) -> dict:
        return {
            "type": "in",
            "negated": self.negated,
            "field": self.field.to_dict(),
            "values": [v.to_dict() for v in self.values],
        }


@dataclass
class RegexMatch(ASTNode):
    """Regex match expression (~ or !~)."""
    field: ASTNode
    pattern: str
    negated: bool = False

    def to_dict(self) -> dict:
        return {
            "type": "regex",
            "negated": self.negated,
            "field": self.field.to_dict(),
            "pattern": self.pattern,
        }


@dataclass
class BinaryOp(ASTNode):
    """Binary logical operation (AND, OR)."""
    operator: str
    left: ASTNode
    right: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "binary",
            "operator": self.operator,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
        }


@dataclass
class UnaryOp(ASTNode):
    """Unary logical operation (NOT)."""
    operator: str
    operand: ASTNode

    def to_dict(self) -> dict:
        return {
            "type": "unary",
            "operator": self.operator,
            "operand": self.operand.to_dict(),
        }


# Type alias for expression nodes
Expression = Union[Comparison, InExpression, RegexMatch, BinaryOp, UnaryOp]
