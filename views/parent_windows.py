from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from database import SessionLocal
from models import ParentStudent, User, Submission, Homework, Subject

class ParentWindows:
    def __init__(self, user, parent):
        self.user = user
        self.parent = parent
        self.db = SessionLocal()

    def createChildrenWidget(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.childrenTable = QTableWidget()
        self.childrenTable.setColumnCount(2)
        self.childrenTable.setHorizontalHeaderLabels(["Студент", "Действие"])
        layout.addWidget(self.childrenTable)
        btn = QPushButton("Привязать студента")
        btn.clicked.connect(self.linkStudent)
        layout.addWidget(btn)
        return page

    def loadChildren(self):
        links = self.db.query(ParentStudent).filter(ParentStudent.parent_id == self.user.id).all()
        self.childrenTable.setRowCount(len(links))
        for i, link in enumerate(links):
            student = self.db.query(User).get(link.student_id)
            self.childrenTable.setItem(i, 0, QTableWidgetItem(student.full_name))
            btn = QPushButton("Посмотреть успеваемость")
            btn.clicked.connect(lambda checked, sid=student.id: self.showChildProgress(sid))
            self.childrenTable.setCellWidget(i, 1, btn)

    def linkStudent(self):
        students = self.db.query(User).filter(User.role == 'student').all()
        if not students:
            QMessageBox.warning(self.parent, "Ошибка", "Нет студентов")
            return
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("Привязать студента")
        layout = QFormLayout(dialog)
        student_cb = QComboBox(); [student_cb.addItem(s.full_name, s.id) for s in students]
        layout.addRow("Студент:", student_cb)
        btn = QPushButton("Привязать")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        if dialog.exec_():
            ps = ParentStudent(parent_id=self.user.id, student_id=student_cb.currentData())
            self.db.add(ps)
            self.db.commit()
            QMessageBox.information(self.parent, "Успех", "Студент привязан")
            self.loadChildren()

    def showChildProgress(self, student_id):
        submissions = self.db.query(Submission).filter(Submission.student_id == student_id, Submission.grade != None).all()
        if not submissions:
            QMessageBox.information(self.parent, "Инфо", "Нет оценок")
            return
        msg = "Оценки студента:\n"
        for sub in submissions:
            hw = self.db.query(Homework).get(sub.homework_id)
            subject = self.db.query(Subject).get(hw.subject_id) if hw else None
            msg += f"{subject.name if subject else ''} - {hw.title}: {sub.grade}\n"
        QMessageBox.information(self.parent, "Успеваемость", msg)
