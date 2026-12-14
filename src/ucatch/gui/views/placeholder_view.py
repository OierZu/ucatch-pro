from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class PlaceholderView(QWidget):
    def __init__(self, title: str) -> None:
        super().__init__()
        QVBoxLayout(self).addWidget(QLabel(f"{title} - under construction"))
