from database import SessionLocal
from models import Submission, Notification

def grade_submission(submission_id, grade, comment=None):
    # grade должен быть целым от 2 до 5
    if grade < 2: grade = 2
    if grade > 5: grade = 5
    db = SessionLocal()
    try:
        sub = db.query(Submission).get(submission_id)
        if sub:
            sub.grade = grade
            sub.comment = comment
            notif = Notification(user_id=sub.student_id, message=f"Ваше задание оценено на {grade} баллов")
            db.add(notif)
            db.commit()
            return True
        return False
    finally:
        db.close()
