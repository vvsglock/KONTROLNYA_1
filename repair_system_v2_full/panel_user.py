
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QHBoxLayout, QPushButton, QTextEdit, QFileDialog, QMessageBox, QDialog, QFormLayout, QLineEdit
from PyQt6.QtCore import QTimer
import os
from db import db

class UserPanel(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.setup_ui()
        self.load_requests()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel('Ваши заявки:'))
        self.request_list = QListWidget()
        self.request_list.itemClicked.connect(self.show_request)
        layout.addWidget(self.request_list)

        btn_layout = QHBoxLayout()
        new_btn = QPushButton('Создать заявку')
        new_btn.clicked.connect(self.create_request)
        btn_layout.addWidget(new_btn)

        attach_btn = QPushButton('Прикрепить файл')
        attach_btn.clicked.connect(self.attach_file)
        btn_layout.addWidget(attach_btn)

        layout.addLayout(btn_layout)

        layout.addWidget(QLabel('Информация и переписка:'))
        self.info = QTextEdit()
        layout.addWidget(self.info)

        self.setLayout(layout)

        self.timer = QTimer()
        self.timer.timeout.connect(self.check_status_updates)
        self.timer.start(5000)
        self.last_seen_status = {}

    def load_requests(self):
        rows = db.fetch_requests(where_clause='created_by=%s', params=(self.current_user,))
        self.request_list.clear()
        for r in rows:
            item_text = f"#{r[0]} — {r[1]} | {r[2]} {r[3]} | Статус: {r[5]}"
            self.request_list.addItem(item_text)
            self.last_seen_status[r[0]] = r[5]

    def show_request(self, item):
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        req = db.get_request(req_id)
        msgs = db.fetch_messages(req_id)
        attachments = db.fetch_attachments(req_id)
        assignments = db.fetch_assignments(req_id)

        details = f"ID: {req[0]}\nКлиент: {req[1]}\nТелефон: {req[3]}\nУстройство: {req[4]} {req[5]}\nПроблема: {req[6]}\nСтатус: {req[7]}\nПриоритет: {req[8]}\nТип: {req[9]}\nСоздано: {req[10]}\n\n"
        details += 'Назначено:\n'
        for a in assignments:
            details += f" - {a[0]} ({a[1]})\n"
        details += '\nПереписка:\n'
        for m in msgs:
            details += f"[{m[2]}] {m[0]}: {m[1]}\n"
        details += '\nВложенные файлы:\n'
        for att in attachments:
            details += f" - {att[1]} (загружил: {att[2]})\n"

        self.info.setPlainText(details)

    def create_request(self):
        dlg = QDialog(self)
        dlg.setWindowTitle('Создать заявку')
        form = QFormLayout(dlg)
        name = QLineEdit(); phone = QLineEdit(); dtype = QLineEdit(); model = QLineEdit(); problem = QLineEdit()
        name.setText(self.current_user)
        form.addRow('ФИО', name); form.addRow('Телефон', phone); form.addRow('Тип устройства', dtype); form.addRow('Модель', model); form.addRow('Проблема', problem)
        btn = QPushButton('Сохранить')
        def save():
            nid = db.insert_request(name.text(), self.current_user, phone.text(), dtype.text(), model.text(), problem.text())
            QMessageBox.information(self, 'Готово', f'Заявка #{nid} создана')
            dlg.accept()
            self.load_requests()
        btn.clicked.connect(save)
        form.addRow(btn)
        dlg.setLayout(form)
        dlg.exec()

    def attach_file(self):
        item = self.request_list.currentItem()
        if not item:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        file_path, _ = QFileDialog.getOpenFileName(self, 'Выберите файл')
        if file_path:
            uploads_dir = os.path.join(os.getcwd(), 'uploads')
            os.makedirs(uploads_dir, exist_ok=True)
            fname = os.path.basename(file_path)
            dest = os.path.join(uploads_dir, fname)
            try:
                with open(file_path, 'rb') as rf, open(dest, 'wb') as wf:
                    wf.write(rf.read())
                db.add_attachment(req_id, dest, self.current_user)
                QMessageBox.information(self, 'Готово', 'Файл прикреплён')
            except Exception as e:
                QMessageBox.warning(self, 'Ошибка', f'Не удалось прикрепить файл: {e}')

    def check_status_updates(self):
        rows = db.fetch_requests(where_clause='created_by=%s', params=(self.current_user,))
        for r in rows:
            rid = r[0]; status = r[5]
            if rid in self.last_seen_status and self.last_seen_status[rid] != status:
                QMessageBox.information(self, 'Оповещение', f'Заявка #{rid} изменила статус: {status}')
                self.last_seen_status[rid] = status
        self.load_requests()
