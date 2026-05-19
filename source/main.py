import sys
import math
import re
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLineEdit, QLabel, QPushButton, QListWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QKeyEvent

class Calculator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.memory = 0.0
        self.last_result = "0"
        self.history = []
        self._compile_patterns()
        self.init_ui()

    def _compile_patterns(self):
        self.percent_pattern = re.compile(r'(\d+(?:\.\d+)?)%')
        self.factorial_pattern1 = re.compile(r'(\d+(?:\.\d+)?)!')
        self.factorial_pattern2 = re.compile(r'\(([^()]+)\)!')

    def init_ui(self):
        self.setWindowTitle("Calculator")
        self.setMinimumSize(460, 620)
        self.setStyleSheet(self._style())

        central = QWidget()
        self.setCentralWidget(central)
        main = QVBoxLayout(central)
        main.setSpacing(8)

        # display
        self.exp = QLineEdit()
        self.exp.setPlaceholderText("Enter expression...")
        self.exp.setFont(QFont("Segoe UI", 18))
        self.exp.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.exp.returnPressed.connect(self.calculate)
        main.addWidget(self.exp)

        self.result = QLabel("0")
        self.result.setFont(QFont("Segoe UI", 14))
        self.result.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.result.setStyleSheet("color: #4caf50; padding: 4px;")
        main.addWidget(self.result)

        # memory row
        mem_row = QHBoxLayout()
        for text, slot in [("MC", self.mc), ("MR", self.mr), ("M+", self.mplus),
                           ("M-", self.mminus), ("MS", self.ms), ("C", self.clear_all),
                           ("CE", self.clear_entry), ("⌫", self.backspace)]:
            btn = QPushButton(text)
            btn.setFixedHeight(38)
            btn.clicked.connect(slot)
            mem_row.addWidget(btn)
        main.addLayout(mem_row)

        # scientific buttons
        sci_grid = QGridLayout()
        sci_grid.setSpacing(6)
        sci_funcs = ["sin", "cos", "tan", "log", "ln", "√", "x²", "xʸ", "π", "e", "!", "±"]
        for i, f in enumerate(sci_funcs):
            btn = QPushButton(f)
            btn.setFixedHeight(45)
            btn.clicked.connect(lambda _, t=f: self.sci_click(t))
            sci_grid.addWidget(btn, i // 4, i % 4)
        main.addLayout(sci_grid)

        # numeric & operators
        num_grid = QGridLayout()
        num_grid.setSpacing(6)
        keys = [
            "7", "8", "9", "/",
            "4", "5", "6", "*",
            "1", "2", "3", "-",
            "0", "00", ".", "+",
            "(", ")", "%", "="
        ]
        row, col = 0, 0
        for k in keys:
            btn = QPushButton(k)
            btn.setFixedHeight(55)
            if k == "=":
                btn.setStyleSheet("background: #2c7da0; color: white;")
                btn.clicked.connect(self.calculate)
            elif k in ("/", "*", "-", "+"):
                btn.setStyleSheet("background: #3a5a40; color: white;")
                btn.clicked.connect(lambda _, t=k: self.insert(t))
            else:
                btn.clicked.connect(lambda _, t=k: self.insert(t))
            num_grid.addWidget(btn, row, col)
            col += 1
            if col > 3:
                col = 0
                row += 1
        main.addLayout(num_grid)

        # history
        main.addWidget(QLabel("History"))
        self.hist_list = QListWidget()
        self.hist_list.setMaximumHeight(120)
        main.addWidget(self.hist_list)
        clear_hist = QPushButton("Clear history")
        clear_hist.clicked.connect(self.clear_history)
        main.addWidget(clear_hist)

        # Ans button
        ans_btn = QPushButton("Ans")
        ans_btn.clicked.connect(self.insert_ans)
        main.addWidget(ans_btn)

    def insert(self, text):
        self.exp.insert(text)
        self.exp.setFocus()

    def sci_click(self, func):
        if func == "x²":
            self.insert("**2")
        elif func == "xʸ":
            self.insert("**")
        elif func == "√":
            self.insert("sqrt(")
        elif func == "π":
            self.insert("π")
        elif func == "e":
            self.insert("e")
        elif func == "!":
            self.insert("factorial(")
        elif func == "±":
            self.negate()
        else:
            self.insert(f"{func}(")

    def negate(self):
        text = self.exp.text()
        pos = self.exp.cursorPosition()
        left = text[:pos]
        m = re.search(r'(\d+(?:\.\d+)?)$', left)
        if m:
            s, e = m.start(), m.end()
            num = m.group(1)
            if left[s-1:s] == '-':
                new_left = left[:s-1] + num
            else:
                new_left = left[:s] + '-' + num
            new_text = new_left + text[pos:]
            self.exp.setText(new_text)
            self.exp.setCursorPosition(s + (len(num) if left[s-1:s] == '-' else len(num)+1))
        else:
            self.insert("(-")

    def calculate(self):
        expr = self.exp.text().strip()
        if not expr:
            return
        res = self.evaluate(expr)
        if res != "Error":
            self.result.setText(res)
            self.last_result = res
            self.history.append(f"{expr} = {res}")
            self.hist_list.addItem(self.history[-1])
            self.hist_list.scrollToBottom()
            self.exp.setText(res)
        else:
            self.result.setText("Error")

    def evaluate(self, expr):
        expr = expr.replace("ans", self.last_result).replace("Ans", self.last_result)
        expr = expr.replace("π", "math.pi").replace("pi", "math.pi")
        expr = expr.replace("e", "math.e")
        expr = expr.replace("^", "**")
        expr = expr.replace("×", "*").replace("÷", "/")

        expr = self.percent_pattern.sub(r'(\1/100)', expr)
        expr = self.factorial_pattern1.sub(r'math.factorial(\1)', expr)
        expr = self.factorial_pattern2.sub(r'math.factorial(\1)', expr)

        safe_dict = {
            "__builtins__": None,
            "math": math,
            "factorial": math.factorial,
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "asin": math.asin, "acos": math.acos, "atan": math.atan,
            "sqrt": math.sqrt, "log": math.log10, "ln": math.log,
            "pi": math.pi, "e": math.e, "abs": abs, "round": round,
        }
        try:
            res = eval(expr, safe_dict)
            if isinstance(res, float):
                res = round(res, 10)
                if res.is_integer():
                    res = int(res)
            return str(res)
        except Exception:
            return "Error"

    def clear_all(self):
        self.exp.clear()
        self.result.setText("0")
        self.exp.setFocus()

    def clear_entry(self):
        self.exp.clear()
        self.exp.setFocus()

    def backspace(self):
        self.exp.backspace()
        self.exp.setFocus()

    def insert_ans(self):
        self.insert("ans")

    def ms(self):
        try:
            self.memory = float(self.exp.text() or "0")
        except:
            self.memory = 0.0

    def mr(self):
        self.insert(str(self.memory))

    def mplus(self):
        try:
            self.memory += float(self.exp.text() or "0")
        except:
            pass

    def mminus(self):
        try:
            self.memory -= float(self.exp.text() or "0")
        except:
            pass

    def mc(self):
        self.memory = 0.0

    def clear_history(self):
        self.history.clear()
        self.hist_list.clear()

    def keyPressEvent(self, e: QKeyEvent):
        key = e.key()
        if key in (Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3,
                   Qt.Key.Key_4, Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7,
                   Qt.Key.Key_8, Qt.Key.Key_9):
            self.insert(e.text())
        elif key == Qt.Key.Key_Period:
            self.insert(".")
        elif key == Qt.Key.Key_Plus:
            self.insert("+")
        elif key == Qt.Key.Key_Minus:
            self.insert("-")
        elif key == Qt.Key.Key_Asterisk:
            self.insert("*")
        elif key == Qt.Key.Key_Slash:
            self.insert("/")
        elif key == Qt.Key.Key_ParenLeft:
            self.insert("(")
        elif key == Qt.Key.Key_ParenRight:
            self.insert(")")
        elif key == Qt.Key.Key_AsciiCircum:
            self.insert("^")
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.calculate()
        elif key == Qt.Key.Key_Backspace:
            self.backspace()
        elif key == Qt.Key.Key_Escape:
            self.clear_all()
        elif key == Qt.Key.Key_Delete:
            self.clear_entry()
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_M:
                self.ms()
            elif key == Qt.Key.Key_R:
                self.mr()
            elif key == Qt.Key.Key_C:
                self.mc()
        e.accept()

    def _style(self):
        return """
        QMainWindow { background: #1e1e2e; }
        QLineEdit {
            background: #2d2d3a; border: 1px solid #3d3d5c;
            border-radius: 6px; padding: 6px; color: white;
            font-size: 18px;
        }
        QLabel { color: #ccc; }
        QPushButton {
            background: #2c2c3a; color: #f0f0f0; border: none;
            border-radius: 6px; font-size: 14px; font-weight: bold;
        }
        QPushButton:hover { background: #3a3a4e; }
        QPushButton:pressed { background: #1f1f2c; }
        QListWidget {
            background: #2d2d3a; border: 1px solid #3d3d5c;
            border-radius: 4px; color: #ddd;
        }
        """

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = Calculator()
    win.show()
    sys.exit(app.exec())