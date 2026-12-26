from datetime import date, datetime, timedelta

from .extensions import db
from .models import CatalogItem, Event, Notice


def seed_public_data():
    today = date.today()
    notice_rows = [
        ("Sample: Mid-semester examination schedule", "Demo notice: an examination schedule would normally be shared by the academic office. Confirm dates with official college channels.", "Academic", True, 1),
        ("Sample: Library extended hours", "Demo notice: the central library may extend its hours during assessment periods. Check the library desk for current hours.", "Campus", False, 2),
        ("Sample: Student project showcase", "Demo notice: student teams can register for a showcase through the campus innovation office.", "Opportunity", False, 3),
    ]
    for title, description, category, important, days_ago in notice_rows:
        if not db.session.scalar(db.select(Notice.id).where(Notice.owner_id.is_(None), Notice.title == title)):
            db.session.add(Notice(title=title, description=description, category=category, important=important, published_at=datetime.combine(today - timedelta(days=days_ago), datetime.min.time())))
    event_rows = [
        ("Sample: Student Project Showcase", "Demo campus event; verify date and venue with the organizer.", "Innovation Hub", today + timedelta(days=5), "11:00", "Academic"),
        ("Sample: Campus Cultural Evening", "Demo campus event; event details are sample content.", "Main Auditorium", today + timedelta(days=9), "17:30", "Community"),
    ]
    for title, description, location, event_date, event_time, category in event_rows:
        if not db.session.scalar(db.select(Event.id).where(Event.owner_id.is_(None), Event.title == title)):
            db.session.add(Event(title=title, description=description, location=location, event_date=event_date, event_time=event_time, category=category))
    catalog = [
        ("directory", "Central Library", "Study space", {"type": "Study space", "location": "Block D, Ground floor", "hours": "Mon–Sat · 8:00 AM–8:00 PM", "contact": "library@campus.edu", "keywords": "books study reading"}),
        ("directory", "Student Affairs Office", "Student services", {"type": "Student services", "location": "Admin Block, Room 104", "hours": "Mon–Fri · 9:30 AM–4:30 PM", "contact": "student.affairs@campus.edu", "keywords": "documents support forms"}),
        ("directory", "Innovation Hub", "Labs & facilities", {"type": "Labs & facilities", "location": "Block C, Floor 2", "hours": "Mon–Fri · 10:00 AM–6:00 PM", "contact": "innovation@campus.edu", "keywords": "projects makerspace"}),
        ("directory", "Campus Health Centre", "Health & safety", {"type": "Health & safety", "location": "North Gate, Ground floor", "hours": "Mon–Sat · 9:00 AM–5:00 PM", "contact": "health@campus.edu", "keywords": "doctor medical first aid"}),
        ("directory", "Career Development Cell", "Student services", {"type": "Student services", "location": "Admin Block, Room 212", "hours": "Mon–Fri · 10:00 AM–4:00 PM", "contact": "careers@campus.edu", "keywords": "placement internship job"}),
        ("opportunity", "Sample: Summer Engineering Internship", "A demo 10-week mentored software engineering internship listing. Verify opportunities with the organizer before applying.", {"organizer": "Northstar Labs (sample)", "category": "Internship", "deadline": (today + timedelta(days=19)).isoformat(), "eligibility": "2nd year onward · CS/IT", "link": ""}),
        ("opportunity", "Sample: Campus Innovation Challenge", "Demo listing for a student team challenge. Confirm current details with the campus innovation office.", {"organizer": "IEM Innovation Cell (sample)", "category": "Competition", "deadline": (today + timedelta(days=26)).isoformat(), "eligibility": "Open to all departments", "link": ""}),
        ("resource", "Sample: DBMS Revision Notes · Normalization", "Sample resource index covering functional dependencies and normal forms. No file is attached.", {"subject": "Database Systems", "semester": "5th Semester", "type": "Notes", "link": ""}),
        ("resource", "Sample: Computer Networks Lab Manual", "Sample resource listing for lab experiments and report structure. No file is attached.", {"subject": "Computer Networks", "semester": "5th Semester", "type": "Lab manual", "link": ""}),
        ("resource", "Sample: Operating Systems Previous Questions", "Sample index of common exam topics and question patterns. No file is attached.", {"subject": "Operating Systems", "semester": "5th Semester", "type": "Previous year questions", "link": ""}),
    ]
    for kind, title, description, details in catalog:
        if not db.session.scalar(db.select(CatalogItem.id).where(CatalogItem.owner_id.is_(None), CatalogItem.kind == kind, CatalogItem.title == title)):
            db.session.add(CatalogItem(kind=kind, title=title, description=description, details=details))
    db.session.commit()
