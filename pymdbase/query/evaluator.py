"""
Query expression evaluator.

Evaluates AST nodes against documents.
"""

import re
from typing import Any, Callable, Dict, List, Optional

from pymdbase.core.document import Document
from pymdbase.core.errors import (
    ExpressionTypeError,
    UnknownFunctionError,
    WrongArgumentCountError,
)
from pymdbase.query.ast_nodes import (
    ASTNode,
    Literal,
    FieldRef,
    FunctionCall,
    Comparison,
    InExpression,
    RegexMatch,
    BinaryOp,
    UnaryOp,
)


# Built-in functions
BUILTIN_FUNCTIONS: Dict[str, Callable] = {
    "len": lambda x: len(x) if hasattr(x, "__len__") else 0,
    "lower": lambda x: str(x).lower() if x is not None else "",
    "upper": lambda x: str(x).upper() if x is not None else "",
    "trim": lambda x: str(x).strip() if x is not None else "",
    "abs": lambda x: abs(x) if isinstance(x, (int, float)) else 0,
    "int": lambda x: int(x) if x is not None else 0,
    "float": lambda x: float(x) if x is not None else 0.0,
    "str": lambda x: str(x) if x is not None else "",
    "bool": lambda x: bool(x) if x is not None else False,
    "coalesce": lambda *args: next((a for a in args if a is not None), None),
    "year": lambda x: x.year if hasattr(x, "year") else 0,
    "month": lambda x: x.month if hasattr(x, "month") else 0,
    "day": lambda x: x.day if hasattr(x, "day") else 0,
}


class QueryEvaluator:
    """
    Evaluates expressions against documents.

    Supports:
    - Field access (including nested fields)
    - Literals (strings, numbers, booleans, null)
    - Comparisons (=, !=, >, >=, <, <=)
    - Regex match (~, !~)
    - IN / NOT IN
    - Logical operators (AND, OR, NOT)
    - Built-in functions
    """

    def __init__(self, custom_functions: Optional[Dict[str, Callable]] = None):
        """
        Initialize evaluator.

        Args:
            custom_functions: Optional custom functions to add
        """
        self.functions = dict(BUILTIN_FUNCTIONS)
        if custom_functions:
            self.functions.update(custom_functions)

    def evaluate(self, node: ASTNode, doc: Document) -> Any:
        """
        Evaluate an AST node with document context.

        Args:
            node: AST node to evaluate
            doc: Document to evaluate against

        Returns:
            Evaluation result (typically boolean for filter expressions)
        """
        if isinstance(node, Literal):
            return node.value

        elif isinstance(node, FieldRef):
            return self._evaluate_field_ref(node, doc)

        elif isinstance(node, FunctionCall):
            return self._evaluate_function(node, doc)

        elif isinstance(node, Comparison):
            return self._evaluate_comparison(node, doc)

        elif isinstance(node, InExpression):
            return self._evaluate_in(node, doc)

        elif isinstance(node, RegexMatch):
            return self._evaluate_regex(node, doc)

        elif isinstance(node, BinaryOp):
            return self._evaluate_binary_op(node, doc)

        elif isinstance(node, UnaryOp):
            return self._evaluate_unary_op(node, doc)

        else:
            raise ExpressionTypeError(
                f"Unknown node type: {type(node).__name__}",
                {"node_type": type(node).__name__},
            )

    def _evaluate_field_ref(self, node: FieldRef, doc: Document) -> Any:
        """Evaluate field reference."""
        return doc.get_field(node.name)

    def _evaluate_function(self, node: FunctionCall, doc: Document) -> Any:
        """Evaluate function call."""
        if node.name not in self.functions:
            raise UnknownFunctionError(
                f"Unknown function: {node.name}",
                {"function": node.name},
            )

        func = self.functions[node.name]

        # Evaluate arguments
        args = [self.evaluate(arg, doc) for arg in node.args]

        # Check argument count
        import inspect
        sig = inspect.signature(func)
        min_args = sum(
            1 for p in sig.parameters.values()
            if p.default == inspect.Parameter.empty
            and p.kind != inspect.Parameter.VAR_POSITIONAL
        )
        max_args = len(sig.parameters)

        if len(args) < min_args or (max_args != float("inf") and len(args) > max_args):
            # Allow for *args
            has_varargs = any(
                p.kind == inspect.Parameter.VAR_POSITIONAL
                for p in sig.parameters.values()
            )
            if not has_varargs and len(args) != min_args:
                raise WrongArgumentCountError(
                    f"Function {node.name} expects {min_args} arguments, got {len(args)}",
                    {"function": node.name, "expected": min_args, "actual": len(args)},
                )

        return func(*args)

    def _evaluate_comparison(self, node: Comparison, doc: Document) -> bool:
        """Evaluate comparison expression."""
        left = self.evaluate(node.left, doc)
        right = self.evaluate(node.right, doc)

        op = node.operator

        # Handle null comparisons
        if left is None or right is None:
            if op == "=":
                return left is None and right is None
            elif op == "!=":
                return not (left is None and right is None)
            else:
                # Ordering comparisons with null
                return False

        # Type coercion for comparisons
        if isinstance(left, str) and isinstance(right, (int, float)):
            try:
                left = float(left) if "." in left else int(left)
            except ValueError:
                pass
        elif isinstance(right, str) and isinstance(left, (int, float)):
            try:
                right = float(right) if "." in right else int(right)
            except ValueError:
                pass

        # Perform comparison
        try:
            if op == "=":
                return left == right
            elif op == "!=":
                return left != right
            elif op == ">":
                return left > right
            elif op == ">=":
                return left >= right
            elif op == "<":
                return left < right
            elif op == "<=":
                return left <= right
            else:
                raise ExpressionTypeError(
                    f"Unknown operator: {op}",
                    {"operator": op},
                )
        except TypeError as e:
            raise ExpressionTypeError(
                f"Type error in comparison: {e}",
                {"left_type": type(left).__name__, "right_type": type(right).__name__},
            )

    def _evaluate_in(self, node: InExpression, doc: Document) -> bool:
        """Evaluate IN expression."""
        field_value = self.evaluate(node.field, doc)
        values = [self.evaluate(v, doc) for v in node.values]

        result = field_value in values
        return not result if node.negated else result

    def _evaluate_regex(self, node: RegexMatch, doc: Document) -> bool:
        """Evaluate regex match."""
        field_value = self.evaluate(node.field, doc)

        if field_value is None:
            return False

        field_str = str(field_value)

        try:
            pattern = re.compile(node.pattern, re.IGNORECASE)
            result = bool(pattern.search(field_str))
        except re.error as e:
            raise ExpressionTypeError(
                f"Invalid regex pattern: {e}",
                {"pattern": node.pattern, "error": str(e)},
            )

        return not result if node.negated else result

    def _evaluate_binary_op(self, node: BinaryOp, doc: Document) -> bool:
        """Evaluate binary logical operation."""
        if node.operator == "AND":
            # Short-circuit evaluation
            left = self.evaluate(node.left, doc)
            if not left:
                return False
            return bool(self.evaluate(node.right, doc))

        elif node.operator == "OR":
            # Short-circuit evaluation
            left = self.evaluate(node.left, doc)
            if left:
                return True
            return bool(self.evaluate(node.right, doc))

        else:
            raise ExpressionTypeError(
                f"Unknown binary operator: {node.operator}",
                {"operator": node.operator},
            )

    def _evaluate_unary_op(self, node: UnaryOp, doc: Document) -> bool:
        """Evaluate unary logical operation."""
        if node.operator == "NOT":
            return not self.evaluate(node.operand, doc)
        else:
            raise ExpressionTypeError(
                f"Unknown unary operator: {node.operator}",
                {"operator": node.operator},
            )

    def matches(self, node: ASTNode, doc: Document) -> bool:
        """
        Check if document matches expression.

        Args:
            node: AST node (should be a boolean expression)
            doc: Document to check

        Returns:
            True if document matches
        """
        result = self.evaluate(node, doc)
        return bool(result)
