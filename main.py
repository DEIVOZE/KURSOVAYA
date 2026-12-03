import sys
import csv
from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QMessageBox, QFileDialog, QHeaderView
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt

from models import init_db, SessionLocal, Material, Site, Operation
from seed import fill_test_data


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi("data/main_window.ui", self)

        self.stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.stock_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sites_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sites_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

        self.add_mat_btn.clicked.connect(self.add_material)
        self.del_mat_btn.clicked.connect(self.delete_material)
        self.export_btn.clicked.connect(self.export_csv)
        self.search_input.textChanged.connect(self.load_materials)
        self.in_btn.clicked.connect(self.make_income)
        self.out_btn.clicked.connect(self.make_expense)
        self.add_site_btn.clicked.connect(self.add_site)

        self.refresh_all()

    def refresh_all(self):
        self.load_materials()
        self.load_combos()
        self.load_history()
        self.load_sites()

    def load_materials(self):
        db = SessionLocal()
        query_text = self.search_input.text().strip().lower()
        items = db.query(Material).all()

        filtered = []
        for m in items:
            if not query_text or query_text in m.name.lower():
                filtered.append(m)

        self.stock_table.setRowCount(len(filtered))
        total_sum = 0.0

        for row_idx, m in enumerate(filtered):
            row_cost = m.qty * m.price
            total_sum += row_cost

            vals = [
                str(m.id),
                m.name,
                m.unit,
                f"{m.price:.2f}",
                f"{m.qty:.2f}",
                f"{m.min_qty:.2f}",
                f"{row_cost:.2f}"
            ]

            low_stock = m.qty < m.min_qty
            for col_idx, val in enumerate(vals):
                cell = QTableWidgetItem(val)
                if col_idx in (0, 2, 3, 4, 5, 6):
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if low_stock:
                    cell.setBackground(QColor(140, 35, 35))
                    cell.setForeground(QColor(255, 255, 255))
                self.stock_table.setItem(row_idx, col_idx, cell)

        self.total_label.setText(f"Общая стоимость материалов на складе: {total_sum:,.2f} руб.".replace(",", " "))
        db.close()

    def load_combos(self):
        db = SessionLocal()
        self.in_mat_combo.clear()
        self.out_mat_combo.clear()
        self.out_site_combo.clear()

        for m in db.query(Material).all():
            title = f"{m.name} (остаток: {m.qty} {m.unit})"
            self.in_mat_combo.addItem(title, m.id)
            self.out_mat_combo.addItem(title, m.id)

        for s in db.query(Site).all():
            self.out_site_combo.addItem(f"{s.name} ({s.foreman})", s.id)

        db.close()

    def load_history(self):
        db = SessionLocal()
        ops = db.query(Operation).order_by(Operation.created_at.desc()).all()
        self.history_table.setRowCount(len(ops))

        for row_idx, op in enumerate(ops):
            place = op.supplier if op.op_type == "Приход" else (op.site.name if op.site else "-")
            vals = [
                op.created_at.strftime("%d.%m.%Y %H:%M"),
                op.op_type,
                op.material.name,
                f"{op.amount:.2f}",
                place,
                op.note,
                op.material.unit
            ]
            for col_idx, val in enumerate(vals):
                cell = QTableWidgetItem(val)
                if op.op_type == "Приход":
                    cell.setForeground(QColor(85, 215, 115))
                else:
                    cell.setForeground(QColor(255, 105, 105))
                self.history_table.setItem(row_idx, col_idx, cell)

        db.close()

    def load_sites(self):
        db = SessionLocal()
        sites = db.query(Site).all()
        self.sites_table.setRowCount(len(sites))
        for row_idx, s in enumerate(sites):
            self.sites_table.setItem(row_idx, 0, QTableWidgetItem(str(s.id)))
            self.sites_table.setItem(row_idx, 1, QTableWidgetItem(s.name))
            self.sites_table.setItem(row_idx, 2, QTableWidgetItem(s.address))
            self.sites_table.setItem(row_idx, 3, QTableWidgetItem(s.foreman))
        db.close()

    def add_material(self):
        name = self.mat_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Введите наименование материала")
            return

        db = SessionLocal()
        new_mat = Material(
            name=name,
            unit=self.mat_unit_input.currentText(),
            price=self.mat_price_input.value(),
            min_qty=self.mat_min_input.value(),
            qty=0.0
        )
        db.add(new_mat)
        db.commit()
        db.close()

        self.mat_name_input.clear()
        self.mat_price_input.setValue(0)
        self.mat_min_input.setValue(0)
        self.refresh_all()

    def delete_material(self):
        row = self.stock_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Инфо", "Выберите строку в таблице")
            return

        mat_id = int(self.stock_table.item(row, 0).text())
        db = SessionLocal()
        mat = db.get(Material, mat_id)
        if mat:
            if mat.operations:
                QMessageBox.warning(self, "Запрет", "Нельзя удалить материал, по которому уже были операции")
                db.close()
                return
            db.delete(mat)
            db.commit()
        db.close()
        self.refresh_all()

    def make_income(self):
        mat_id = self.in_mat_combo.currentData()
        amount = self.in_amount.value()
        if not mat_id:
            return

        db = SessionLocal()
        mat = db.get(Material, mat_id)
        mat.qty += amount

        op = Operation(
            op_type="Приход",
            material_id=mat.id,
            amount=amount,
            supplier=self.in_supplier.text().strip(),
            note=self.in_note.text().strip()
        )
        db.add(op)
        db.commit()
        db.close()

        self.in_supplier.clear()
        self.in_note.clear()
        self.refresh_all()
        QMessageBox.information(self, "Готово", "Приход успешно оформлен")

    def make_expense(self):
        mat_id = self.out_mat_combo.currentData()
        site_id = self.out_site_combo.currentData()
        amount = self.out_amount.value()
        if not mat_id or not site_id:
            return

        db = SessionLocal()
        mat = db.get(Material, mat_id)
        if mat.qty < amount:
            QMessageBox.warning(self, "Недостаточно на складе", f"Доступно только {mat.qty} {mat.unit}")
            db.close()
            return

        mat.qty -= amount
        op = Operation(
            op_type="Расход",
            material_id=mat.id,
            site_id=site_id,
            amount=amount,
            note=self.out_note.text().strip()
        )
        db.add(op)
        db.commit()
        db.close()

        self.out_note.clear()
        self.refresh_all()
        QMessageBox.information(self, "Готово", "Материалы списаны на объект")

    def add_site(self):
        name = self.site_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Укажите название объекта")
            return

        db = SessionLocal()
        site = Site(
            name=name,
            address=self.site_addr_input.text().strip(),
            foreman=self.site_foreman_input.text().strip()
        )
        db.add(site)
        db.commit()
        db.close()

        self.site_name_input.clear()
        self.site_addr_input.clear()
        self.site_foreman_input.clear()
        self.refresh_all()

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить отчёт", "ostatki_sklada.csv", "CSV Files (*.csv)")
        if not path:
            return

        db = SessionLocal()
        items = db.query(Material).all()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["ID", "Наименование", "Ед. изм.", "Цена", "Остаток", "Мин. норма", "Сумма"])
            for m in items:
                writer.writerow([m.id, m.name, m.unit, m.price, m.qty, m.min_qty, round(m.qty * m.price, 2)])
        db.close()
        QMessageBox.information(self, "Экспорт", "Отчёт сохранён")


if __name__ == "__main__":
    init_db()
    fill_test_data()
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())