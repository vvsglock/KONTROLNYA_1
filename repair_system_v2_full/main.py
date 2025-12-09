
import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QDialog
from auth import LoginDialog
from panel_user import UserPanel
from panel_operator import OperatorPanel
from panel_master import MasterPanel
from panel_admin import AdminPanel

class MainWindow(QMainWindow):
    def __init__(self, current_user, role):
        super().__init__()
        self.current_user = current_user
        self.role = role
        self.setWindowTitle(f'Система заявок — {self.current_user} ({self.role})')
        self.resize(1000, 700)
        tabs = QTabWidget()
        if self.role == 'User':
            tabs.addTab(UserPanel(self.current_user), 'Пользователь')
        elif self.role == 'Operator':
            tabs.addTab(OperatorPanel(self.current_user), 'Оператор')
        elif self.role == 'Master':
            tabs.addTab(MasterPanel(self.current_user), 'Мастер')
        elif self.role == 'Admin':
            tabs.addTab(UserPanel(self.current_user), 'Пользователь')
            tabs.addTab(OperatorPanel(self.current_user), 'Оператор')
            tabs.addTab(MasterPanel(self.current_user), 'Мастер')
            tabs.addTab(AdminPanel(), 'Админ')
        else:
            tabs.addTab(OperatorPanel(self.current_user), 'Оператор')
        self.setCentralWidget(tabs)

def main():
    app = QApplication(sys.argv)
    login = LoginDialog()
    if login.exec() == QDialog.DialogCode.Accepted and login.result:
        user, role = login.result
        window = MainWindow(user, role)
        window.show()
        sys.exit(app.exec())

if __name__ == '__main__':
    main()
