from database import SessionLocal
from models import Schedule, Subject, User, Group, StudentGroup

def get_schedule_for_user(user):
    db = SessionLocal()
    try:
        if user.role == 'student':
            groups = [sg.group_id for sg in db.query(StudentGroup).filter(StudentGroup.student_id == user.id)]
            schedules = db.query(Schedule).filter(Schedule.group_id.in_(groups)).all()
        elif user.role == 'teacher':
            subjects = [s.id for s in db.query(Subject).filter(Subject.teacher_id == user.id)]
            schedules = db.query(Schedule).filter(Schedule.subject_id.in_(subjects)).all()
        else:
            schedules = []
        return schedules
    finally:
        db.close()

def add_schedule(subject_id, group_id, day_of_week, start_time, end_time, location):
    db = SessionLocal()
    try:
        s = Schedule(
            subject_id=subject_id, group_id=group_id, day_of_week=day_of_week,
            start_time=start_time, end_time=end_time, location=location
        )
        db.add(s)
        db.commit()
        return s
    finally:
        db.close()
