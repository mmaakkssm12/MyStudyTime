from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from database import SessionLocal
from models import Group, Subject, StudentGroup, User, Homework
from controllers.homework_controller import create_homework
from controllers.grades_controller import grade_submission
from datetime import datetime, timedelta

class TeacherWindows:
    def __init__(self, user, parent):
        self.user = user
        self.parent = parent
        self.db = SessionLocal()

    def createGroupsWidget(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.groupsTable = QTableWidget()
        self.groupsTable.setColumnCount(2)
        self.groupsTable.setHorizontalHeaderLabels(["Группа", "Куратор"])
        layout.addWidget(self.groupsTable)
        btn = QPushButton("Создать группу")
        btn.clicked.connect(self.addGroup)
        layout.addWidget(btn)
        btn_student = QPushButton("Добавить студента в группу")
        btn_student.clicked.connect(self.addStudentToGroup)
        layout.addWidget(btn_student)
        return page

    def loadGroups(self):
        groups = self.db.query(Group).all()
        self.groupsTable.setRowCount(len(groups))
        for i, g in enumerate(groups):
            curator = self.db.query(User).get(g.curator_id) if g.curator_id else None
            self.groupsTable.setItem(i, 0, QTableWidgetItem(g.name))
            self.groupsTable.setItem(i, 1, QTableWidgetItem(curator.full_name if curator else ""))

    def addGroup(self):
        name, ok = QInputDialog.getText(self.parent, "Новая группа", "Название группы:")
        if ok and name:
            group = Group(name=name, curator_id=self.user.id)
            self.db.add(group)
            self.db.commit()
            self.loadGroups()

    def addStudentToGroup(self):
        students = self.db.query(User).filter(User.role == 'student').all()
        groups = self.db.query(Group).all()
        if not students or not groups:
            QMessageBox.warning(self.parent, "Ошибка", "Нет студентов или групп")
            return
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("Добавить студента в группу")
        layout = QFormLayout(dialog)
        student_cb = QComboBox(); [student_cb.addItem(s.full_name, s.id) for s in students]
        group_cb = QComboBox(); [group_cb.addItem(g.name, g.id) for g in groups]
        layout.addRow("Студент:", student_cb)
        layout.addRow("Группа:", group_cb)
        btn = QPushButton("Добавить")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        if dialog.exec_():
            sg = StudentGroup(student_id=student_cb.currentData(), group_id=group_cb.currentData())
            self.db.add(sg)
            self.db.commit()
            QMessageBox.information(self.parent, "Успех", "Студент добавлен")

    def createGradeManagementWidget(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.submissionsTable = QTableWidget()
        self.submissionsTable.setColumnCount(5)
        self.submissionsTable.setHorizontalHeaderLabels(["Студент", "Задание", "Предмет", "Оценка", "Действие"])
        self.submissionsTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.submissionsTable)
        return page

    def loadGradeManagement(self):
        subjects = [s.id for s in self.db.query(Subject).filter(Subject.teacher_id == self.user.id)]
        homeworks = self.db.query(Homework).filter(Homework.subject_id.in_(subjects)).all()
        self.submissionsTable.setRowCount(0)
        for hw in homeworks:
            submissions = self.db.query(Submission).filter(Submission.homework_id == hw.id, Submission.grade == None).all()
            for sub in submissions:
                row = self.submissionsTable.rowCount()
                self.submissionsTable.insertRow(row)
                student = self.db.query(User).get(sub.student_id)
                subject = self.db.query(Subject).get(hw.subject_id)
                self.submissionsTable.setItem(row, 0, QTableWidgetItem(student.full_name))
                self.submissionsTable.setItem(row, 1, QTableWidgetItem(hw.title))
                self.submissionsTable.setItem(row, 2, QTableWidgetItem(subject.name))
                btn = QPushButton("Оценить")
                btn.clicked.connect(lambda checked, s=sub.id: self.gradeSubmission(s))
                self.submissionsTable.setCellWidget(row, 4, btn)

    def gradeSubmission(self, sub_id):
        grade, ok = QInputDialog.getInt(self.parent, "Оценка", "Введите оценку (1-100):", 5, 1, 100)
        if ok:
            grade_submission(sub_id, grade)
            QMessageBox.information(self.parent, "Успех", "Оценка выставлена")
            self.loadGradeManagement()

class CreateHomeworkDialog(QDialog):
    def __init__(self, teacher_id, parent=None):
        super().__init__(parent)
        self.teacher_id = teacher_id
        self.setWindowTitle("Создать задание")
        self.setFixedSize(400, 400)
        layout = QFormLayout(self)
        self.title = QLineEdit()
        self.title.setPlaceholderText("Название")
        self.desc = QTextEdit()
        self.desc.setPlaceholderText("Описание")
        db = SessionLocal()
        subjects = db.query(Subject).filter(Subject.teacher_id == teacher_id).all()
        self.subject_cb = QComboBox(); [self.subject_cb.addItem(s.name, s.id) for s in subjects]
        self.target_type = QComboBox(); self.target_type.addItems(["студент", "группа"])
        self.target_id = QLineEdit()
        self.target_id.setPlaceholderText("ID студента или группы")
        self.deadline = QDateTimeEdit(); self.deadline.setDateTime(datetime.now() + timedelta(days=3))
        layout.addRow("Название:", self.title)
        layout.addRow("Описание:", self.desc)
        layout.addRow("Предмет:", self.subject_cb)
        layout.addRow("Тип получателя:", self.target_type)
        layout.addRow("ID получателя:", self.target_id)
        layout.addRow("Дедлайн:", self.deadline)
        btn = QPushButton("Создать")
        btn.clicked.connect(self.accept)
        layout.addRow(btn)
        db.close()

    def accept(self):
        if not self.title.text():
            QMessageBox.warning(self, "Ошибка", "Введите название")
            return
        target_type_map = {"студент": "student", "группа": "group"}
        create_homework(
            title=self.title.text(),
            description=self.desc.toPlainText(),
            subject_id=self.subject_cb.currentData(),
            teacher_id=self.teacher_id,
            deadline=self.deadline.dateTime().toPyDateTime(),
            target_type=target_type_map[self.target_type.currentText()],
            target_id=int(self.target_id.text())
        )
        QMessageBox.information(self, "Успех", "Задание создано")
        super().accept()
