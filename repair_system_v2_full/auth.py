
from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QPushButton, QMessageBox
from db import db

class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Вход')
        self.resize(300, 120)
        layout = QFormLayout(self)
        self.username = QLineEdit(); self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addRow('Пользователь', self.username)
        layout.addRow('Пароль', self.password)
        btn_login = QPushButton('Войти')
        btn_login.clicked.connect(self.try_login)
        layout.addRow(btn_login)
        self.result = None

    def try_login(self):
        user = self.username.text().strip()
        pwd = self.password.text()
        role = db.verify_user(user, pwd)
        if role:
            self.result = (user, role)
            self.accept()
        else:
            QMessageBox.warning(self, 'Ошибка', 'Неверные учётные данные')
