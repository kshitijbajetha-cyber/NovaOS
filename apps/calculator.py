"""
NovaOS - Calculator.

A working calculator with mouse and keyboard support. Expressions are
evaluated with Python's ast module (safe), never with eval().
"""

import ast
import math
import operator
import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

from apps.base_app import BaseApp

# Only these maths operations are allowed
_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval(expression):
    """Calculate a text expression like '2+3*4' safely."""
    tree = ast.parse(expression, mode="eval")
    return _evaluate(tree.body)


def _evaluate(node):
    """Walk through the parsed expression and calculate it."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
    elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        return _BINARY_OPERATORS[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("Unsupported expression")


def format_number(value):
    """Turn a result into clean text: 5.0 -> '5', 0.30000000000000004 -> '0.3'."""
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.10g}"


STYLE = """
    #calculator { background-color: #1c1c2b; }
    #calcHistory { color: #8a8aa0; font-size: 13px; background: transparent; }
    #calcDisplay {
        color: white; font-size: 32px; font-weight: bold;
        background: transparent;
    }
    QPushButton {
        border: none; border-radius: 12px; font-size: 18px; min-height: 48px;
    }
    QPushButton[kind="num"] { background-color: #2a2a3d; color: white; }
    QPushButton[kind="num"]:hover { background-color: #34344c; }
    QPushButton[kind="func"] { background-color: #3a3a52; color: #89b4fa; }
    QPushButton[kind="func"]:hover { background-color: #45456a; }
    QPushButton[kind="op"] { background-color: #4c3d8f; color: white; }
    QPushButton[kind="op"]:hover { background-color: #5d4cab; }
    QPushButton[kind="equals"] {
        background-color: #89b4fa; color: #1c1c2b; font-weight: bold;
    }
    QPushButton[kind="equals"]:hover { background-color: #b4befe; }
"""


class Calculator(BaseApp):
    """The Calculator application."""

    APP_ID = "calculator"
    TITLE = "Calculator"
    SYMBOL = "🧮"
    DEFAULT_SIZE = (320, 450)
    RESIZABLE = False

    # (text on button, row, column, style kind)
    BUTTONS = [
        ("C", 0, 0, "func"), ("⌫", 0, 1, "func"), ("%", 0, 2, "func"), ("÷", 0, 3, "op"),
        ("7", 1, 0, "num"), ("8", 1, 1, "num"), ("9", 1, 2, "num"), ("×", 1, 3, "op"),
        ("4", 2, 0, "num"), ("5", 2, 1, "num"), ("6", 2, 2, "num"), ("−", 2, 3, "op"),
        ("1", 3, 0, "num"), ("2", 3, 1, "num"), ("3", 3, 2, "num"), ("+", 3, 3, "op"),
        ("±", 4, 0, "func"), ("0", 4, 1, "num"), (".", 4, 2, "num"), ("=", 4, 3, "equals"),
    ]

    # Button symbol -> symbol used inside the expression
    SYMBOL_TO_OPERATOR = {"÷": "/", "×": "*", "−": "-", "+": "+"}

    # Computer keyboard keys -> button symbols
    KEY_MAP = {
        Qt.Key_Plus: "+",
        Qt.Key_Minus: "−",
        Qt.Key_Asterisk: "×",
        Qt.Key_Slash: "÷",
        Qt.Key_Period: ".",
        Qt.Key_Percent: "%",
        Qt.Key_Return: "=",
        Qt.Key_Enter: "=",
        Qt.Key_Equal: "=",
        Qt.Key_Backspace: "⌫",
        Qt.Key_Delete: "C",
        Qt.Key_C: "C",
    }

    MAX_LENGTH = 30   # longest expression allowed

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("calculator")
        self.setFocusPolicy(Qt.StrongFocus)  # needed to receive keyboard keys
        self.setStyleSheet(STYLE)

        # The calculator's memory
        self.expression = ""         # what the user typed, e.g. "12+3*4"
        self.history = ""            # small text above, e.g. "12+3 ="
        self.error_text = ""         # shown instead of the number after an error
        self.just_evaluated = False  # True right after pressing "="

        self._build_ui()
        self._refresh_display()

    # ---------- Building the screen ----------

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(8)

        self.history_label = QLabel("")
        self.history_label.setObjectName("calcHistory")
        self.history_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.history_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        self.display_label = QLabel("0")
        self.display_label.setObjectName("calcDisplay")
        self.display_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.display_label.setMinimumHeight(56)
        self.display_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        layout.addWidget(self.history_label)
        layout.addWidget(self.display_label)

        grid = QGridLayout()
        grid.setSpacing(8)
        for text, row, column, kind in self.BUTTONS:
            button = QPushButton(text)
            button.setProperty("kind", kind)
            button.setCursor(Qt.PointingHandCursor)
            button.setFocusPolicy(Qt.NoFocus)  # keeps keyboard focus on the window
            button.clicked.connect(lambda checked=False, key=text: self.on_key(key))
            grid.addWidget(button, row, column)
        for row in range(5):
            grid.setRowStretch(row, 1)
        layout.addLayout(grid, 1)

    # ---------- Handling a key press (mouse or keyboard) ----------

    def on_key(self, key):
        """Every button and every keyboard key ends up here."""
        if self.error_text:
            self.error_text = ""
            self.history = ""

        if key in "0123456789.":
            self._press_number(key)
        elif key in self.SYMBOL_TO_OPERATOR:
            self._press_operator(self.SYMBOL_TO_OPERATOR[key])
        elif key == "=":
            self.calculate()
        elif key == "C":
            self.clear()
        elif key == "⌫":
            self.backspace()
        elif key == "%":
            self._transform(lambda value: value / 100)
        elif key == "±":
            self._transform(lambda value: -value)

        self._refresh_display()

    def _press_number(self, char):
        # After a result, typing a number starts a new calculation
        if self.just_evaluated:
            self.expression = ""
            self.history = ""
            self.just_evaluated = False

        if len(self.expression) >= self.MAX_LENGTH:
            return

        # The number currently being typed (the digits after the last operator)
        current = re.search(r"[0-9.]*$", self.expression).group()

        if char == ".":
            if "." in current:
                return                       # only one dot per number
            self.expression += "0." if current == "" else "."
        elif current == "0":
            self.expression = self.expression[:-1] + char   # 05 -> 5
        else:
            self.expression += char

    def _press_operator(self, op):
        # After a result, an operator continues from that result
        if self.just_evaluated:
            self.just_evaluated = False
            self.history = ""

        if self.expression == "":
            if op == "-":
                self.expression = "-"        # allow a negative first number
            return
        if self.expression == "-":
            return
        if len(self.expression) >= self.MAX_LENGTH:
            return

        if self.expression[-1] in "+-*/":
            self.expression = self.expression[:-1] + op   # replace the operator
        else:
            self.expression += op

    def calculate(self):
        """Work out the answer (the = button)."""
        if self.expression == "" or self.just_evaluated:
            return
        value, text = self._current_value()
        if value is None:
            return
        self.history = self._pretty(text) + " ="
        self.expression = format_number(value)
        self.just_evaluated = True

    def _transform(self, function):
        """Apply % or +/- to the current value."""
        if self.expression == "":
            return
        value, _ = self._current_value()
        if value is None:
            return
        self.expression = format_number(function(value))
        self.history = ""
        self.just_evaluated = True

    def clear(self):
        self.expression = ""
        self.history = ""
        self.just_evaluated = False

    def backspace(self):
        self.expression = self.expression[:-1]
        self.history = ""
        self.just_evaluated = False

    # ---------- Maths and display helpers ----------

    def _current_value(self):
        """Evaluate the expression. Returns (value, text) or (None, None) on error."""
        text = self.expression
        while text and text[-1] in "+-*/":   # ignore a trailing operator
            text = text[:-1]

        try:
            if text == "":
                raise ValueError("Empty expression")
            value = safe_eval(text)
            if not math.isfinite(value):
                raise OverflowError("Result too large")
        except ZeroDivisionError:
            self._show_error("Cannot divide by zero")
            return None, None
        except (ValueError, SyntaxError, OverflowError):
            self._show_error("Invalid expression")
            return None, None
        return value, text

    def _show_error(self, message):
        self.expression = ""
        self.just_evaluated = False
        self.error_text = "Error"
        self.history = message

    @staticmethod
    def _pretty(text):
        """Show × ÷ − instead of * / -."""
        return text.replace("*", "×").replace("/", "÷").replace("-", "−")

    def _refresh_display(self):
        text = self.error_text or self._pretty(self.expression) or "0"
        if len(text) > 13:
            text = "…" + text[-12:]          # long expressions show their end
        self.display_label.setText(text)
        self.history_label.setText(self.history)

    # ---------- Keyboard support ----------

    def keyPressEvent(self, event):
        text = event.text()
        key = event.key()

        if len(text) == 1 and text in "0123456789":
            self.on_key(text)
        elif key in self.KEY_MAP:
            self.on_key(self.KEY_MAP[key])
        else:
            super().keyPressEvent(event)