"""Sticker scan count (GAPS.md G-09): one row per code per UTC day, nothing about the visitor."""
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app import db


class StickerScan(db.Model):
    __tablename__ = 'sticker_scans'
    __table_args__ = (db.UniqueConstraint('code', 'day', name='uq_sticker_scan_code_day'),)

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), nullable=False, index=True)
    day = db.Column(db.Date, nullable=False, index=True)
    count = db.Column(db.Integer, nullable=False, default=0)

    @classmethod
    def record(cls, code, day=None):
        """Add one to today's count for this code. Stores only code, day and count."""
        day = day or datetime.now(timezone.utc).date()
        for _ in range(2):
            updated = (cls.query.filter_by(code=code, day=day)
                       .update({cls.count: cls.count + 1}, synchronize_session=False))
            if updated:
                db.session.commit()
                return
            db.session.add(cls(code=code, day=day, count=1))
            try:
                db.session.commit()
                return
            except IntegrityError:
                db.session.rollback()  # another visit made the row first; add to it

    def __repr__(self):
        return f'<StickerScan {self.code} {self.day} {self.count}>'
