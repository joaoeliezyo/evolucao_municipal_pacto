from io import BytesIO
from pathlib import Path
import re
from time import time

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session

from app.database import Base
from app.models import ImportacaoPendente, Periodo, Posicao
from app.services.import_service import MESES, parse_excel, persist


def excel(rows, header=('MUNICIPIO', 'POSIÇÃO', 'MÊS')):
    workbook = Workbook()
    workbook.active.title = 'Planilha1'
    workbook.active.append(header)
    for row in rows:
        workbook.active.append(row)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


@pytest.fixture
def engine(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "test.db"}')
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def test_real_file_and_replacement(engine):
    content = (Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx').read_bytes()
    records = parse_excel(content, 'real.xlsx', 2026, 0)
    expected_count = len(records)
    expected_periods = len({record['mes'] for record in records})
    assert expected_count > 0
    with Session(engine) as session:
        persist(session, 2026, 'real.xlsx', records)
    september = [r.copy() for r in records if r['mes'] == 9]
    september[0]['posicao'] = 1
    with Session(engine) as session:
        with pytest.raises(ValueError, match='competências existentes'):
            persist(session, 2026, 'new.xlsx', september)
        persist(session, 2026, 'new.xlsx', september, replace=True)
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Posicao)) == expected_count
        assert session.scalar(select(func.count()).select_from(Periodo)) == expected_periods
        assert session.scalar(select(Periodo.arquivo_nome).where(Periodo.mes == 8)) == 'real.xlsx'
        assert session.scalar(select(Periodo.arquivo_nome).where(Periodo.mes == 9)) == 'new.xlsx'


@pytest.mark.parametrize('position', [None, 0, -1, 1.5, 'abc', True])
def test_invalid_position(position):
    with pytest.raises(ValueError, match='inteiro positivo'):
        parse_excel(excel([('BETANIA', position, 'JANEIRO')]), 'a.xlsx', 2026, 1)


def test_duplicates_and_month():
    row = ('BETANIA', 10, 'JANEIRO')
    with pytest.raises(ValueError, match='duplicado'):
        parse_excel(excel([row, row]), 'a.xlsx', 2026, 1)
    with pytest.raises(ValueError, match='não coincide'):
        parse_excel(excel([row]), 'a.xlsx', 2026, 2)


@pytest.mark.parametrize('rows,header,year', [
    ([('DESCONHECIDO', 1, 'JANEIRO')], ('MUNICIPIO', 'POSIÇÃO', 'MÊS'), 2026),
    ([('BETANIA', 1, 'INVALIDO')], ('MUNICIPIO', 'POSIÇÃO', 'MÊS'), 2026),
    ([], ('MUNICIPIO', 'POSIÇÃO', 'MÊS'), 2026),
    ([], ('MUNICIPIO', 'POSICAO', 'MÊS'), 2026),
    ([], ('MUNICIPIO', 'POSIÇÃO', 'MÊS'), 0),
])
def test_invalid_files(rows, header, year):
    with pytest.raises(ValueError):
        parse_excel(excel(rows, header), 'a.xlsx', year, 0)


def test_rollback_preserves_original(engine):
    records = parse_excel(excel([('BETANIA', 10, 'JANEIRO')]), 'a.xlsx', 2026, 1)
    with Session(engine) as session:
        persist(session, 2026, 'a.xlsx', records)
    broken = [dict(records[0], posicao=-1)]
    with Session(engine) as session:
        with pytest.raises(Exception):
            persist(session, 2026, 'broken.xlsx', broken, replace=True)
    with Session(engine) as session:
        assert session.scalar(select(Posicao.posicao)) == 10
        assert session.scalar(select(Periodo.arquivo_nome)) == 'a.xlsx'


def preview_token(response):
    return re.search(r'name="token" value="([^"]+)"', response.text).group(1)


def test_web_review_confirm_and_duplicate(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web

    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    content = excel([('BETANIA', 10, 'JANEIRO')])
    with TestClient(web.app) as client:
        assert client.get('/imports').status_code == 200
        assert client.get('/static/styles.css').status_code == 200
        def validate():
            return client.post('/imports', data={'ano': '2026', 'mes': '1'},
                               files={'arquivo': ('a.xlsx', content)})
        response = validate()
        assert response.status_code == 200
        assert 'Resumo da validação' in response.text
        assert 'type="file"' not in response.text
        assert 'action="/imports/confirm"' in response.text
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == 0
        token = preview_token(response)
        # The browser sends only the token, without another file or editable period.
        response = client.post('/imports/confirm', data={'token': token, 'ano': '2025'})
        assert response.status_code == 200
        assert response.url.path == '/dashboard'
        assert response.url.params['ano'] == '2026'
        assert response.url.params['mes'] == '1'
        assert 'BETANIA' in response.text
        assert 'Nenhuma posição encontrada' not in response.text
        assert client.post('/imports/confirm', data={'token': token}).status_code == 400
        token = preview_token(validate())
        response = client.post('/imports/confirm', data={'token': token})
        assert response.status_code == 400
        assert 'name="substituir"' in response.text
        assert preview_token(response) == token
        response = client.post('/imports/confirm', data={'token': token, 'substituir': 'true'})
        assert response.status_code == 200
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == 1
            assert session.scalar(select(func.count()).select_from(ImportacaoPendente)) == 0


def test_expired_and_unknown_review(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with TestClient(web.app) as client:
        response = client.post('/imports', data={'ano': '2026'},
                               files={'arquivo': ('a.xlsx', excel([('BETANIA', 10, 'JANEIRO')]))})
        token = preview_token(response)
        with Session(engine) as session, session.begin():
            session.get(ImportacaoPendente, token).expira_em = int(time()) - 1
        for invalid_token in (token, 'unknown'):
            response = client.post('/imports/confirm', data={'token': invalid_token})
            assert response.status_code == 400
            assert 'A revisão expirou' in response.text
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == 0
        client.post('/imports', data={'ano': '2026'},
                    files={'arquivo': ('new.xlsx', excel([('BETANIA', 10, 'JANEIRO')]))})
        with Session(engine) as session:
            assert session.get(ImportacaoPendente, token) is None


def test_confirmation_failure_keeps_review_for_retry(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with TestClient(web.app) as client:
        response = client.post('/imports', data={'ano': '2026'},
                               files={'arquivo': ('a.xlsx', excel([('BETANIA', 10, 'JANEIRO')]))})
        token = preview_token(response)
        parser = web.parse_excel
        def broken_records(*args):
            return [dict(row, posicao=-1) for row in parser(*args)]
        monkeypatch.setattr(web, 'parse_excel', broken_records)
        response = client.post('/imports/confirm', data={'token': token})
        assert response.status_code == 409
        assert preview_token(response) == token
        with Session(engine) as session:
            assert session.get(ImportacaoPendente, token) is not None
            assert session.scalar(select(func.count()).select_from(Posicao)) == 0
            assert session.scalar(select(func.count()).select_from(Periodo)) == 0
        monkeypatch.setattr(web, 'parse_excel', parser)
        response = client.post('/imports/confirm', data={'token': token})
        assert response.status_code == 200



def test_json_api(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web

    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    content = (Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx').read_bytes()
    expected_count = len(parse_excel(content, 'real.xlsx', 2026, 0))
    with TestClient(web.app) as client:
        def post(**data):
            return client.post('/api/imports', data={'ano': '2026', **data},
                               files={'arquivo': ('real.xlsx', content)})

        response = post()
        assert response.status_code == 200
        assert response.json()['status'] == 'validado'
        assert response.json()['quantidade'] == expected_count
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == 0
        assert post(confirmar='true').json()['status'] == 'importado'
        assert post(confirmar='true').status_code == 409
        assert post(confirmar='true', substituir='true').status_code == 200
        assert post(mes='9').status_code == 400
        assert post(ano='abc').status_code == 422
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == expected_count



def test_confirm_redirects_to_imported_period_and_refresh_is_safe(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    # A newer stored year must not hide the period that was just imported.
    with Session(engine) as session:
        persist(session, 2026, 'newer.xlsx',
                parse_excel(excel([('BETANIA', 10, 'JANEIRO')]), 'newer.xlsx', 2026, 0))
    content = (Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx').read_bytes()
    records = parse_excel(content, 'real.xlsx', 2024, 0)
    latest_month = max(record['mes'] for record in records)
    with TestClient(web.app) as client:
        preview = client.post('/imports', data={'ano': '2024'},
                              files={'arquivo': ('real.xlsx', content)})
        token = preview_token(preview)
        confirmed = client.post('/imports/confirm', data={'token': token}, follow_redirects=False)
        assert confirmed.status_code == 303
        assert confirmed.headers['location'] == f'/dashboard?ano=2024&mes={latest_month}'
        target = confirmed.headers['location']
        for _ in range(2):
            page = client.get(target)
            assert page.status_code == 200
            assert f'{MESES[latest_month-1]} / 2024' in page.text.upper()
            assert 'JERUMENHA' in page.text and 'Séries históricas mensais' in page.text
            assert 'Nenhuma posição encontrada' not in page.text
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Posicao)) == len(records) + 1
            assert session.get(ImportacaoPendente, token) is None
        # Old bookmarks or manually refreshing the confirmation URL remain navigable.
        response = client.get('/imports/confirm', follow_redirects=False)
        assert response.status_code == 303
        assert response.headers['location'] == '/dashboard'
        assert client.get('/imports/confirm').status_code == 200
