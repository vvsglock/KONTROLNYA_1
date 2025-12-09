
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QHBoxLayout, QPushButton, QMessageBox, QInputDialog, QDialog, QTextEdit
from db import db

class OperatorPanel(QWidget):
    def __init__(self, current_user):
        super().__init__()
        self.current_user = current_user
        self.setup_ui()
        self.load_requests()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel('Оператор — список заявок:'))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(['ID', 'Клиент', 'Создано', 'Устройство', 'Статус', 'Приоритет'])
        self.table.cellClicked.connect(self.row_clicked)
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        refresh_btn = QPushButton('Обновить')
        refresh_btn.clicked.connect(self.load_requests)
        btn_layout.addWidget(refresh_btn)

        assign_btn = QPushButton('Изменить распределение')
        assign_btn.clicked.connect(self.assign)
        btn_layout.addWidget(assign_btn)

        status_btn = QPushButton('Изменить статус/приоритет/тип')
        status_btn.clicked.connect(self.change_status)
        btn_layout.addWidget(status_btn)

        dup_btn = QPushButton('Найти повторяющиеся')
        dup_btn.clicked.connect(self.find_duplicates)
        btn_layout.addWidget(dup_btn)

        search_btn = QPushButton('Поиск в архиве')
        search_btn.clicked.connect(self.search_archive)
        btn_layout.addWidget(search_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_requests(self):
        rows = db.fetch_requests()
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(r[0])))
            self.table.setItem(row, 1, QTableWidgetItem(r[1]))
            self.table.setItem(row, 2, QTableWidgetItem(r[9] if r[9] else ''))
            self.table.setItem(row, 3, QTableWidgetItem(f"{r[2]} {r[3]}"))
            self.table.setItem(row, 4, QTableWidgetItem(r[5]))
            self.table.setItem(row, 5, QTableWidgetItem(r[6]))

    def row_clicked(self, row, col):
        req_id = int(self.table.item(row,0).text())
        req = db.get_request(req_id)
        details = f"ID: {req[0]}\\nКлиент: {req[1]}\\nУстройство: {req[4]} {req[5]}\\nПроблема: {req[6]}\\nСтатус: {req[7]}\\n"
        QMessageBox.information(self, 'Информация о заявке', details)

    def assign(self):
        row = self.table.currentRow()
        if row<0:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(self.table.item(row,0).text())
        assignee, ok = QInputDialog.getText(self, 'Назначить', 'Имя исполнителя/группы:')
        if ok and assignee:
            role, ok2 = QInputDialog.getItem(self, 'Роль', 'Роль:', ['Ответственный','Наблюдатель'], 0, False)
            if ok2:
                db.assign(req_id, assignee, role)
                QMessageBox.information(self, 'Готово', 'Распределение изменено')

    def change_status(self):
        row = self.table.currentRow()
        if row<0:
            QMessageBox.warning(self, 'Внимание', 'Выберите заявку')
            return
        req_id = int(self.table.item(row,0).text())
        status, ok = QInputDialog.getItem(self, 'Статус', 'Выберите статус:', ['Новая','В работе','Ожидание запчастей','Выполнена','Закрыта'], 0, False)
        if ok:
            priority, ok2 = QInputDialog.getItem(self, 'Приоритет', 'Приоритет:', ['Низкий','Средний','Высокий'], 1, False)
            if ok2:
                type_, ok3 = QInputDialog.getItem(self, 'Тип', 'Тип заявки:', ['Ремонт','Обслуживание','Установка'], 0, False)
                if ok3:
                    db.cursor.execute('UPDATE requests SET status=%s, priority=%s, type=%s WHERE id=%s', (status, priority, type_, req_id))
                    db.conn.commit()
                    QMessageBox.information(self, 'Готово', 'Заявка обновлена')
                    self.load_requests()

    def find_duplicates(self):
        dups = db.find_duplicates()
        if not dups:
            QMessageBox.information(self, 'Результат', 'Повторяющихся заявок не найдено')
            return
        msg = 'Найдены повторяющиеся заявки (ID): ' + ', '.join(map(str, dups))
        QMessageBox.information(self, 'Дубликаты', msg)
        if QMessageBox.question(self, 'Удалить?', 'Удалить найденные дубликаты?') == QMessageBox.StandardButton.Yes:
            for rid in dups:
                db.delete_request(rid)
            QMessageBox.information(self, 'Готово', 'Дубликаты удалены')
            self.load_requests()

    def search_archive(self):
        text, ok = QInputDialog.getText(self, 'Поиск', 'Введите часть ФИО/модели/проблемы:')
        if ok and text:
            where = "client_name LIKE %s OR model LIKE %s OR problem LIKE %s"
            rows = db.fetch_requests(where_clause=where, params=(f'%{text}%', f'%{text}%', f'%{text}%'))
            if not rows:
                QMessageBox.information(self, 'Результат', 'Не найдено')
                return
            out = '\n'.join([f"#{r[0]} — {r[1]} | {r[2]} {r[3]} | {r[5]}" for r in rows])
            dlg = QDialog(self)
            dlg.setWindowTitle('Результаты поиска')
            t = QTextEdit(); t.setPlainText(out); t.setReadOnly(True)
            lay = QVBoxLayout(); lay.addWidget(t); dlg.setLayout(lay); dlg.exec()
