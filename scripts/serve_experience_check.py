"""Local-only empty-database server for acceptance checks; never imported by wsgi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from config import TestingConfig

if __name__ == '__main__':
    # Recycled in-memory connections lose their schema after five minutes.
    TestingConfig.SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True, 'pool_recycle': -1}
    app = create_app('testing')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    port = int(args[0]) if args else 5002
    if '--packages' in sys.argv:
        # Three made-up catalogue rows, so a check can see stop 7 with packages.
        from app import db
        from app.models.package import Package
        with app.app_context():
            for i, (name, price, hours) in enumerate([('Half day film', 149, 3), ('Full day film', 249, 6), ('Group day film', 399, 6)]):
                db.session.add(Package(name=name, description=f'{name}, check data.', price=price,
                                       duration=hours, features='Follow-cam, Edited film', is_active=True, display_order=i))
            db.session.commit()
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)
