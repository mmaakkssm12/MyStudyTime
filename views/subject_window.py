from PyQt5.QtWidgets import *
from database import SessionLocal
from models import Subject

class SubjectWindow(QDialog):
    def __init__(self, teacher_id, parent=None):
        super().__init__(parent)
        self.teacher_id = teacher_id
        self.setWindowTitle("Управление предметами")
        self.setGeometry(200, 200, 600, 400)
        self.initUI()
        self.load_subjects()

    def initUI(self):
        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Название", "Действия"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        btn_add = QPushButton("➕ Добавить предмет")
        btn_add.clicked.connect(self.add_subject)
        layout.addWidget(btn_add)

        self.setLayout(layout)

    def load_subjects(self):
        db = SessionLocal()
        subjects = db.query(Subject).filter(Subject.teacher_id == self.teacher_id).all()
        self.table.setRowCount(len(subjects))
        for i, s in enumerate(subjects):
            self.table.setItem(i, 0, QTableWidgetItem(s.name))
            btn = QPushButton("🗑 Удалить")
            btn.clicked.connect(lambda checked, sid=s.id: self.delete_subject(sid))
            self.table.setCellWidget(i, 1, btn)
        db.close()

    def add_subject(self):
        name, ok = QInputDialog.getText(self, "Новый предмет", "Название предмета:")
        if ok and name:
            db = SessionLocal()
            subject = Subject(name=name, teacher_id=self.teacher_id)
            db.add(subject)
            db.commit()
            db.close()
            self.load_subjects()

    def delete_subject(self, subject_id):
        reply = QMessageBox.question(self, "Подтверждение", "Удалить предмет? Все связанные задания и расписание тоже удалятся.",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            db = SessionLocal()
            db.query(Subject).filter(Subject.id == subject_id).delete()
            db.commit()
            db.close()
            self.load_subjects()
