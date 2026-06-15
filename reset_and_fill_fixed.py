import hashlib
import random
from datetime import datetime, time, timedelta
from database import engine, SessionLocal
from models import Base, User, Group, StudentGroup, Subject, Schedule, Homework, HomeworkTarget, Submission, ParentStudent, Notification

# Пересоздаём таблицы
Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)

db = SessionLocal()

# Преподаватели (3)
teachers = []
for i in range(1, 4):
    t = User(
        username=f"teacher{i}",
        email=f"teacher{i}@example.com",
        password_hash=hashlib.sha256("teacher123".encode()).hexdigest(),
        full_name=f"Преподаватель {i}",
        role="teacher",
        biorhythm=random.choice(["morning","evening","intermediate"])
    )
    db.add(t)
    teachers.append(t)

# Студенты (5)
students = []
for i in range(1, 6):
    s = User(
        username=f"student{i}",
        email=f"student{i}@example.com",
        password_hash=hashlib.sha256("student123".encode()).hexdigest(),
        full_name=f"Студент {i}",
        role="student",
        biorhythm=random.choice(["morning","evening","intermediate"])
    )
    db.add(s)
    students.append(s)

# Родители (2)
parents = []
for i in range(1, 3):
    p = User(
        username=f"parent{i}",
        email=f"parent{i}@example.com",
        password_hash=hashlib.sha256("parent123".encode()).hexdigest(),
        full_name=f"Родитель {i}",
        role="parent"
    )
    db.add(p)
    parents.append(p)
db.flush()

# Связи родитель-студент
for parent in parents:
    chosen = random.sample(students, random.randint(1,2))
    for stud in chosen:
        db.add(ParentStudent(parent_id=parent.id, student_id=stud.id))

# Группы
groups = []
group_names = ["ИС-31", "ИС-32"]
for name in group_names:
    curator = random.choice(teachers)
    g = Group(name=name, curator_id=curator.id)
    db.add(g)
    groups.append(g)
db.flush()

# Распределение студентов по группам
for i, stud in enumerate(students):
    group = groups[i % len(groups)]
    db.add(StudentGroup(student_id=stud.id, group_id=group.id))

# Предметы для каждого преподавателя
subject_names = ["Математика", "Программирование", "Физика", "История", "Базы данных", "Web-разработка", "Английский язык"]
subjects = []
for teacher in teachers:
    for name in random.sample(subject_names, random.randint(3,5)):
        subj = Subject(name=name, teacher_id=teacher.id)
        db.add(subj)
        subjects.append(subj)
db.flush()

# Расписание для каждой группы (ПН-ПТ)
days = [0,1,2,3,4]
time_slots = [(9,0,10,30), (11,0,12,30), (14,0,15,30), (16,0,17,30)]
locations = ["Ауд. 101","Ауд. 202","Ауд. 303","Ауд. 404"]
for group in groups:
    group_subjects = random.sample(subjects, min(5, len(subjects)))
    for day in days:
        for slot in random.sample(time_slots, min(3, len(time_slots))):
            subj = random.choice(group_subjects)
            start_h, start_m, end_h, end_m = slot
            loc = random.choice(locations)
            db.add(Schedule(
                subject_id=subj.id,
                group_id=group.id,
                day_of_week=day,
                start_time=time(start_h, start_m),
                end_time=time(end_h, end_m),
                location=loc
            ))

# Задания (по 2-3 на предмет)
now = datetime.now()
for subj in subjects:
    for _ in range(random.randint(2,3)):
        hw = Homework(
            title=f"Задание по {subj.name}",
            description=f"Описание задания по {subj.name}",
            subject_id=subj.id,
            teacher_id=subj.teacher_id,
            deadline=now + timedelta(days=random.randint(1,10))
        )
        db.add(hw)
        db.flush()
        # Назначение на группу (90%) или на студента (10%)
        if random.random() < 0.9:
            target_group = random.choice(groups)
            db.add(HomeworkTarget(homework_id=hw.id, target_type="group", target_id=target_group.id))
        else:
            target_student = random.choice(students)
            db.add(HomeworkTarget(homework_id=hw.id, target_type="student", target_id=target_student.id))

# Сдачи и оценки (только 2-5)
homeworks = db.query(Homework).all()
for hw in homeworks:
    targets = db.query(HomeworkTarget).filter(HomeworkTarget.homework_id == hw.id).all()
    for target in targets:
        if target.target_type == "student":
            stud_ids = [target.target_id]
        else:
            group_students = db.query(StudentGroup).filter(StudentGroup.group_id == target.target_id).all()
            stud_ids = [sg.student_id for sg in group_students]
        for sid in stud_ids:
            if random.random() < 0.8:  # 80% студентов сдали
                grade = random.randint(2,5)  # Оценка от 2 до 5
                db.add(Submission(
                    homework_id=hw.id,
                    student_id=sid,
                    grade=grade,
                    submitted_at=now - timedelta(days=random.randint(0,5))
                ))
                db.add(Notification(
                    user_id=sid,
                    message=f"Ваше задание '{hw.title}' оценено на {grade} баллов",
                    is_read=False
                ))

db.commit()
print("✅ База данных сброшена и заполнена корректными демо-данными (оценки от 2 до 5)")
print(f"   Студенты: student1@example.com ... student5@example.com (пароль student123)")
print(f"   Преподаватели: teacher1@example.com ... teacher3@example.com (пароль teacher123)")
print(f"   Родители: parent1@example.com, parent2@example.com (пароль parent123)")
db.close()
