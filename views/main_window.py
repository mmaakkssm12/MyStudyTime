import sys
import random
import csv
from datetime import datetime, timedelta, time
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from controllers.schedule_controller import get_schedule_for_user
from controllers.homework_controller import get_homeworks_for_user, submit_homework
from controllers.grades_controller import grade_submission
from controllers.notifications_controller import get_unread_count, mark_all_as_read
from utils.helpers import load_settings, save_settings
from database import SessionLocal
from models import *

try:
    import qtawesome as qta
    ICONS = True
except:
    ICONS = False

settings = load_settings()

# ---------- Диалоги ----------
class AddSubjectDialog(QDialog):
    def __init__(self, teacher_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить предмет")
        self.setFixedSize(300, 150)
        layout = QVBoxLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Название предмета")
        layout.addWidget(self.name_edit)
        btn = QPushButton("Сохранить")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)
        self.setLayout(layout)
    def get_name(self):
        return self.name_edit.text().strip()

class AddScheduleDialog(QDialog):
    def __init__(self, teacher_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить занятие")
        self.setFixedSize(350, 300)
        layout = QFormLayout()
        db = SessionLocal()
        subjects = db.query(Subject).filter(Subject.teacher_id == teacher_id).all()
        groups = db.query(Group).all()
        db.close()
        self.subject_combo = QComboBox()
        for s in subjects: self.subject_combo.addItem(s.name, s.id)
        self.group_combo = QComboBox()
        for g in groups: self.group_combo.addItem(g.name, g.id)
        self.day_combo = QComboBox()
        self.day_combo.addItems(["Пн","Вт","Ср","Чт","Пт","Сб","Вс"])
        self.start_time = QTimeEdit()
        self.start_time.setTime(QTime(9,0))
        self.end_time = QTimeEdit()
        self.end_time.setTime(QTime(10,30))
        self.location = QLineEdit()
        self.location.setPlaceholderText("Аудитория")
        layout.addRow("Предмет:", self.subject_combo)
        layout.addRow("Группа:", self.group_combo)
        layout.addRow("День:", self.day_combo)
        layout.addRow("Начало:", self.start_time)
        layout.addRow("Конец:", self.end_time)
        layout.addRow("Аудитория:", self.location)
        btn = QPushButton("Сохранить")
        btn.clicked.connect(self.accept)
        layout.addRow(btn)
        self.setLayout(layout)
    def get_data(self):
        start = self.start_time.time()
        end = self.end_time.time()
        return {
            'subject_id': self.subject_combo.currentData(),
            'group_id': self.group_combo.currentData(),
            'day_of_week': self.day_combo.currentIndex(),
            'start_time': start.toString('HH:mm:ss'),
            'end_time': end.toString('HH:mm:ss'),
            'location': self.location.text()
        }

# ---------- Главное окно ----------
class MainWindow(QMainWindow):
    def __init__(self, user):
        super().__init__()
        self.user = user
        role_name = {"student":"студент", "teacher":"преподаватель", "parent":"родитель"}.get(user.role)
        self.setWindowTitle(f"MyStudyTime - {user.full_name} ({role_name})")
        self.setGeometry(100, 100, 1200, 750)
        self.setMinimumSize(1000, 600)
        self.current_theme = settings.get("theme","light")
        self.apply_theme()
        self.initUI()
        self.check_notifications()
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_notifications)
        self.timer.start(60000)

    def apply_theme(self):
        common = """
            QPushButton { border-radius: 8px; padding: 8px 16px; font-weight: bold; }
            QPushButton:hover { background-color: #357abd; }
            QTableWidget { border-radius: 10px; selection-background-color: #4a90e2; }
            QHeaderView::section { padding: 5px; font-weight: bold; }
            QListWidget::item { padding: 10px; border-radius: 5px; }
            QListWidget::item:selected { background-color: #4a90e2; color: white; }
            QListWidget::item:hover { background-color: #34495e; }
            QFrame#card { border-radius: 15px; padding: 15px; }
            QGroupBox#card { border-radius: 15px; padding: 15px; margin-top: 10px; }
            QGroupBox#card::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
        """
        if self.current_theme == "dark":
            self.setStyleSheet("""
                QMainWindow, QWidget { background-color: #1e272e; color: #f5f6fa; }
                QLineEdit, QTextEdit, QComboBox, QDateEdit { background-color: #2f3640; color: white; border: 1px solid #718093; border-radius: 8px; padding: 8px; }
                QPushButton { background-color: #4a90e2; color: white; }
                QTableWidget { background-color: #2f3640; alternate-background-color: #353b48; gridline-color: #4a69bd; }
                QHeaderView::section { background-color: #4a69bd; color: white; }
                QListWidget { background-color: #2f3640; color: white; border: none; outline: none; }
                QFrame#card, QGroupBox#card { background-color: #2f3640; border: 1px solid #4a69bd; }
            """ + common)
        else:
            self.setStyleSheet("""
                QMainWindow, QWidget { background-color: #f0f2f5; color: #2c3e50; }
                QLineEdit, QTextEdit, QComboBox, QDateEdit { background-color: white; border: 1px solid #d0d7de; border-radius: 8px; padding: 8px; }
                QPushButton { background-color: #4a90e2; color: white; }
                QTableWidget { background-color: white; alternate-background-color: #f9f9fc; gridline-color: #d0d7de; }
                QHeaderView::section { background-color: #4a90e2; color: white; }
                QListWidget { background-color: white; color: #2c3e50; border: 1px solid #d0d7de; outline: none; }
                QFrame#card, QGroupBox#card { background-color: white; border: 1px solid #e1e4e8; }
            """ + common)

    def initUI(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        self.menu = QListWidget()
        base_items = ["Главная","Расписание","Задания","Оценки","Уведомления","Настройки","Выйти"]
        if self.user.role == 'teacher':
            base_items.insert(3,"Предметы")
            base_items.insert(4,"Управление группами")
            base_items.insert(5,"Выставление оценок")
        if self.user.role == 'parent':
            base_items.insert(2,"Дети")
        self.menu.addItems(base_items)
        self.menu.currentRowChanged.connect(self.switchPage)
        self.menu.setFixedWidth(220)
        self.menu.setFont(QFont("Segoe UI",12))
        main_layout.addWidget(self.menu)

        self.stacked = QStackedWidget()
        self.stacked.addWidget(self.createHome())
        self.stacked.addWidget(self.createSchedule())
        self.stacked.addWidget(self.createTasks())
        self.stacked.addWidget(self.createGrades())
        self.stacked.addWidget(self.createNotifications())
        self.stacked.addWidget(self.createSettings())
        if self.user.role == 'teacher':
            self.stacked.insertWidget(3, self.createSubjects())
            self.stacked.insertWidget(4, self.createGroups())
            self.stacked.insertWidget(5, self.createGradeManagement())
        if self.user.role == 'parent':
            self.stacked.insertWidget(2, self.createChildren())
        main_layout.addWidget(self.stacked, 1)

    def switchPage(self, idx):
        if idx >= 0 and self.menu.item(idx).text() == "Выйти":
            self.close()
        elif idx >= 0:
            self.stacked.setCurrentIndex(idx)
            self.refreshPage(idx)

    def refreshPage(self, idx):
        if idx == 0: self.loadHome()
        elif idx == 1: self.loadSchedule()
        elif idx == 2: self.loadTasks()
        elif idx == 3: self.loadGrades()
        elif idx == 4: self.loadNotifications()
        elif self.user.role == 'teacher':
            if idx == 3: self.loadSubjects()
            if idx == 4: self.loadGroups()
            if idx == 5: self.load_grade_table()
        elif self.user.role == 'parent' and idx == 2:
            self.loadChildren()

    # ================= ГЛАВНАЯ =================
    def createHome(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)
        welcome = QLabel(f"Добро пожаловать, {self.user.full_name}!")
        welcome.setFont(QFont("Segoe UI", 20, QFont.Bold))
        layout.addWidget(welcome)
        stats_layout = QHBoxLayout()
        self.progressCard = QFrame()
        self.progressCard.setObjectName("card")
        prog_layout = QVBoxLayout(self.progressCard)
        self.progressLabel = QLabel()
        self.progressLabel.setFont(QFont("Segoe UI", 14))
        prog_layout.addWidget(self.progressLabel)
        stats_layout.addWidget(self.progressCard)
        self.notifCard = QFrame()
        self.notifCard.setObjectName("card")
        notif_layout = QVBoxLayout(self.notifCard)
        self.notifLabel = QLabel()
        self.notifLabel.setFont(QFont("Segoe UI", 14))
        notif_layout.addWidget(self.notifLabel)
        stats_layout.addWidget(self.notifCard)
        layout.addLayout(stats_layout)
        deadlines_group = QGroupBox("⏰ Ближайшие дедлайны")
        deadlines_group.setObjectName("card")
        deadlines_layout = QVBoxLayout(deadlines_group)
        self.deadlinesList = QListWidget()
        deadlines_layout.addWidget(self.deadlinesList)
        layout.addWidget(deadlines_group)
        today_group = QGroupBox("📅 Расписание на сегодня")
        today_group.setObjectName("card")
        today_layout = QVBoxLayout(today_group)
        self.todayScheduleList = QListWidget()
        today_layout.addWidget(self.todayScheduleList)
        layout.addWidget(today_group)
        self.loadHome()
        return page

    def loadHome(self):
        db = SessionLocal()
        if self.user.role == 'student':
            groups = [sg.group_id for sg in db.query(StudentGroup).filter(StudentGroup.student_id == self.user.id)]
            total = db.query(Homework).join(HomeworkTarget).filter(
                (HomeworkTarget.target_type == 'student') & (HomeworkTarget.target_id == self.user.id) |
                (HomeworkTarget.target_type == 'group') & (HomeworkTarget.target_id.in_(groups))
            ).count()
            submitted = db.query(Submission.homework_id).filter(Submission.student_id == self.user.id).distinct().count()
            prog = int(submitted / total * 100) if total > 0 else 0
            if prog > 100: prog = 100
            self.progressLabel.setText(f"📊 Прогресс выполнения заданий: {prog}%")
        elif self.user.role == 'teacher':
            my_subjects = [s.id for s in db.query(Subject).filter(Subject.teacher_id == self.user.id)]
            total_hw = db.query(Homework).filter(Homework.subject_id.in_(my_subjects)).count()
            self.progressLabel.setText(f"📘 Всего заданий создано: {total_hw}")
        elif self.user.role == 'parent':
            children = [c.student_id for c in db.query(ParentStudent).filter(ParentStudent.parent_id == self.user.id)]
            if children:
                child = db.query(User).get(children[0])
                self.progressLabel.setText(f"👨‍👩‍👧 Связанный студент: {child.full_name}")
            else:
                self.progressLabel.setText("👨‍👩‍👧 Нет привязанных студентов")
        unread = get_unread_count(self.user.id)
        self.notifLabel.setText(f"🔔 Непрочитанных уведомлений: {unread}")
        if self.user.role == 'student':
            homeworks = get_homeworks_for_user(self.user)
            now = datetime.now()
            upcoming = [hw for hw in homeworks if hw.deadline > now]
            upcoming.sort(key=lambda x: x.deadline)
            self.deadlinesList.clear()
            for hw in upcoming[:5]:
                sub = db.query(Submission).filter(Submission.homework_id == hw.id, Submission.student_id == self.user.id).first()
                status = "✅" if sub else "⚠️"
                self.deadlinesList.addItem(f"{status} {hw.title} – до {hw.deadline.strftime('%d.%m %H:%M')}")
            if not upcoming:
                self.deadlinesList.addItem("Нет ближайших дедлайнов")
        else:
            homeworks = get_homeworks_for_user(self.user)
            if homeworks:
                self.deadlinesList.clear()
                for hw in homeworks[:5]:
                    self.deadlinesList.addItem(f"📘 {hw.title} – срок {hw.deadline.strftime('%d.%m %H:%M')}")
            else:
                self.deadlinesList.addItem("Нет активных заданий")
        today = datetime.now().weekday()
        schedules = get_schedule_for_user(self.user)
        today_sched = [s for s in schedules if s.day_of_week == today]
        today_sched.sort(key=lambda x: x.start_time)
        self.todayScheduleList.clear()
        for s in today_sched:
            subject = db.query(Subject).get(s.subject_id)
            self.todayScheduleList.addItem(f"{s.start_time} - {s.end_time} | {subject.name if subject else ''} | {s.location}")
        if not today_sched:
            self.todayScheduleList.addItem("Сегодня занятий нет")
        db.close()

    # ================= РАСПИСАНИЕ =================
    def createSchedule(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.scheduleTable = QTableWidget()
        self.scheduleTable.setColumnCount(6)
        self.scheduleTable.setHorizontalHeaderLabels(["День","Время","Предмет","Преподаватель","Аудитория","Группа"])
        self.scheduleTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.scheduleTable)
        if self.user.role == 'teacher':
            btn = QPushButton("➕ Добавить занятие")
            btn.clicked.connect(self.addSchedule)
            layout.addWidget(btn)
        return page

    def loadSchedule(self):
        db = SessionLocal()
        schedules = get_schedule_for_user(self.user)
        self.scheduleTable.setRowCount(len(schedules))
        days = ["Пн","Вт","Ср","Чт","Пт","Сб","Вс"]
        for i, s in enumerate(schedules):
            day = days[s.day_of_week] if 0 <= s.day_of_week < 7 else "?"
            subject = db.query(Subject).get(s.subject_id)
            teacher = db.query(User).get(subject.teacher_id) if subject else None
            group = db.query(Group).get(s.group_id)
            self.scheduleTable.setItem(i,0, QTableWidgetItem(day))
            self.scheduleTable.setItem(i,1, QTableWidgetItem(f"{s.start_time} - {s.end_time}"))
            self.scheduleTable.setItem(i,2, QTableWidgetItem(subject.name if subject else ""))
            self.scheduleTable.setItem(i,3, QTableWidgetItem(teacher.full_name if teacher else ""))
            self.scheduleTable.setItem(i,4, QTableWidgetItem(s.location or ""))
            self.scheduleTable.setItem(i,5, QTableWidgetItem(group.name if group else ""))
        db.close()

    def addSchedule(self):
        dlg = AddScheduleDialog(self.user.id, self)
        if dlg.exec_():
            data = dlg.get_data()
            if data['subject_id'] is None:
                QMessageBox.warning(self, 'Ошибка', 'Выберите предмет')
                return
            db = SessionLocal()
            db.add(Schedule(**data))
            db.commit()
            db.close()
            self.loadSchedule()

    # ================= ЗАДАНИЯ =================
    def createTasks(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.tasksTable = QTableWidget()
        self.tasksTable.setColumnCount(5)
        self.tasksTable.setHorizontalHeaderLabels(["Название","Предмет","Дедлайн","Статус","Действие"])
        self.tasksTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.tasksTable)
        if self.user.role == 'teacher':
            btn = QPushButton("➕ Создать задание")
            btn.clicked.connect(self.createHomework)
            layout.addWidget(btn)
        return page

    def loadTasks(self):
        db = SessionLocal()
        homeworks = get_homeworks_for_user(self.user)
        self.tasksTable.setRowCount(len(homeworks))
        for i, hw in enumerate(homeworks):
            subject = db.query(Subject).get(hw.subject_id)
            self.tasksTable.setItem(i,0, QTableWidgetItem(hw.title))
            self.tasksTable.setItem(i,1, QTableWidgetItem(subject.name if subject else ""))
            self.tasksTable.setItem(i,2, QTableWidgetItem(hw.deadline.strftime("%d.%m %H:%M")))
            if self.user.role == 'student':
                sub = db.query(Submission).filter(Submission.homework_id == hw.id, Submission.student_id == self.user.id).first()
                status = "✅ Выполнено" if sub else "⏳ Не сдано"
                self.tasksTable.setItem(i,3, QTableWidgetItem(status))
                btn = QPushButton("Сдать")
                btn.clicked.connect(lambda checked, hid=hw.id: self.submitHomework(hid))
                self.tasksTable.setCellWidget(i,4, btn)
            elif self.user.role == 'teacher':
                submissions = db.query(Submission).filter(Submission.homework_id == hw.id).count()
                self.tasksTable.setItem(i,3, QTableWidgetItem(f"📥 Сдано: {submissions}"))
                btn = QPushButton("Проверить")
                btn.clicked.connect(lambda checked, hid=hw.id: self.checkSubmissions(hid))
                self.tasksTable.setCellWidget(i,4, btn)
        db.close()

    def submitHomework(self, hw_id):
        submit_homework(hw_id, self.user.id)
        QMessageBox.information(self, "Успех", "Задание сдано!")
        self.loadTasks()

    def checkSubmissions(self, hw_id):
        db = SessionLocal()
        submissions = db.query(Submission).filter(Submission.homework_id == hw_id, Submission.grade == None).all()
        if not submissions:
            QMessageBox.information(self, "Инфо", "Нет сданных работ")
            db.close()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Проверка работ")
        layout = QVBoxLayout(dialog)
        for sub in submissions:
            student = db.query(User).get(sub.student_id)
            lbl = QLabel(f"{student.full_name} - Оценка: {sub.grade if sub.grade else 'не оценено'}")
            layout.addWidget(lbl)
            btn = QPushButton("Оценить")
            btn.clicked.connect(lambda checked, sid=sub.id: self.gradeHomework(sid))
            layout.addWidget(btn)
        dialog.exec_()
        db.close()

    def gradeHomework(self, sub_id):
        grade, ok = QInputDialog.getInt(self, "Оценка", "Введите оценку (2-5):", 3, 2, 5)
        if ok:
            grade_submission(sub_id, grade)
            QMessageBox.information(self, "Успех", "Оценка выставлена!")
            self.loadTasks()

    def createHomework(self):
        db = SessionLocal()
        subjects = db.query(Subject).filter(Subject.teacher_id == self.user.id).all()
        groups = db.query(Group).all()
        if not subjects:
            QMessageBox.warning(self, "Ошибка", "Сначала создайте предметы")
            db.close()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Создать задание")
        layout = QFormLayout(dialog)
        title_edit = QLineEdit()
        desc_edit = QTextEdit()
        subject_combo = QComboBox()
        for s in subjects: subject_combo.addItem(s.name, s.id)
        target_type = QComboBox()
        target_type.addItems(["студент","группа"])
        target_id_combo = QComboBox()
        target_id_combo.setPlaceholderText("Выберите студента или группу")
        if target_type.currentText() == "студент":
            students = db.query(User).filter(User.role == 'student').all()
            for s in students: target_id_combo.addItem(s.full_name, s.id)
        else:
            for g in groups: target_id_combo.addItem(g.name, g.id)
        target_type.currentTextChanged.connect(lambda t: self.update_target_combo(t, target_id_combo, groups, db))
        deadline = QDateTimeEdit()
        deadline.setDateTime(datetime.now() + timedelta(days=3))
        layout.addRow("Название:", title_edit)
        layout.addRow("Описание:", desc_edit)
        layout.addRow("Предмет:", subject_combo)
        layout.addRow("Тип получателя:", target_type)
        layout.addRow("Получатель:", target_id_combo)
        layout.addRow("Дедлайн:", deadline)
        btn = QPushButton("Создать")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        if dialog.exec_():
            target_id = target_id_combo.currentData()
            if target_id is None:
                QMessageBox.warning(self, "Ошибка", "Выберите получателя")
                return
            from controllers.homework_controller import create_homework
            create_homework(
                title=title_edit.text(),
                description=desc_edit.toPlainText(),
                subject_id=subject_combo.currentData(),
                teacher_id=self.user.id,
                deadline=deadline.dateTime().toPyDateTime(),
                target_type="student" if target_type.currentText()=="студент" else "group",
                target_id=target_id
            )
            QMessageBox.information(self, "Успех", "Задание создано")
            self.loadTasks()
        db.close()
    
    def update_target_combo(self, target_type, combo, groups, db):
        combo.clear()
        if target_type == "студент":
            students = db.query(User).filter(User.role == 'student').all()
            for s in students: combo.addItem(s.full_name, s.id)
        else:
            for g in groups: combo.addItem(g.name, g.id)

    # ================= ОЦЕНКИ =================
    def createGrades(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.gradesTable = QTableWidget()
        self.gradesTable.setColumnCount(4)
        self.gradesTable.setHorizontalHeaderLabels(["Предмет","Задание","Оценка","Комментарий"])
        self.gradesTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.gradesTable)
        return page

    def loadGrades(self):
        db = SessionLocal()
        if self.user.role == 'student':
            submissions = db.query(Submission).filter(Submission.student_id == self.user.id, Submission.grade != None).all()
            self.gradesTable.setRowCount(len(submissions))
            for i, sub in enumerate(submissions):
                hw = db.query(Homework).get(sub.homework_id)
                subject = db.query(Subject).get(hw.subject_id) if hw else None
                self.gradesTable.setItem(i,0, QTableWidgetItem(subject.name if subject else ""))
                self.gradesTable.setItem(i,1, QTableWidgetItem(hw.title if hw else ""))
                self.gradesTable.setItem(i,2, QTableWidgetItem(str(sub.grade)))
                self.gradesTable.setItem(i,3, QTableWidgetItem(sub.comment or ""))
        elif self.user.role == 'parent':
            children = [c.student_id for c in db.query(ParentStudent).filter(ParentStudent.parent_id == self.user.id)]
            if children:
                submissions = db.query(Submission).filter(Submission.student_id.in_(children), Submission.grade != None).all()
                self.gradesTable.setRowCount(len(submissions))
                for i, sub in enumerate(submissions):
                    student = db.query(User).get(sub.student_id)
                    hw = db.query(Homework).get(sub.homework_id)
                    subject = db.query(Subject).get(hw.subject_id) if hw else None
                    self.gradesTable.setItem(i,0, QTableWidgetItem(student.full_name if student else ""))
                    self.gradesTable.setItem(i,1, QTableWidgetItem(subject.name if subject else ""))
                    self.gradesTable.setItem(i,2, QTableWidgetItem(str(sub.grade)))
                    self.gradesTable.setItem(i,3, QTableWidgetItem(hw.title if hw else ""))
            else:
                self.gradesTable.setRowCount(1)
                self.gradesTable.setItem(0,0, QTableWidgetItem("Нет привязанных студентов"))
        db.close()

    # ================= УВЕДОМЛЕНИЯ =================
    def createNotifications(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.notifList = QListWidget()
        self.notifList.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.notifList)
        btn_layout = QHBoxLayout()
        btn_mark_read = QPushButton("✅ Отметить выбранное как прочитанное")
        btn_mark_read.clicked.connect(self.mark_selected_read)
        btn_delete = QPushButton("🗑 Удалить выбранные")
        btn_delete.clicked.connect(self.delete_selected_notifications)
        btn_delete_all = QPushButton("🗑 Удалить все")
        btn_delete_all.clicked.connect(self.delete_all_notifications)
        btn_mark_all = QPushButton("✅ Отметить все как прочитанные")
        btn_mark_all.clicked.connect(self.mark_all_read)
        btn_layout.addWidget(btn_mark_read)
        btn_layout.addWidget(btn_delete)
        btn_layout.addWidget(btn_delete_all)
        btn_layout.addWidget(btn_mark_all)
        layout.addLayout(btn_layout)
        return page

    def loadNotifications(self):
        db = SessionLocal()
        notifs = db.query(Notification).filter(Notification.user_id == self.user.id).order_by(Notification.created_at.desc()).all()
        self.notifList.clear()
        for n in notifs:
            item = QListWidgetItem(f"{n.created_at.strftime('%d.%m %H:%M')} - {n.message}")
            item.setData(Qt.UserRole, n.id)
            if n.is_read:
                item.setForeground(QBrush(QColor("gray")))
            self.notifList.addItem(item)
        db.close()

    def mark_selected_read(self):
        selected = self.notifList.selectedItems()
        if not selected:
            QMessageBox.information(self, "Инфо", "Выберите уведомления")
            return
        db = SessionLocal()
        for item in selected:
            nid = item.data(Qt.UserRole)
            db.query(Notification).filter(Notification.id == nid).update({"is_read": True})
        db.commit()
        db.close()
        self.loadNotifications()

    def delete_selected_notifications(self):
        selected = self.notifList.selectedItems()
        if not selected:
            QMessageBox.information(self, "Инфо", "Выберите уведомления")
            return
        db = SessionLocal()
        for item in selected:
            nid = item.data(Qt.UserRole)
            db.query(Notification).filter(Notification.id == nid).delete()
        db.commit()
        db.close()
        self.loadNotifications()

    def delete_all_notifications(self):
        reply = QMessageBox.question(self, "Удалить все", "Удалить все уведомления?", QMessageBox.Yes|QMessageBox.No)
        if reply == QMessageBox.Yes:
            db = SessionLocal()
            db.query(Notification).filter(Notification.user_id == self.user.id).delete()
            db.commit()
            db.close()
            self.loadNotifications()

    def mark_all_read(self):
        db = SessionLocal()
        db.query(Notification).filter(Notification.user_id == self.user.id, Notification.is_read == False).update({"is_read": True})
        db.commit()
        db.close()
        self.loadNotifications()

    def check_notifications(self):
        unread = get_unread_count(self.user.id)
        if unread > 0:
            self.notifLabel.setText(f"🔔 Непрочитанных уведомлений: {unread}")
            tray = QSystemTrayIcon(self)
            tray.showMessage("MyStudyTime", f"У вас {unread} новых уведомлений", QSystemTrayIcon.Information, 5000)

    # ================= НАСТРОЙКИ =================
    def createSettings(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        theme_cb = QComboBox()
        theme_cb.addItems(["Светлая","Тёмная"])
        theme_cb.setCurrentText("Светлая" if self.current_theme=="light" else "Тёмная")
        theme_cb.currentTextChanged.connect(self.changeTheme)
        layout.addWidget(QLabel("Тема оформления:"))
        layout.addWidget(theme_cb)
        notif_cb = QCheckBox("Уведомления включены")
        notif_cb.setChecked(settings.get("notifications", True))
        notif_cb.stateChanged.connect(self.toggleNotifications)
        layout.addWidget(notif_cb)
        layout.addStretch()
        return page

    def changeTheme(self, theme_name):
        self.current_theme = "dark" if theme_name=="Тёмная" else "light"
        settings["theme"] = self.current_theme
        save_settings(settings)
        self.apply_theme()

    def toggleNotifications(self, state):
        settings["notifications"] = (state == Qt.Checked)
        save_settings(settings)

    # ================= ДЛЯ ПРЕПОДАВАТЕЛЯ =================
    def createSubjects(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.subjectsTable = QTableWidget()
        self.subjectsTable.setColumnCount(2)
        self.subjectsTable.setHorizontalHeaderLabels(["Название","Действие"])
        self.subjectsTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.subjectsTable)
        btn = QPushButton("➕ Добавить предмет")
        btn.clicked.connect(self.addSubject)
        layout.addWidget(btn)
        return page

    def loadSubjects(self):
        db = SessionLocal()
        subjects = db.query(Subject).filter(Subject.teacher_id == self.user.id).all()
        self.subjectsTable.setRowCount(len(subjects))
        for i, s in enumerate(subjects):
            self.subjectsTable.setItem(i,0, QTableWidgetItem(s.name))
            btn = QPushButton("🗑 Удалить")
            btn.clicked.connect(lambda checked, sid=s.id: self.deleteSubject(sid))
            self.subjectsTable.setCellWidget(i,1, btn)
        db.close()

    def addSubject(self):
        dlg = AddSubjectDialog(self.user.id, self)
        if dlg.exec_():
            name = dlg.get_name()
            if name:
                db = SessionLocal()
                existing = db.query(Subject).filter(Subject.name == name, Subject.teacher_id == self.user.id).first()
                if existing:
                    QMessageBox.warning(self, "Ошибка", f"Предмет '{name}' уже существует")
                    db.close()
                    return
                db.add(Subject(name=name, teacher_id=self.user.id))
                db.commit()
                db.close()
                self.loadSubjects()

    def deleteSubject(self, subject_id):
        reply = QMessageBox.question(self, "Подтверждение", "Удалить предмет? Все связанные занятия и задания будут удалены.", QMessageBox.Yes|QMessageBox.No)
        if reply == QMessageBox.Yes:
            db = SessionLocal()
            try:
                # Сначала удаляем расписание
                db.query(Schedule).filter(Schedule.subject_id == subject_id).delete()
                # Удаляем задания и их цели
                hws = db.query(Homework).filter(Homework.subject_id == subject_id).all()
                for hw in hws:
                    db.query(HomeworkTarget).filter(HomeworkTarget.homework_id == hw.id).delete()
                    db.query(Submission).filter(Submission.homework_id == hw.id).delete()
                    db.delete(hw)
                # Удаляем предмет
                db.query(Subject).filter(Subject.id == subject_id).delete()
                db.commit()
                self.loadSubjects()
                self.loadSchedule()  # обновим расписание
            except Exception as e:
                db.rollback()
                QMessageBox.warning(self, "Ошибка", f"Не удалось удалить предмет: {e}")
            finally:
                db.close()

    def createGroups(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.groupsTable = QTableWidget()
        self.groupsTable.setColumnCount(2)
        self.groupsTable.setHorizontalHeaderLabels(["Группа","Куратор"])
        layout.addWidget(self.groupsTable)
        btn = QPushButton("➕ Создать группу")
        btn.clicked.connect(self.addGroup)
        layout.addWidget(btn)
        btn_student = QPushButton("➕ Добавить студента в группу")
        btn_student.clicked.connect(self.addStudentToGroup)
        layout.addWidget(btn_student)
        return page

    def loadGroups(self):
        db = SessionLocal()
        groups = db.query(Group).all()
        self.groupsTable.setRowCount(len(groups))
        for i, g in enumerate(groups):
            curator = db.query(User).get(g.curator_id) if g.curator_id else None
            self.groupsTable.setItem(i,0, QTableWidgetItem(g.name))
            self.groupsTable.setItem(i,1, QTableWidgetItem(curator.full_name if curator else ""))
        db.close()

    def addGroup(self):
        name, ok = QInputDialog.getText(self, "Новая группа", "Название группы:")
        if ok and name:
            db = SessionLocal()
            existing = db.query(Group).filter(Group.name == name).first()
            if existing:
                QMessageBox.warning(self, "Ошибка", f"Группа '{name}' уже существует")
                db.close()
                return
            db.add(Group(name=name, curator_id=self.user.id))
            db.commit()
            db.close()
            self.loadGroups()

    def addStudentToGroup(self):
        db = SessionLocal()
        students = db.query(User).filter(User.role == 'student').all()
        groups = db.query(Group).all()
        if not students or not groups:
            QMessageBox.warning(self, "Ошибка", "Нет студентов или групп")
            db.close()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Добавить студента в группу")
        layout = QFormLayout(dialog)
        student_cb = QComboBox()
        for s in students: student_cb.addItem(f"{s.full_name} ({s.email})", s.id)
        group_cb = QComboBox()
        for g in groups: group_cb.addItem(g.name, g.id)
        layout.addRow("Студент:", student_cb)
        layout.addRow("Группа:", group_cb)
        btn = QPushButton("Добавить")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        if dialog.exec_():
            existing = db.query(StudentGroup).filter(StudentGroup.student_id == student_cb.currentData(), StudentGroup.group_id == group_cb.currentData()).first()
            if existing:
                QMessageBox.warning(self, "Ошибка", "Студент уже в этой группе")
                db.close()
                return
            db.add(StudentGroup(student_id=student_cb.currentData(), group_id=group_cb.currentData()))
            db.commit()
            QMessageBox.information(self, "Успех", "Студент добавлен")
        db.close()

    # ---------- ВЫСТАВЛЕНИЕ ОЦЕНОК (упрощённое, но рабочее) ----------
    def createGradeManagement(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Выставление оценок"))

        # Панель выбора
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Группа:"))
        self.grade_group_combo = QComboBox()
        self.grade_group_combo.currentIndexChanged.connect(self.on_group_changed)
        filter_layout.addWidget(self.grade_group_combo)
        filter_layout.addWidget(QLabel("Предмет:"))
        self.grade_subject_combo = QComboBox()
        self.grade_subject_combo.currentIndexChanged.connect(self.on_subject_changed)
        filter_layout.addWidget(self.grade_subject_combo)
        layout.addLayout(filter_layout)

        self.gradeTable = QTableWidget()
        self.gradeTable.setColumnCount(4)
        self.gradeTable.setHorizontalHeaderLabels(["Студент", "Задание", "Оценка", "Действие"])
        self.gradeTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.gradeTable)

        # Кнопка обновления
        refresh_btn = QPushButton("🔄 Обновить списки")
        refresh_btn.clicked.connect(self.refresh_grade_data)
        layout.addWidget(refresh_btn)

        self.refresh_grade_data()
        return page

    def refresh_grade_data(self):
        db = SessionLocal()
        try:
            # Загружаем группы
            groups = db.query(Group).all()
            subjects = db.query(Subject).filter(Subject.teacher_id == self.user.id).all()
            db.close()
            self.grade_group_combo.blockSignals(True)
            self.grade_subject_combo.blockSignals(True)
            self.grade_group_combo.clear()
            self.grade_subject_combo.clear()
            for g in groups:
                self.grade_group_combo.addItem(g.name, g.id)
            for s in subjects:
                self.grade_subject_combo.addItem(s.name, s.id)
            self.grade_group_combo.blockSignals(False)
            self.grade_subject_combo.blockSignals(False)
            if groups:
                self.on_group_changed()
            else:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0,0, QTableWidgetItem("Нет групп. Создайте группы."))
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить данные: {e}")

    def on_group_changed(self):
        self.load_grade_table()

    def on_subject_changed(self):
        self.load_grade_table()

    def load_grade_table(self):
        group_id = self.grade_group_combo.currentData()
        subject_id = self.grade_subject_combo.currentData()
        if not group_id or not subject_id:
            self.gradeTable.setRowCount(1)
            self.gradeTable.setItem(0,0, QTableWidgetItem("Выберите группу и предмет"))
            return
        db = SessionLocal()
        try:
            students = db.query(User).join(StudentGroup).filter(StudentGroup.group_id == group_id, User.role == 'student').all()
            homeworks = db.query(Homework).filter(Homework.subject_id == subject_id).all()
            if not students:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0,0, QTableWidgetItem("В этой группе нет студентов"))
                return
            if not homeworks:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0,0, QTableWidgetItem("Нет заданий по этому предмету"))
                return
            self.gradeTable.setRowCount(len(students) * len(homeworks))
            row = 0
            for student in students:
                for hw in homeworks:
                    submission = db.query(Submission).filter(Submission.homework_id == hw.id, Submission.student_id == student.id).first()
                    self.gradeTable.setItem(row, 0, QTableWidgetItem(student.full_name))
                    self.gradeTable.setItem(row, 1, QTableWidgetItem(hw.title))
                    grade_str = str(submission.grade) if submission and submission.grade else "—"
                    self.gradeTable.setItem(row, 2, QTableWidgetItem(grade_str))
                    btn = QPushButton("Оценить/Изменить")
                    btn.clicked.connect(lambda checked, sid=student.id, hid=hw.id: self.set_grade_for_student(sid, hid))
                    self.gradeTable.setCellWidget(row, 3, btn)
                    row += 1
        except Exception as e:
            self.gradeTable.setRowCount(1)
            self.gradeTable.setItem(0,0, QTableWidgetItem(f"Ошибка: {e}"))
        finally:
            db.close()

    def set_grade_for_student(self, student_id, homework_id):
        grade, ok = QInputDialog.getInt(self, "Оценка", "Введите оценку (2-5):", 3, 2, 5)
        if ok:
            db = SessionLocal()
            try:
                submission = db.query(Submission).filter(Submission.homework_id == homework_id, Submission.student_id == student_id).first()
                hw = db.query(Homework).get(homework_id)
                if submission:
                    submission.grade = grade
                    submission.comment = f"Оценка изменена преподавателем {self.user.full_name}"
                else:
                    submission = Submission(
                        homework_id=homework_id,
                        student_id=student_id,
                        grade=grade,
                        comment=f"Оценка выставлена преподавателем {self.user.full_name}",
                        submitted_at=datetime.now()
                    )
                    db.add(submission)
                notif = Notification(user_id=student_id, message=f"Ваше задание '{hw.title}' оценено на {grade} баллов")
                db.add(notif)
                db.commit()
                QMessageBox.information(self, "Успех", "Оценка сохранена")
                self.load_grade_table()
            except Exception as e:
                QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить оценку: {e}")
            finally:
                db.close()

    # ================= ДЛЯ РОДИТЕЛЯ =================
    def createChildren(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.childrenTable = QTableWidget()
        self.childrenTable.setColumnCount(2)
        self.childrenTable.setHorizontalHeaderLabels(["Студент","Действие"])
        layout.addWidget(self.childrenTable)
        btn = QPushButton("➕ Привязать студента")
        btn.clicked.connect(self.linkStudent)
        layout.addWidget(btn)
        return page

    def loadChildren(self):
        db = SessionLocal()
        links = db.query(ParentStudent).filter(ParentStudent.parent_id == self.user.id).all()
        self.childrenTable.setRowCount(len(links))
        for i, link in enumerate(links):
            student = db.query(User).get(link.student_id)
            self.childrenTable.setItem(i,0, QTableWidgetItem(student.full_name))
            btn = QPushButton("Подробная успеваемость")
            btn.clicked.connect(lambda checked, sid=student.id: self.showDetailedProgress(sid))
            self.childrenTable.setCellWidget(i,1, btn)
        db.close()

    def linkStudent(self):
        db = SessionLocal()
        students = db.query(User).filter(User.role == 'student').all()
        if not students:
            QMessageBox.warning(self, "Ошибка", "Нет студентов")
            db.close()
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Привязать студента")
        layout = QFormLayout(dialog)
        student_cb = QComboBox()
        for s in students: student_cb.addItem(s.full_name, s.id)
        layout.addRow("Студент:", student_cb)
        btn = QPushButton("Привязать")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        if dialog.exec_():
            existing = db.query(ParentStudent).filter(ParentStudent.parent_id == self.user.id, ParentStudent.student_id == student_cb.currentData()).first()
            if existing:
                QMessageBox.warning(self, "Ошибка", "Студент уже привязан")
                db.close()
                return
            db.add(ParentStudent(parent_id=self.user.id, student_id=student_cb.currentData()))
            db.commit()
            QMessageBox.information(self, "Успех", "Студент привязан")
            self.loadChildren()
        db.close()

    def showDetailedProgress(self, student_id):
        db = SessionLocal()
        student = db.query(User).get(student_id)
        submissions = db.query(Submission).filter(Submission.student_id == student_id, Submission.grade != None).all()
        subjects_grades = {}
        for sub in submissions:
            hw = db.query(Homework).get(sub.homework_id)
            if hw:
                subject = db.query(Subject).get(hw.subject_id)
                if subject:
                    if subject.name not in subjects_grades:
                        subjects_grades[subject.name] = []
                    subjects_grades[subject.name].append(sub.grade)
        avg_by_subject = {subj: sum(grades)/len(grades) for subj, grades in subjects_grades.items()}
        total_avg = sum(avg_by_subject.values()) / len(avg_by_subject) if avg_by_subject else 0
        msg = f"<b>Успеваемость студента {student.full_name}</b><br/><br/>"
        msg += f"<b>Общий средний балл:</b> {total_avg:.2f}<br/><br/>"
        msg += "<b>Средний балл по предметам:</b><br/>"
        for subj, avg in avg_by_subject.items():
            msg += f"• {subj}: {avg:.2f}<br/>"
        msg += "<br/><b>Все оценки:</b><br/>"
        for sub in submissions:
            hw = db.query(Homework).get(sub.homework_id)
            subject = db.query(Subject).get(hw.subject_id) if hw else None
            msg += f"• {subject.name if subject else ''} – {hw.title if hw else ''}: {sub.grade}<br/>"
        db.close()
        dlg = QDialog(self)
        dlg.setWindowTitle("Успеваемость")
        dlg.setMinimumSize(500, 400)
        layout = QVBoxLayout(dlg)
        text = QTextEdit()
        text.setHtml(msg)
        text.setReadOnly(True)
        layout.addWidget(text)
        btn = QPushButton("Закрыть")
        btn.clicked.connect(dlg.accept)
        layout.addWidget(btn)
        dlg.exec_()
