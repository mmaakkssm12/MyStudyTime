import re

with open('views/main_window.py', 'r') as f:
    content = f.read()

# 1. Убираем надпись "Доступно только для студентов" для преподавателя
old_deadlines_block = r'''        if self.user.role == 'student':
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
            self.deadlinesList.addItem("Доступно только для студентов")'''

new_deadlines_block = '''        if self.user.role == 'student':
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
            # Для преподавателя и родителя показываем последние созданные задания
            homeworks = get_homeworks_for_user(self.user)
            if homeworks:
                self.deadlinesList.clear()
                for hw in homeworks[:5]:
                    self.deadlinesList.addItem(f"📘 {hw.title} – срок {hw.deadline.strftime('%d.%m %H:%M')}")
            else:
                self.deadlinesList.addItem("Нет активных заданий")'''

content = re.sub(old_deadlines_block, new_deadlines_block, content, flags=re.DOTALL)

# 2. Исправляем createGradeManagement
old_cgm = r'''    def createGradeManagement\(self\):
        page = QWidget\(\)\n        layout = QVBoxLayout\(page\)\n        layout\.addWidget\(QLabel\("Выберите группу и предмет для выставления оценок"\)\)\n\n        filter_layout = QHBoxLayout\(\)\n        filter_layout\.addWidget\(QLabel\("Группа:"\)\)\n        self\.grade_group_combo = QComboBox\(\)\n        self\.grade_group_combo\.currentIndexChanged\.connect\(self\.load_grade_table\)\n        filter_layout\.addWidget\(self\.grade_group_combo\)\n\n        filter_layout\.addWidget\(QLabel\("Предмет:"\)\)\n        self\.grade_subject_combo = QComboBox\(\)\n        self\.grade_subject_combo\.currentIndexChanged\.connect\(self\.load_grade_table\)\n        filter_layout\.addWidget\(self\.grade_subject_combo\)\n\n        layout\.addLayout\(filter_layout\)\n\n        self\.gradeTable = QTableWidget\(\)\n        self\.gradeTable\.setColumnCount\(4\)\n        self\.gradeTable\.setHorizontalHeaderLabels\(\["Студент", "Задание", "Оценка", "Действие"\]\)\n        self\.gradeTable\.horizontalHeader\(\)\.setSectionResizeMode\(QHeaderView\.Stretch\)\n        layout\.addWidget\(self\.gradeTable\)\n\n        db = SessionLocal\(\)\n        groups = db\.query\(Group\)\.join\(StudentGroup\)\.distinct\(\)\.all\(\)\n        subjects = db\.query\(Subject\)\.filter\(Subject\.teacher_id == self\.user\.id\)\.all\(\)\n        db\.close\(\)\n\n        for g in groups:\n            self\.grade_group_combo\.addItem\(g\.name, g\.id\)\n        for s in subjects:\n            self\.grade_subject_combo\.addItem\(s\.name, s\.id\)\n\n        self\.gradeManagementWidget = page\n        return page'''

new_cgm = '''    def createGradeManagement(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Выберите группу и предмет для выставления оценок"))

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Группа:"))
        self.grade_group_combo = QComboBox()
        self.grade_group_combo.currentIndexChanged.connect(self.load_grade_table)
        filter_layout.addWidget(self.grade_group_combo)

        filter_layout.addWidget(QLabel("Предмет:"))
        self.grade_subject_combo = QComboBox()
        self.grade_subject_combo.currentIndexChanged.connect(self.load_grade_table)
        filter_layout.addWidget(self.grade_subject_combo)

        layout.addLayout(filter_layout)

        self.gradeTable = QTableWidget()
        self.gradeTable.setColumnCount(4)
        self.gradeTable.setHorizontalHeaderLabels(["Студент", "Задание", "Оценка", "Действие"])
        self.gradeTable.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.gradeTable)

        db = SessionLocal()
        groups = db.query(Group).join(StudentGroup).distinct().all()
        subjects = db.query(Subject).filter(Subject.teacher_id == self.user.id).all()
        db.close()

        self.grade_group_combo.clear()
        self.grade_subject_combo.clear()
        for g in groups:
            self.grade_group_combo.addItem(g.name, g.id)
        for s in subjects:
            self.grade_subject_combo.addItem(s.name, s.id)

        if groups and subjects:
            self.load_grade_table()

        self.gradeManagementWidget = page
        return page'''

content = re.sub(old_cgm, new_cgm, content, flags=re.DOTALL)

with open('views/main_window.py', 'w') as f:
    f.write(content)

print("✅ Исправления внесены. Перезапустите приложение: python main.py")
