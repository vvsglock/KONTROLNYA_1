
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QMessageBox, QHBoxLayout, QPushButton, QFileDialog, QInputDialog, QDialog, QTextEdit
import os
from db import db

class MasterPanel(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.setup_ui()
        self.load_tasks()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel('Мастер — назначенные задачи по приоритету:'))
        self.list = QListWidget()
        self.list.itemClicked.connect(self.show_task)
        layout.addWidget(self.list)

        btn_layout = QHBoxLayout()
        refresh_btn = QPushButton('Обновить')
        refresh_btn.clicked.connect(self.load_tasks)
        btn_layout.addWidget(refresh_btn)

        parts_btn = QPushButton('Заказать запчасть')
        parts_btn.clicked.connect(self.order_part)
        btn_layout.addWidget(parts_btn)

        attach_btn = QPushButton('Прикрепить фото')
        attach_btn.clicked.connect(self.attach_photo)
        btn_layout.addWidget(attach_btn)

        status_btn = QPushButton('Изменить статус')
        status_btn.clicked.connect(self.change_status)
        btn_layout.addWidget(status_btn)

        report_btn = QPushButton('Сформировать отчёт')
        report_btn.clicked.connect(self.form_report)
        btn_layout.addWidget(report_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_tasks(self):
        rows = db.fetch_requests()
        order = {'Высокий':0, 'Средний':1, 'Низкий':2}
        rows_sorted = sorted(rows, key=lambda r: order.get(r[6], 1))
        self.list.clear()
        for r in rows_sorted:
            self.list.addItem(f"#{r[0]} — {r[1]} | {r[2]} {r[3]} | Приоритет: {r[6]} | Статус: {r[5]}")

    def show_task(self, item):
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        msgs = db.fetch_messages(req_id)
        parts = db.fetch_parts_requests(req_id)
        attachments = db.fetch_attachments(req_id)
        details = 'Переписка:\\n'
        for m in msgs:
            details += f"[{m[2]}] {m[0]}: {m[1]}\n"
        details += '\nЗапчасти:\n'
        for p in parts:
            details += f" - {p[0]} x{p[1]} | {p[2]}\n"
        details += 'nВложения:\n'
        for a in attachments:
            details += f" - {a[1]}\n"
        QMessageBox.information(self, 'Заявка', details)

    def order_part(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        part, ok = QInputDialog.getText(self, 'Запчасть', 'Название запчасти:')
        if ok and part:
            qty, ok2 = QInputDialog.getInt(self, 'Количество', 'Количество:', 1, 1)
            if ok2:
                db.create_parts_request(req_id, part, qty)
                QMessageBox.information(self, 'Готово', 'Запчасть заказана')

    def attach_photo(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        file_path, _ = QFileDialog.getOpenFileName(self, 'Выберите фото')
        if file_path:
            uploads_dir = os.path.join(os.getcwd(), 'uploads')
            os.makedirs(uploads_dir, exist_ok=True)
            fname = os.path.basename(file_path)
            dest = os.path.join(uploads_dir, fname)
            try:
                with open(file_path, 'rb') as rf, open(dest, 'wb') as wf:
                    wf.write(rf.read())
                db.add_attachment(req_id, dest, self.current_user)
                QMessageBox.information(self, 'Готово', 'Фото прикреплено')
            except Exception as e:
                QMessageBox.warning(self, 'Ошибка', f'Не удалось прикрепить файл: {e}')

    def change_status(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        status, ok = QInputDialog.getItem(self, 'Статус', 'Выберите статус:', ['Новая','В работе','Ожидание запчастей','Выполнена','Закрыта'], 0, False)
        if ok:
            db.update_request_status(req_id, status)
            QMessageBox.information(self, 'Готово', 'Статус изменён')
            self.load_tasks()

    def form_report(self):
        item = self.list.currentItem()
        if not item:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(item.text().split('—')[0].strip().lstrip('#'))
        req = db.get_request(req_id)
        msgs = db.fetch_messages(req_id)
        atts = db.fetch_attachments(req_id)
        report = f"Отчёт по заявке #{req_id}\nКлиент: {req[1]}\nУстройство: {req[4]} {req[5]}\nПроблема: {req[6]}\nСтатус: {req[7]}\nПриоритет: {req[8]}\n\nПереписка:\n"
        for m in msgs:
            report += f"[{m[2]}] {m[0]}: {m[1]}\n"
        report += '\nВложения:\n'
        for a in atts:
            report += f" - {a[1]}\n"
        dlg = QDialog(self)
        dlg.setWindowTitle('Отчёт')
        t = QTextEdit(); t.setPlainText(report); t.setReadOnly(True)
        lay = QVBoxLayout(); lay.addWidget(t); dlg.setLayout(lay); dlg.exec()
