import hashlib
import random
from datetime import datetime, time, timedelta
from database import SessionLocal, engine
from models import Base, User, Group, StudentGroup, Subject, Schedule, Homework, HomeworkTarget, Submission, ParentStudent, Notification

# Сброс всех таблиц
Base.metadata.drop_all(engine)
Base.metadata.create_all(engine)

db = SessionLocal()

# --- Пользователи ---
# Преподаватели (5)
teachers = []
for i in range(1, 6):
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

# Студенты (20)
students = []
for i in range(1, 21):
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

# Родители (5)
parents = []
for i in range(1, 6):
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

# Связи родитель-студент (каждый родитель связан с 2-3 студентами)
for parent in parents:
    for _ in range(random.randint(2,3)):
        if students:
            stud = random.choice(students)
            if not db.query(ParentStudent).filter(ParentStudent.parent_id==parent.id, ParentStudent.student_id==stud.id).first():
                db.add(ParentStudent(parent_id=parent.id, student_id=stud.id))

# Группы (5)
groups = []
group_names = ["ИС-31", "ИС-32", "ИС-33", "ПИ-41", "ПИ-42"]
for name in group_names:
    curator = random.choice(teachers)
    g = Group(name=name, curator_id=curator.id)
    db.add(g)
    groups.append(g)
db.flush()

# Распределение студентов по группам (равномерно, каждый студент в одной группе)
for i, stud in enumerate(students):
    group = groups[i % len(groups)]
    db.add(StudentGroup(student_id=stud.id, group_id=group.id))

# --- Предметы (15) ---
subject_names = [
    "Математика", "Программирование", "Физика", "История", "Базы данных",
    "Web-разработка", "Английский язык", "Экономика", "Химия", "Биология",
    "Философия", "Правоведение", "Литература", "География", "Искусственный интеллект"
]
subjects = []
for teacher in teachers:
    # Каждый преподаватель ведёт 3-5 предметов
    for name in random.sample(subject_names, random.randint(3,5)):
        subj = Subject(name=name, teacher_id=teacher.id)
        # избегаем дубликатов предметов у одного преподавателя
        if not db.query(Subject).filter(Subject.name==name, Subject.teacher_id==teacher.id).first():
            db.add(subj)
            subjects.append(subj)
db.flush()

# Если предметов меньше 10, добавим ещё
if len(subjects) < 10:
    for name in subject_names:
        if not db.query(Subject).filter(Subject.name==name).first():
            subj = Subject(name=name, teacher_id=random.choice(teachers).id)
            db.add(subj)
            subjects.append(subj)
db.flush()

# --- Расписание для каждой группы (ПН-ПТ, по 4 пары в день) ---
days = [0,1,2,3,4]
time_slots = [(9,0,10,30), (11,0,12,30), (14,0,15,30), (16,0,17,30)]
locations = ["Ауд. 101","Ауд. 202","Ауд. 303","Ауд. 404","Ауд. 505","Ауд. 606","Ауд. 707","Ауд. 808"]
for group in groups:
    used_slots = set()
    for day in days:
        for slot in time_slots:
            if (day, slot) in used_slots:
                continue
            subject = random.choice(subjects)
            start_h, start_m, end_h, end_m = slot
            loc = random.choice(locations)
            db.add(Schedule(
                subject_id=subject.id,
                group_id=group.id,
                day_of_week=day,
                start_time=time(start_h, start_m),
                end_time=time(end_h, end_m),
                location=loc
            ))
            used_slots.add((day, slot))

# --- Задания (по 2-3 на предмет) ---
now = datetime.now()
for subj in subjects:
    for _ in range(random.randint(2,3)):
        hw = Homework(
            title=f"Задание по {subj.name} #{random.randint(1,100)}",
            description=f"Выполнить упражнения, подготовить доклад, решить задачи.",
            subject_id=subj.id,
            teacher_id=subj.teacher_id,
            deadline=now + timedelta(days=random.randint(1,14))
        )
        db.add(hw)
        db.flush()
        # Назначение: либо на группу, либо на отдельных студентов
        if random.choice([True, False]):
            target_groups = random.sample(groups, random.randint(1,2))
            for gr in target_groups:
                db.add(HomeworkTarget(homework_id=hw.id, target_type="group", target_id=gr.id))
        else:
            target_students = random.sample(students, random.randint(1,5))
            for stud in target_students:
                db.add(HomeworkTarget(homework_id=hw.id, target_type="student", target_id=stud.id))

# --- Сдачи и оценки (70% сданных, 90% из них с оценкой) ---
all_homeworks = db.query(Homework).all()
for hw in all_homeworks:
    targets = db.query(HomeworkTarget).filter(HomeworkTarget.homework_id == hw.id).all()
    for target in targets:
        if target.target_type == "student":
            stud_ids = [target.target_id]
        else:
            group_students = db.query(StudentGroup).filter(StudentGroup.group_id == target.target_id).all()
            stud_ids = [sg.student_id for sg in group_students]
        for sid in stud_ids:
            if random.random() < 0.7:  # 70% сдало
                grade = random.randint(2,5) if random.random() < 0.9 else None
                sub = Submission(
                    homework_id=hw.id,
                    student_id=sid,
                    grade=grade,
                    submitted_at=now - timedelta(days=random.randint(0,5))
                )
                db.add(sub)
                if grade:
                    db.add(Notification(
                        user_id=sid,
                        message=f"Ваше задание '{hw.title}' оценено на {grade} баллов",
                        is_read=False
                    ))
            else:
                db.add(Notification(
                    user_id=sid,
                    message=f"Приближается дедлайн задания '{hw.title}'",
                    is_read=False
                ))

db.commit()
print("✅ База данных успешно заполнена большим объёмом демо-данных!")
print(f"   Студенты: student1@example.com ... student20@example.com (пароль student123)")
print(f"   Преподаватели: teacher1@example.com ... teacher5@example.com (пароль teacher123)")
print(f"   Родители: parent1@example.com ... parent5@example.com (пароль parent123)")
db.close()
