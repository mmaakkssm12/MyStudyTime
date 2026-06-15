from database import SessionLocal
from models import Notification

def get_unread_count(user_id):
    db = SessionLocal()
    try:
        return db.query(Notification).filter(Notification.user_id == user_id, Notification.is_read == False).count()
    finally:
        db.close()

def mark_all_as_read(user_id):
    db = SessionLocal()
    try:
        db.query(Notification).filter(Notification.user_id == user_id, Notification.is_read == False).update({"is_read": True})
        db.commit()
    finally:
        db.close()
