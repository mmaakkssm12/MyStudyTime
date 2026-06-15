import hashlib
import random
from datetime import datetime, time, timedelta
from database import SessionLocal
from models import *

def fill_all():
    db = SessionLocal()
    
    # 1. Пользователи
    teacher = db.query(User).filter(User.role == 'teacher').first()
    student = db.query(User).filter(User.role == 'student').first()
    parent = db.query(User).filter(User.role == 'parent').first()
    
    if not teacher:
        teacher = User(
            username="ivanov",
            email="teacher@example.com",
            password_hash=hashlib.sha256("teacher123".encode()).hexdigest(),
            full_name="Иванов Иван Иванович",
            role="teacher",
            biorhythm="morning"
        )
        db.add(teacher)
    if not student:
        student = User(
            username="petrov",
            email="student@example.com",
            password_hash=hashlib.sha256("student123".encode()).hexdigest(),
            full_name="Петров Пётр Петрович",
            role="student",
            biorhythm="evening"
        )
        db.add(student)
    if not parent:
        parent = User(
            username="parent1",
            email="parent@example.com",
            password_hash=hashlib.sha256("parent123".encode()).hexdigest(),
            full_name="Сидорова Анна Васильевна",
            role="parent"
        )
        db.add(parent)
    db.commit()
    db.flush()
    
    # Связь родитель-студент
    if not db.query(ParentStudent).filter(ParentStudent.parent_id == parent.id, ParentStudent.student_id == student.id).first():
        db.add(ParentStudent(parent_id=parent.id, student_id=student.id))
    
    # Группа
    group = db.query(Group).first()
    if not group:
        group = Group(name="ИС-31", curator_id=teacher.id)
        db.add(group)
        db.commit()
        db.flush()
    if not db.query(StudentGroup).filter(StudentGroup.student_id == student.id).first():
        db.add(StudentGroup(student_id=student.id, group_id=group.id))
    
    # Предметы (8 штук)
    subjects_data = [
        "Математика", "Программирование", "Физика", "История",
        "Базы данных", "Web-разработка", "Английский язык", "Экономика"
    ]
    subjects = []
    for name in subjects_data:
        subj = db.query(Subject).filter(Subject.name == name, Subject.teacher_id == teacher.id).first()
        if not subj:
            subj = Subject(name=name, teacher_id=teacher.id)
            db.add(subj)
            db.flush()
        subjects.append(subj)
    
    # Расписание (ПН-ПТ, 4 пары в день)
    days = [0,1,2,3,4]  # ПН-ПТ
    time_slots = [
        (9,0,10,30), (11,0,12,30), (14,0,15,30), (16,0,17,30)
    ]
    locations = ["Ауд. 101", "Ауд. 202", "Ауд. 303", "Ауд. 404", "Ауд. 505", "Ауд. 606", "Ауд. 707", "Ауд. 808"]
    for i, subj in enumerate(subjects):
        day = days[i % len(days)]
        start_h, start_m, end_h, end_m = time_slots[i % len(time_slots)]
        loc = locations[i % len(locations)]
        if not db.query(Schedule).filter(
            Schedule.subject_id == subj.id,
            Schedule.group_id == group.id,
            Schedule.day_of_week == day,
            Schedule.start_time == time(start_h, start_m)
        ).first():
            db.add(Schedule(
                subject_id=subj.id,
                group_id=group.id,
                day_of_week=day,
                start_time=time(start_h, start_m),
                end_time=time(end_h, end_m),
                location=loc
            ))
    
    # Задания (8 штук)
    now = datetime.now()
    hw_titles = [
        "Решить задачи №15-20", "Написать программу на Python",
        "Подготовить доклад по физике", "Эссе по истории",
        "Создать ER-диаграмму", "Верстка макета",
        "Перевод текста", "Анализ рынка"
    ]
    for i, subj in enumerate(subjects):
        hw = Homework(
            title=hw_titles[i],
            description=f"Описание задания по {subj.name}",
            subject_id=subj.id,
            teacher_id=teacher.id,
            deadline=now + timedelta(days=random.randint(1,10))
        )
        db.add(hw)
        db.flush()
        db.add(HomeworkTarget(homework_id=hw.id, target_type="student", target_id=student.id))
    
    # Сданные работы с оценками от 2 до 5 (для 7 заданий)
    homeworks = db.query(Homework).all()
    grades_count = 0
    for hw in homeworks[:7]:
        grade = random.randint(2, 5)
        sub = Submission(
            homework_id=hw.id,
            student_id=student.id,
            grade=grade,
            submitted_at=now - timedelta(days=random.randint(1,5))
        )
        db.add(sub)
        db.add(Notification(
            user_id=student.id,
            message=f"Ваше задание '{hw.title}' оценено на {grade} баллов",
            is_read=False
        ))
        grades_count += 1
    
    # Уведомление о новом задании (для невыполненного)
    db.add(Notification(
        user_id=student.id,
        message=f"Новое задание: {homeworks[-1].title}",
        is_read=False
    ))
    
    db.commit()
    print("✅ База данных успешно заполнена!")
    print("   Студент: student@example.com / student123")
    print("   Преподаватель: teacher@example.com / teacher123")
    print("   Родитель: parent@example.com / parent123")
    db.close()

if __name__ == "__main__":
    fill_all()
