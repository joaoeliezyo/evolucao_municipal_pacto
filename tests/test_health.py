from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

import app.main as web


def test_health_uses_database_and_reports_failure(tmp_path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "health.db"}',
                           connect_args={'check_same_thread': False})
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with TestClient(web.app) as client:
        response = client.get('/health')
        assert response.status_code == 200
        assert response.json() == {'status': 'ok'}

        def unavailable():
            raise OperationalError('SELECT 1', {}, Exception('internal detail'))

        monkeypatch.setattr(web, 'SessionLocal', unavailable)
        response = client.get('/health')
        assert response.status_code == 503
        assert response.json() == {'detail': 'Banco indisponível.'}
    engine.dispose()
