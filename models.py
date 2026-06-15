from sqlalchemy import Column, Integer, String, Enum, DateTime, ForeignKey, Text, Time, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(Enum('student', 'teacher', 'parent'), nullable=False, default='student')
    biorhythm = Column(Enum('morning', 'evening', 'intermediate'), nullable=True)
    created_at = Column(DateTime, default=datetime.now)

class Group(Base):
    __tablename__ = 'groups'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    curator_id = Column(Integer, ForeignKey('users.id'))

class StudentGroup(Base):
    __tablename__ = 'student_groups'
    student_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    group_id = Column(Integer, ForeignKey('groups.id'), primary_key=True)

class Subject(Base):
    __tablename__ = 'subjects'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    teacher_id = Column(Integer, ForeignKey('users.id'))

class Schedule(Base):
    __tablename__ = 'schedules'
    id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey('subjects.id'))
    group_id = Column(Integer, ForeignKey('groups.id'))
    day_of_week = Column(Integer)
    start_time = Column(Time)
    end_time = Column(Time)
    location = Column(String(100))

class Homework(Base):
    __tablename__ = 'homeworks'
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    subject_id = Column(Integer, ForeignKey('subjects.id'))
    teacher_id = Column(Integer, ForeignKey('users.id'))
    deadline = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)

class HomeworkTarget(Base):
    __tablename__ = 'homework_targets'
    homework_id = Column(Integer, ForeignKey('homeworks.id'), primary_key=True)
    target_type = Column(Enum('student', 'group'), primary_key=True)
    target_id = Column(Integer, primary_key=True)

class Submission(Base):
    __tablename__ = 'submissions'
    id = Column(Integer, primary_key=True)
    homework_id = Column(Integer, ForeignKey('homeworks.id'))
    student_id = Column(Integer, ForeignKey('users.id'))
    file_path = Column(String(255))
    grade = Column(Integer)
    comment = Column(Text)
    submitted_at = Column(DateTime, default=datetime.now)

class ParentStudent(Base):
    __tablename__ = 'parent_student'
    parent_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    student_id = Column(Integer, ForeignKey('users.id'), primary_key=True)

class Notification(Base):
    __tablename__ = 'notifications'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    message = Column(Text)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
