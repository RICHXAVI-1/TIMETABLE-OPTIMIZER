from app import db
from datetime import datetime
from sqlalchemy import ForeignKey, String, Integer, Boolean, Time, Text
from sqlalchemy.orm import relationship

# Association table for many-to-many relationship between Course and Lecturer
course_lecturer = db.Table(
    'course_lecturer',
    db.Column('course_id', Integer, ForeignKey('course.id'), primary_key=True),
    db.Column('lecturer_id', Integer, ForeignKey('lecturer.id'), primary_key=True)
)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(100), nullable=False)
    credits = db.Column(db.Integer, nullable=False)
    duration_hours = db.Column(db.Integer, nullable=False)  # Duration in hours
    sessions_per_week = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to Lecturer through association table
    lecturers = relationship('Lecturer', secondary=course_lecturer, backref='courses')
    
    # Relationship to Timetable
    timetable_entries = relationship('TimetableEntry', backref='course', cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Course {self.code}: {self.title}>"

class Lecturer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to LecturerAvailability
    availabilities = relationship('LecturerAvailability', backref='lecturer', cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Lecturer {self.name}>"

class Hall(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    has_projector = db.Column(db.Boolean, default=False)
    has_ac = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to Timetable
    timetable_entries = relationship('TimetableEntry', backref='hall', cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Hall {self.name} (Capacity: {self.capacity})>"

class LecturerAvailability(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    lecturer_id = db.Column(db.Integer, db.ForeignKey('lecturer.id'), nullable=False)
    day_of_week = db.Column(db.String(10), nullable=False)  # Monday, Tuesday, etc.
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Availability: {self.lecturer.name} - {self.day_of_week} {self.start_time}-{self.end_time}>"

class TimetableEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    hall_id = db.Column(db.Integer, db.ForeignKey('hall.id'), nullable=False)
    day_of_week = db.Column(db.String(10), nullable=False)  # Monday, Tuesday, etc.
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    session_number = db.Column(db.Integer, default=1)  # For multiple sessions per week
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Timetable: {self.course.code} - {self.day_of_week} {self.start_time}-{self.end_time} in {self.hall.name}>"

class Settings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.String(5), default="08:00")  # Format: HH:MM
    end_time = db.Column(db.String(5), default="15:00")    # Format: HH:MM
    days_of_week = db.Column(db.String(100), default="Monday,Tuesday,Wednesday,Thursday,Friday")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Settings: {self.start_time}-{self.end_time}, {self.days_of_week}>"
    
    def get_days_list(self):
        return self.days_of_week.split(',')
