"""Lightweight visitor-feedback store.

Captured by the public /feedback endpoint. Not tied to the User table —
feedback is accepted anonymously; `email` is optional. Reviewed via the
admin shell for now (no admin UI yet).
"""
from datetime import datetime

from app import db


class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)  # 1..5
    text = db.Column(db.Text, nullable=False)
    email = db.Column(db.String(200), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Feedback rating={self.rating} id={self.id}>"
