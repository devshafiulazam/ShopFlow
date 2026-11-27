from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import DATABASE_URL

# PostgreSQL ডাটাবেস ইঞ্জিন তৈরি
engine = create_engine(DATABASE_URL, echo=False)

# ডাটাবেস অপারেশনের জন্য সেশন ফ্যাক্টরি
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# সব SQLAlchemy মডেল এই Base ক্লাস ব্যবহার করবে
Base = declarative_base()


def get_db():
    """প্রতিটি কাজের জন্য একটি নিরাপদ ডাটাবেস সেশন দেয় এবং কাজ শেষে বন্ধ করে।"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()