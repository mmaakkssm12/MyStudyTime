from database import SessionLocal
from models import User, Group, Subject, Schedule, Homework, HomeworkTarget, StudentGroup
from datetime import datetime, time, timedelta
import hashlib

def hash_password(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()

def create_demo_data():
    db = SessionLocal()
    try:
        # Проверяем, есть ли уже данные
        if db.query(User).count() > 0:
            print("База уже содержит данные. Пропускаем создание демо-данных.")
            return

        # 1. Создаём преподавателя
        teacher = User(
            username="ivanov",
            email="teacher@example.com",
            password_hash=hash_password("teacher123"),
            full_name="Иванов Иван Иванович",
            role="teacher",
            biorhythm="morning"
        )
        db.add(teacher)
        db.flush()

        # 2. Создаём студента
        student = User(
            username="petrov",
            email="student@example.com",
            password_hash=hash_password("student123"),
            full_name="Петров Пётр Петрович",
            role="student",
            biorhythm="evening"
        )
        db.add(student)
        db.flush()

        # 3. Создаём родителя
        parent = User(
            username="parent1",
            email="parent@example.com",
            password_hash=hash_password("parent123"),
            full_name="Сидорова Анна Васильевна",
            role="parent"
        )
        db.add(parent)
        db.flush()

        # 4. Связь родитель-студент
        from models import ParentStudent
        ps = ParentStudent(parent_id=parent.id, student_id=student.id)
        db.add(ps)

        # 5. Создаём группу
        group = Group(name="ИС-31", curator_id=teacher.id)
        db.add(group)
        db.flush()

        # 6. Студент в группе
        sg = StudentGroup(student_id=student.id, group_id=group.id)
        db.add(sg)

        # 7. Предметы
        subjects_data = [
            ("Математика", teacher.id),
            ("Программирование", teacher.id),
            ("Физика", teacher.id),
            ("История", teacher.id)
        ]
        subjects = []
        for name, t_id in subjects_data:
            subj = Subject(name=name, teacher_id=t_id)
            db.add(subj)
            db.flush()
            subjects.append(subj)

        # 8. Расписание (для группы ИС-31)
        schedule_items = [
            (subjects[0].id, group.id, 0, time(9,0), time(10,30), "Ауд. 101"),
            (subjects[1].id, group.id, 1, time(11,0), time(12,30), "Ауд. 202"),
            (subjects[2].id, group.id, 2, time(14,0), time(15,30), "Ауд. 303"),
            (subjects[3].id, group.id, 3, time(10,0), time(11,30), "Ауд. 404"),
        ]
        for subj_id, gr_id, dow, start, end, loc in schedule_items:
            sched = Schedule(
                subject_id=subj_id,
                group_id=gr_id,
                day_of_week=dow,
                start_time=start,
                end_time=end,
                location=loc
            )
            db.add(sched)

        # 9. Задания (домашние работы) для студента
        now = datetime.now()
        homework1 = Homework(
            title="Решить задачи по математике",
            description="№ 15-20, стр. 45",
            subject_id=subjects[0].id,
            teacher_id=teacher.id,
            deadline=now + timedelta(days=2)
        )
        db.add(homework1)
        db.flush()
        target1 = HomeworkTarget(homework_id=homework1.id, target_type="student", target_id=student.id)
        db.add(target1)

        homework2 = Homework(
            title="Написать программу на Python",
            description="Калькулятор с GUI",
            subject_id=subjects[1].id,
            teacher_id=teacher.id,
            deadline=now + timedelta(days=5)
        )
        db.add(homework2)
        db.flush()
        target2 = HomeworkTarget(homework_id=homework2.id, target_type="group", target_id=group.id)
        db.add(target2)

        db.commit()
        print("✅ Демо-данные успешно добавлены!")
        print(f"   Студент: {student.email} / student123")
        print(f"   Преподаватель: {teacher.email} / teacher123")
        print(f"   Родитель: {parent.email} / parent123")
    except Exception as e:
        db.rollback()
        print(f"Ошибка: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    create_demo_data()
