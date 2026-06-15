from database import SessionLocal
from models import Homework, HomeworkTarget, Submission, Notification, User, Subject, StudentGroup
from datetime import datetime

def create_homework(title, description, subject_id, teacher_id, deadline, target_type, target_id):
    db = SessionLocal()
    try:
        hw = Homework(
            title=title, description=description, subject_id=subject_id,
            teacher_id=teacher_id, deadline=deadline, created_at=datetime.now()
        )
        db.add(hw)
        db.commit()
        target = HomeworkTarget(homework_id=hw.id, target_type=target_type, target_id=target_id)
        db.add(target)
        if target_type == 'student':
            notif = Notification(user_id=target_id, message=f"Новое задание: {title}")
            db.add(notif)
        else:
            students = db.query(StudentGroup).filter(StudentGroup.group_id == target_id).all()
            for sg in students:
                notif = Notification(user_id=sg.student_id, message=f"Новое задание для группы: {title}")
                db.add(notif)
        db.commit()
        return hw
    finally:
        db.close()

def get_homeworks_for_user(user):
    db = SessionLocal()
    try:
        if user.role == 'student':
            groups = [sg.group_id for sg in db.query(StudentGroup).filter(StudentGroup.student_id == user.id)]
            hws = db.query(Homework).join(HomeworkTarget).filter(
                (HomeworkTarget.target_type == 'student') & (HomeworkTarget.target_id == user.id) |
                (HomeworkTarget.target_type == 'group') & (HomeworkTarget.target_id.in_(groups))
            ).distinct().all()
        elif user.role == 'teacher':
            subjects = [s.id for s in db.query(Subject).filter(Subject.teacher_id == user.id)]
            hws = db.query(Homework).filter(Homework.subject_id.in_(subjects)).all()
        else:
            hws = []
        return hws
    finally:
        db.close()

def submit_homework(homework_id, student_id):
    db = SessionLocal()
    try:
        sub = Submission(homework_id=homework_id, student_id=student_id, submitted_at=datetime.now())
        db.add(sub)
        hw = db.query(Homework).get(homework_id)
        teacher = db.query(User).get(hw.teacher_id)
        if teacher:
            notif = Notification(user_id=teacher.id, message=f"Студент сдал задание: {hw.title}")
            db.add(notif)
        db.commit()
        return sub
    finally:
        db.close()
