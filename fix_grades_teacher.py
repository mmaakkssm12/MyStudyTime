import re

with open('views/main_window.py', 'r') as f:
    content = f.read()

new_methods = '''
    # ---------- ВЫСТАВЛЕНИЕ ОЦЕНОК (исправленная версия) ----------
    def createGradeManagement(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        header = QHBoxLayout()
        header.addWidget(QLabel("Выберите группу и предмет для выставления оценок"))
        refresh_btn = QPushButton("🔄 Обновить списки")
        refresh_btn.clicked.connect(self.refresh_grade_data)
        header.addWidget(refresh_btn)
        layout.addLayout(header)
        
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
        
        self.gradeManagementWidget = page
        self.refresh_grade_data()
        return page
    
    def refresh_grade_data(self):
        db = SessionLocal()
        try:
            groups = db.query(Group).join(StudentGroup).distinct().all()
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
            
            if groups and subjects:
                self.load_grade_table()
            else:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0, 0, QTableWidgetItem("Нет данных. Создайте группы, предметы и студентов."))
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить данные: {e}")
    
    def load_grade_table(self):
        group_id = self.grade_group_combo.currentData()
        subject_id = self.grade_subject_combo.currentData()
        if not group_id or not subject_id:
            self.gradeTable.setRowCount(1)
            self.gradeTable.setItem(0, 0, QTableWidgetItem("Выберите группу и предмет"))
            return
        
        db = SessionLocal()
        try:
            students = db.query(User).join(StudentGroup).filter(StudentGroup.group_id == group_id, User.role == 'student').all()
            homeworks = db.query(Homework).filter(Homework.subject_id == subject_id).all()
            
            if not students:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0, 0, QTableWidgetItem("В этой группе нет студентов"))
                return
            if not homeworks:
                self.gradeTable.setRowCount(1)
                self.gradeTable.setItem(0, 0, QTableWidgetItem("Нет заданий по этому предмету"))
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
            self.gradeTable.setItem(0, 0, QTableWidgetItem(f"Ошибка: {e}"))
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
'''

# Находим начало старого метода createGradeManagement
start_idx = content.find('def createGradeManagement(self):')
if start_idx == -1:
    # Если не найден, вставим в конец класса (перед последним def)
    last_def = content.rfind('def ')
    insert_pos = content.rfind('\n', 0, last_def) + 1
    content = content[:insert_pos] + new_methods + content[insert_pos:]
else:
    # Ищем конец блока (следующий def createChildren)
    end_idx = content.find('def createChildren', start_idx)
    if end_idx == -1:
        end_idx = len(content)
    content = content[:start_idx] + new_methods + content[end_idx:]

with open('views/main_window.py', 'w') as f:
    f.write(content)

print("✅ Методы для выставления оценок обновлены. Перезапустите приложение.")
