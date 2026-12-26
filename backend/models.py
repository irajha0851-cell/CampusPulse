from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import JSON

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    timetable = db.relationship("Timetable", backref="user", cascade="all, delete-orphan")
    tasks = db.relationship("Task", backref="user", cascade="all, delete-orphan")
    attendance = db.relationship("Attendance", backref="user", cascade="all, delete-orphan")
    saved_items = db.relationship("SavedItem", backref="user", cascade="all, delete-orphan")
    profile = db.relationship("StudentProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "created_at": self.created_at.isoformat() + "Z"}


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    department = db.Column(db.String(160), nullable=False, default="")
    semester = db.Column(db.String(80), nullable=False, default="")
    section = db.Column(db.String(40), nullable=False, default="")
    college = db.Column(db.String(180), nullable=False, default="")
    student_id = db.Column(db.String(80), nullable=False, default="")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self):
        return {"name": self.user.name, "email": self.user.email, "department": self.department, "semester": self.semester, "section": self.section, "college": self.college, "student_id": self.student_id}


class Timetable(db.Model):
    __tablename__ = "timetable"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = db.Column(db.String(140), nullable=False)
    faculty = db.Column(db.String(140), nullable=True)
    room = db.Column(db.String(100), nullable=True)
    day = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.String(5), nullable=False)
    end_time = db.Column(db.String(5), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    __table_args__ = (db.CheckConstraint("day >= 0 AND day <= 6", name="ck_timetable_day"),)

    def to_dict(self):
        return {"id": self.id, "day": self.day, "start": self.start_time, "end": self.end_time, "subject": self.subject, "room": self.room or "", "faculty": self.faculty or ""}


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    due_date = db.Column(db.Date, nullable=True, index=True)
    priority = db.Column(db.String(12), nullable=False, default="Medium")
    status = db.Column(db.String(16), nullable=False, default="open", index=True)
    category = db.Column(db.String(100), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (db.CheckConstraint("priority IN ('Low','Medium','High')", name="ck_task_priority"), db.CheckConstraint("status IN ('open','completed')", name="ck_task_status"))

    def to_dict(self):
        return {"id": self.id, "title": self.title, "description": self.description, "due": self.due_date.isoformat() if self.due_date else "", "priority": self.priority, "status": self.status, "done": self.status == "completed", "course": self.category, "category": self.category, "created_at": self.created_at.isoformat() + "Z", "updated_at": self.updated_at.isoformat() + "Z"}


class Attendance(db.Model):
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = db.Column(db.String(140), nullable=False)
    attended_classes = db.Column(db.Integer, nullable=False, default=0)
    total_classes = db.Column(db.Integer, nullable=False, default=0)
    target_percentage = db.Column(db.Float, nullable=False, default=75)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (db.CheckConstraint("attended_classes >= 0 AND total_classes >= attended_classes", name="ck_attendance_counts"), db.CheckConstraint("target_percentage > 0 AND target_percentage <= 100", name="ck_attendance_target"))

    def to_dict(self):
        percentage = (100 * self.attended_classes / self.total_classes) if self.total_classes else 0.0
        if self.total_classes == 0:
            can_miss, needed, message = 0, 1, "Attend your first class to establish your attendance percentage."
        elif percentage >= self.target_percentage:
            can_miss = max(0, int((100 * self.attended_classes - self.target_percentage * self.total_classes) // self.target_percentage))
            needed = 0
            message = f"You can miss {can_miss} class{'es' if can_miss != 1 else ''} and stay at target."
        elif self.target_percentage == 100:
            can_miss, needed, message = 0, None, "A 100% target cannot be reached after missed classes."
        else:
            can_miss = 0
            needed = max(0, int(-(-(self.target_percentage * self.total_classes - 100 * self.attended_classes) // (100 - self.target_percentage))))
            message = f"Attend the next {needed} class{'es' if needed != 1 else ''} to reach your target."
        return {"id": self.id, "subject": self.subject, "attended": self.attended_classes, "total": self.total_classes, "target": self.target_percentage, "percentage": round(percentage, 2), "can_miss": can_miss, "classes_needed": needed, "guidance": message, "updated_at": self.updated_at.isoformat() + "Z"}


class Event(db.Model):
    __tablename__ = "events"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    location = db.Column(db.String(180), nullable=False, default="")
    event_date = db.Column(db.Date, nullable=False, index=True)
    event_time = db.Column(db.String(5), nullable=False, default="12:00")
    category = db.Column(db.String(80), nullable=False, default="Community")
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self):
        return {"id": str(self.id), "title": self.title, "description": self.description, "location": self.location, "date": self.event_date.isoformat(), "time": self.event_time, "category": self.category, "sample": self.owner_id is None, "owner_id": self.owner_id}


class Notice(db.Model):
    __tablename__ = "notices"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    category = db.Column(db.String(80), nullable=False, default="Campus")
    important = db.Column(db.Boolean, nullable=False, default=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    published_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    def to_dict(self):
        return {"id": str(self.id), "title": self.title, "body": self.description, "category": self.category, "important": self.important, "date": self.published_at.date().isoformat(), "sample": self.owner_id is None, "owner_id": self.owner_id}


class SavedItem(db.Model):
    __tablename__ = "saved_items"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = db.Column(db.String(20), nullable=False)
    item_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "item_type", "item_id", name="uq_saved_user_item"), db.CheckConstraint("item_type IN ('notice','event','opportunity','resource')", name="ck_saved_type"))

    def to_dict(self):
        return {"id": self.id, "type": self.item_type, "item_id": str(self.item_id), "created_at": self.created_at.isoformat() + "Z"}


class CatalogItem(db.Model):
    __tablename__ = "catalog_items"
    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(20), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    details = db.Column(JSON, nullable=False, default=dict)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    __table_args__ = (db.CheckConstraint("kind IN ('directory','opportunity','resource')", name="ck_catalog_kind"),)

    def to_dict(self):
        return {"id": str(self.id), "kind": self.kind, "title": self.title, "description": self.description, **(self.details or {}), "sample": self.owner_id is None, "owner_id": self.owner_id}
