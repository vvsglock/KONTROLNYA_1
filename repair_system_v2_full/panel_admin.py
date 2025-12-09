
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QHBoxLayout, QPushButton, QDialog, QFormLayout, QLineEdit, QComboBox, QMessageBox
from db import db

class AdminPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.load_users()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel('Админ — управление пользователями'))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['ID', 'Пользователь', 'Роль'])
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton('Добавить пользователя')
        add_btn.clicked.connect(self.add_user)
        btn_layout.addWidget(add_btn)
        del_btn = QPushButton('Удалить пользователя')
        del_btn.clicked.connect(self.delete_user)
        btn_layout.addWidget(del_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_users(self):
        rows = db.list_users()
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(r[0])))
            self.table.setItem(row, 1, QTableWidgetItem(r[1]))
            self.table.setItem(row, 2, QTableWidgetItem(r[2]))

    def add_user(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Добавить пользователя')
        form = QFormLayout(dlg)
        username = QLineEdit(); password = QLineEdit(); role = QComboBox()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        role.addItems(['User','Operator','Master','Admin'])
        form.addRow('Пользователь', username); form.addRow('Пароль', password); form.addRow('Роль', role)
        btn = QPushButton('Создать')
        def create():
            ok = db.create_user(username.text().strip(), password.text(), role.currentText())
            if ok:
                QMessageBox.information(self, 'Готово', 'Пользователь создан')
                dlg.accept(); self.load_users()
            else:
                QMessageBox.warning(self, 'Ошибка', 'Пользователь с таким именем уже существует')
        btn.clicked.connect(create)
        form.addRow(btn)
        dlg.setLayout(form); dlg.exec()

    def delete_user(self):
        row = self.table.currentRow()
        if row<0:
            QMessageBox.warning(self, 'Внимание', 'Выберите пользователя')
            return
        uid = int(self.table.item(row,0).text())
        if QMessageBox.question(self, 'Удалить', 'Удалить пользователя?') == QMessageBox.StandardButton.Yes:
            db.delete_user(uid)
            self.load_users()
