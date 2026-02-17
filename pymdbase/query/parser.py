"""
Query expression parser using Lark.

Supports:
- Comparison operators: =, !=, >, >=, <, <=
- Regex match: ~, !~
- Membership: IN, NOT IN
- Logical: AND, OR, NOT
- Parentheses for grouping
"""

import re
from typing import Any, List, Optional, Union

from lark import Lark, Transformer, Token, Tree

from pymdbase.core.errors import InvalidExpressionError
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


# Lark grammar for query expressions
QUERY_GRAMMAR = r"""
?start: or_expr

?or_expr: and_expr (OR and_expr)*

?and_expr: not_expr (AND not_expr)*

?not_expr: NOT not_expr
         | comparison

?comparison: value comp_op value           -> make_comparison
           | value IN LBRACKET value_list RBRACKET    -> in_expr
           | value NOT IN LBRACKET value_list RBRACKET -> not_in_expr
           | value TILDE pattern             -> regex_match
           | value NOT_TILDE pattern         -> regex_not_match
           | value                            -> pass_value

comp_op: EQ | NEQ | GT | GTE | LT | LTE

?value: literal
      | field_ref
      | function_call
      | LPAREN or_expr RPAREN

field_ref: IDENTIFIER (DOT IDENTIFIER)*

function_call: IDENTIFIER LPAREN [value (COMMA value)*] RPAREN

literal: STRING
       | NUMBER
       | BOOLEAN
       | NULL

pattern: STRING

value_list: value (COMMA value)*

// Terminals - keywords have higher priority than IDENTIFIER
EQ: "="
NEQ: "!="
GT: ">"
GTE: ">="
LT: "<"
LTE: "<="
TILDE: "~"
NOT_TILDE.3: "!~"
LPAREN: "("
RPAREN: ")"
LBRACKET: "["
RBRACKET: "]"
COMMA: ","
DOT: "."

STRING: /"[^"]*"/ | /'[^']*'/
NUMBER: /-?\d+\.?\d*/
BOOLEAN.2: /true/i | /false/i
NULL.2: /null/i

OR.2: /or/i | "||"
AND.2: /and/i | "&&"
NOT.2: /not/i | "!"
IN.2: /in/i

IDENTIFIER: /[a-zA-Z_][a-zA-Z0-9_]*/

%ignore /\s+/
"""


class QueryTransformer(Transformer):
    """Transform Lark parse tree to AST nodes."""

    def or_expr(self, items: List) -> ASTNode:
        """Transform OR expression."""
        # Filter out OR tokens, keeping only and_expr children
        children = [item for item in items if not isinstance(item, Token) or item.type != 'OR']
        if len(children) == 1:
            return children[0]
        result = children[0]
        for i in range(1, len(children)):
            result = BinaryOp(operator="OR", left=result, right=children[i])
        return result

    def and_expr(self, items: List) -> ASTNode:
        """Transform AND expression."""
        # Filter out AND tokens, keeping only not_expr children
        children = [item for item in items if not isinstance(item, Token) or item.type != 'AND']
        if len(children) == 1:
            return children[0]
        result = children[0]
        for i in range(1, len(children)):
            result = BinaryOp(operator="AND", left=result, right=children[i])
        return result

    def not_expr(self, items: List) -> ASTNode:
        """Transform NOT expression."""
        # Check if NOT token is present
        has_not = any(isinstance(item, Token) and item.type == 'NOT' for item in items)
        # Filter out NOT tokens to get the operand
        children = [item for item in items if not isinstance(item, Token) or item.type != 'NOT']
        if len(children) == 0:
            raise ValueError("Empty not_expr")
        operand = children[0]
        if has_not:
            return UnaryOp(operator="NOT", operand=operand)
        return operand

    def make_comparison(self, items: List) -> Comparison:
        """Transform comparison expression."""
        left, op, right = items[0], items[1], items[2]
        return Comparison(left=left, operator=str(op), right=right)

    def pass_value(self, items: List) -> ASTNode:
        """Pass through a single value."""
        return items[0]

    def comp_op(self, items: List) -> str:
        """Get comparison operator."""
        return str(items[0])

    def value(self, items: List) -> ASTNode:
        """Get value, handling parentheses."""
        # Filter out LPAREN and RPAREN tokens
        children = [item for item in items if not isinstance(item, Token) or item.type not in ('LPAREN', 'RPAREN')]
        if len(children) == 1:
            return children[0]
        return items[0]  # fallback

    def field_ref(self, items: List) -> FieldRef:
        """Transform field reference."""
        # Filter out DOT tokens, keeping only identifiers
        parts = [str(item) for item in items if not isinstance(item, Token) or item.type != 'DOT']
        name = ".".join(parts)
        return FieldRef(name=name, parts=parts)

    def function_call(self, items: List) -> FunctionCall:
        """Transform function call."""
        name = str(items[0])
        args = items[1:] if len(items) > 1 else []
        return FunctionCall(name=name, args=args)

    def literal(self, items: List) -> Literal:
        """Transform literal value."""
        value = items[0]
        if isinstance(value, Token):
            value_str = str(value)
            if value_str.lower() == "true":
                value = True
            elif value_str.lower() == "false":
                value = False
            elif value_str.lower() == "null":
                value = None
            elif value_str.startswith(('"', "'")):
                value = value_str[1:-1]
            else:
                # Try to parse as number
                try:
                    if "." in value_str:
                        value = float(value_str)
                    else:
                        value = int(value_str)
                except ValueError:
                    value = value_str
        # If value is already a processed type (str, int, float, bool, None), wrap it
        return Literal(value=value)

    def STRING(self, token: Token) -> str:
        """Parse string literal."""
        return token[1:-1]  # Remove quotes

    def NUMBER(self, token: Token) -> Union[int, float]:
        """Parse number literal."""
        value = str(token)
        if "." in value:
            return float(value)
        return int(value)

    def BOOLEAN(self, token: Token) -> bool:
        """Parse boolean literal."""
        return str(token).lower() == "true"

    def NULL(self, token: Token) -> None:
        """Parse null literal."""
        return None

    def pattern(self, items: List) -> str:
        """Get regex pattern."""
        return items[0]

    def regex_match(self, items: List) -> RegexMatch:
        """Transform regex match."""
        # items: [field, TILDE_token, pattern_string]
        field = items[0]
        pattern = items[2] if len(items) > 2 else items[1]
        return RegexMatch(field=field, pattern=pattern, negated=False)

    def regex_not_match(self, items: List) -> RegexMatch:
        """Transform regex not match."""
        # items: [field, NOT_TILDE_token, pattern_string]
        field = items[0]
        pattern = items[2] if len(items) > 2 else items[1]
        return RegexMatch(field=field, pattern=pattern, negated=True)

    def in_expr(self, items: List) -> InExpression:
        """Transform IN expression."""
        field = items[0]
        # Find the value list - it's the only list in items (after field_ref and tokens)
        values = None
        for item in items[1:]:
            if isinstance(item, list):
                values = item
                break
        if values is None:
            values = []
        return InExpression(field=field, values=values, negated=False)

    def not_in_expr(self, items: List) -> InExpression:
        """Transform NOT IN expression."""
        field = items[0]
        # Find the value list - it's the only list in items (after field_ref and tokens)
        values = None
        for item in items[1:]:
            if isinstance(item, list):
                values = item
                break
        if values is None:
            values = []
        return InExpression(field=field, values=values, negated=True)

    def value_list(self, items: List) -> List[ASTNode]:
        """Get value list, filtering out COMMA tokens."""
        return [item for item in items if not isinstance(item, Token) or item.type != 'COMMA']


class QueryParser:
    """
    Parses query expressions into AST.

    Example expressions:
        status = "published"
        priority > 3 AND status != "draft"
        tags IN ["python", "cli"]
        title ~ ".*test.*"
        NOT (status = "done" OR archived = true)
    """

    def __init__(self):
        """Initialize parser."""
        self._parser = Lark(
            QUERY_GRAMMAR,
            start="or_expr",
            parser="lalr",
            transformer=QueryTransformer(),
        )

    def parse(self, expression: str) -> ASTNode:
        """
        Parse expression string into AST.

        Args:
            expression: Query expression string

        Returns:
            AST root node

        Raises:
            InvalidExpressionError: If expression is invalid
        """
        if not expression or not expression.strip():
            raise InvalidExpressionError(
                "Empty expression",
                {"expression": expression},
            )

        try:
            result = self._parser.parse(expression.strip())
            return result
        except Exception as e:
            raise InvalidExpressionError(
                f"Failed to parse expression: {e}",
                {"expression": expression, "error": str(e)},
            )

    def validate(self, expression: str) -> bool:
        """
        Validate expression syntax.

        Args:
            expression: Query expression string

        Returns:
            True if valid, False otherwise
        """
        try:
            self.parse(expression)
            return True
        except InvalidExpressionError:
            return False
