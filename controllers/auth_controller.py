from database import SessionLocal
from models import User, Group, Subject, StudentGroup, Schedule, Notification
from utils.helpers import hash_password
from datetime import datetime, time
import random

def register_user(username, email, password, full_name, role, biorhythm):
    db = SessionLocal()
    try:
        if db.query(User).filter((User.username == username) | (User.email == email)).first():
            raise Exception("Пользователь уже существует")
        
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role=role,
            biorhythm=biorhythm,
            created_at=datetime.now()
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Студент -> добавляем в группу по умолчанию
        if role == 'student':
            group = db.query(Group).first()
            if not group:
                group = Group(name="Общая", curator_id=None)
                db.add(group)
                db.commit()
                db.refresh(group)
            db.add(StudentGroup(student_id=user.id, group_id=group.id))
            db.add(Notification(
                user_id=user.id,
                message=f"Добро пожаловать! Вы добавлены в группу '{group.name}'.",
                is_read=False
            ))
            db.commit()
        
        # Преподаватель -> создаём стартовую группу и предметы
        if role == 'teacher':
            default_group = Group(name=f"Группа {full_name}", curator_id=user.id)
            db.add(default_group)
            db.commit()
            db.refresh(default_group)
            
            default_subjects = ["Математика", "Программирование", "Физика", "Английский язык"]
            for subj_name in random.sample(default_subjects, 3):
                subject = Subject(name=subj_name, teacher_id=user.id)
                db.add(subject)
                db.flush()
                days = random.sample([0,1,2,3,4], 2)
                times = [(9,0,10,30), (11,0,12,30), (14,0,15,30)]
                for day in days:
                    start_h, start_m, end_h, end_m = random.choice(times)
                    db.add(Schedule(
                        subject_id=subject.id,
                        group_id=default_group.id,
                        day_of_week=day,
                        start_time=time(start_h, start_m),
                        end_time=time(end_h, end_m),
                        location="Ауд. 101"
                    ))
            db.add(Notification(
                user_id=user.id,
                message=f"Добро пожаловать! Для вас создана группа '{default_group.name}' и начальные предметы.",
                is_read=False
            ))
            db.commit()
        
        return user
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

def authenticate_user(email, password, role):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email, User.role == role).first()
        if user and user.password_hash == hash_password(password):
            return user
        return None
    finally:
        db.close()
