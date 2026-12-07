from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.database import Base
from app.services.import_service import parse_excel, persist
from app.services.ranking_service import dashboard, history


@pytest.fixture
def engine(tmp_path):
    db = create_engine(f'sqlite:///{tmp_path / "dashboard.db"}', connect_args={'check_same_thread': False})
    Base.metadata.create_all(db)
    records = parse_excel((Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx').read_bytes(),
                          'real.xlsx', 2026, 0)
    # Acceptance scenarios below intentionally cover January through September.
    records = [record for record in records if record['mes'] <= 9]
    with Session(db) as session:
        persist(session, 2026, 'real.xlsx', records)
    yield db
    db.dispose()


def test_september_acceptance(engine):
    expected = {'JERUMENHA': 66, 'SÃO JOSÉ DO PIAUÍ': 33, 'IPIRANGA': 17,
                'CRISTINO CASTRO': 3, 'COCAL DOS ALVES': -15, 'MONSENHOR GIL': -19,
                'CORONEL JOSÉ DIAS': -25, 'BURITI DOS MONTES': -33, 'BETANIA': -37,
                'SÃO JOSÉ DO PEIXE': -41, 'TANQUE DO PIAUÍ': -63, 'CAMPO LARGO': -87}
    with Session(engine) as session:
        data = dashboard(session)
        assert data['ano'] == 2026 and data['mes'] == 9
        assert all(len(chart['values']) == 9 for chart in data['charts'])
        assert {r['nome']: r['evolucao'] for r in data['rows']} == expected
        assert [r['evolucao'] for r in data['rows']] == sorted(expected.values(), reverse=True)
        assert [chart['nome'] for chart in data['charts']] == [r['nome'] for r in data['rows']]
        assert [r['evolucao'] for r in data['table_rows']] == sorted(expected.values(), reverse=True)
        assert data['table_rows'][0]['nome'] == 'JERUMENHA'
        assert [r['ranking_evolucao'] for r in data['table_rows']] == list(range(1, 13))
        assert data['table_rows'][-1]['nome'] == 'CAMPO LARGO'
        assert data['kpis']['contagens'] == {'melhoraram': 4, 'pioraram': 8, 'estaveis': 0}
        assert data['kpis']['comparaveis'] == 12
        assert data['kpis']['sem_comparacao'] == 0
        assert data['kpis']['mediana'] == -22
        assert data['kpis']['melhor_posicao']['nome'] == 'SÃO JOSÉ DO PIAUÍ'
        assert data['subida']['nome'] == 'JERUMENHA'
        assert data['queda']['nome'] == 'CAMPO LARGO'
        assert [r['evolucao'] for r in data['ranking']] == sorted(expected.values(), reverse=True)


def test_first_month_filters_and_missing_period(engine):
    with Session(engine) as session:
        first = dashboard(session, 2026, 1)
        assert all(r['evolucao'] is None for r in first['rows'])
        assert first['ranking'] == []
        assert first['kpis']['mediana'] is first['kpis']['acumulada'] is None
        assert first['kpis']['comparaveis'] == 0 and first['kpis']['sem_comparacao'] == 12
        assert all(r['ranking_evolucao'] is None for r in first['rows'])
        assert all(chart['labels'] == ['JANEIRO'] for chart in first['charts'])
        june = dashboard(session, 2026, 6)
        assert all(chart['labels'][-1] == 'JUNHO' and len(chart['values']) == 6 for chart in june['charts'])
        for chart in june['charts']:
            real_values = [r['posicao'] for r in history(session) if r['nome'] == chart['nome'] and r['ano'] == 2026 and r['mes'] <= 6]
            assert chart['values'] == real_values
        mid = first['rows'][0]['municipio_id']
        selected = dashboard(session, 2026, 9, mid)
        assert len(selected['rows']) == len(selected['charts']) == 1
        full = dashboard(session, 2026, 9)
        original = next(r for r in full['rows'] if r['municipio_id'] == mid)
        assert selected['rows'][0]['ranking_evolucao'] == original['ranking_evolucao']
        assert len(history(session, mid)) == 9
        counts = {}
        for row in history(session):
            counts[row['mes']] = counts.get(row['mes'], 0) + 1
        assert counts == {month: 12 for month in range(1, 10)}
        assert dashboard(session, 2026, 12)['rows'] == []
        assert dashboard(session, 2025)['rows'] == []


def test_year_boundary_and_gap(engine):
    row = dict(original='BETANIA', nome='BETANIA', posicao=30, mes=12)
    with Session(engine) as session:
        persist(session, 2025, 'dec.xlsx', [row])
        data = dashboard(session, 2026, 1)
        betania = next(r for r in data['rows'] if r['nome'] == 'BETANIA')
        assert betania['anterior'] == 30
        assert betania['evolucao'] == 30 - betania['posicao']
    with Session(engine) as session:
        persist(session, 2026, 'nov.xlsx', [dict(row, mes=11)])
        november = dashboard(session, 2026, 11)
        assert november['rows'][0]['evolucao'] is None
        assert november['charts'][0]['values'][9] is None


def test_empty_database(tmp_path):
    db = create_engine(f'sqlite:///{tmp_path / "empty.db"}')
    Base.metadata.create_all(db)
    with Session(db) as session:
        data = dashboard(session)
        assert data['rows'] == data['anos'] == []
        assert data['ano'] is data['mes'] is None
    db.dispose()


def test_render_dashboard_and_detail(engine, monkeypatch):
    from sqlalchemy.orm import sessionmaker
    import app.main as web
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    request = Request({'type': 'http', 'method': 'GET', 'path': '/', 'headers': []})
    page = web.dashboard_page(request)
    assert page.status_code == 200
    assert 'JERUMENHA' in page.body.decode()
    assert '↑ +66' in page.body.decode()
    with Session(engine) as session:
        mid = dashboard(session)['rows'][0]['municipio_id']
    detail = web.municipality_page(request, mid)
    assert 'JANEIRO/2026' in detail.body.decode()
    assert 'SETEMBRO/2026' in detail.body.decode()


def test_http_navigation_and_filters(engine, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker
    import app.main as web
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with Session(engine) as session:
        mid = dashboard(session)['subida']['municipio_id']
    with TestClient(web.app) as client:
        for path in ['/', '/dashboard', '/imports', f'/municipios/{mid}', '/static/dashboard.js', '/static/vendor/chart.umd.min.js', '/assets/ouro.svg', '/assets/prata.svg', '/assets/bronze.svg']:
            assert client.get(path).status_code == 200
        page = client.get('/dashboard', params={'ano': 2026, 'mes': 9, 'municipio_id': mid})
        assert 'JERUMENHA' in page.text and '↑ +66' in page.text
        assert 'BURITI DOS MONTES' not in page.text.split('Posições atuais</h2>')[1]
        assert 'Nenhuma posição encontrada' in client.get('/dashboard?ano=2025').text
        assert 'Sem comparação' in client.get('/dashboard?ano=2026&mes=1').text
        assert client.get('/dashboard?mes=0&municipio_id=0').status_code == 200
        assert client.get('/dashboard?mes=13').status_code == 400
        assert client.get('/dashboard?ano=0').status_code == 400
        assert client.get('/dashboard?municipio_id=99999').status_code == 404
        assert client.get('/municipios/99999').status_code == 404
        assert client.get('/dashboard?ano=abc').status_code == 422



def test_evolution_tie_uses_current_position_in_cards_table_and_medals(engine):
    def records(month, positions):
        return [dict(original=name, nome=name, posicao=position, mes=month)
                for name, position in positions.items()]
    with Session(engine) as session:
        persist(session, 2027, 'january.xlsx', records(1, {
            'BETANIA': 33, 'BURITI DOS MONTES': 30, 'CAMPO LARGO': 6, 'CRISTINO CASTRO': 10}))
        persist(session, 2027, 'february.xlsx', records(2, {
            'BETANIA': 8, 'BURITI DOS MONTES': 5, 'CAMPO LARGO': 6, 'CRISTINO CASTRO': 15,
            'JERUMENHA': 1}))
        data = dashboard(session, 2027, 2)
        assert [r['nome'] for r in data['rows']] == [
            'BURITI DOS MONTES', 'BETANIA', 'CAMPO LARGO', 'CRISTINO CASTRO', 'JERUMENHA']
        assert [r['evolucao'] for r in data['rows']] == [25, 25, 0, -5, None]
        assert [r['ranking_evolucao'] for r in data['rows']] == [1, 2, 3, 4, None]
        assert data['table_rows'] == data['rows']
        assert [chart['nome'] for chart in data['charts']] == [r['nome'] for r in data['rows']]
        assert [chart['values'][-1] for chart in data['charts']] == [5, 8, 6, 15, 1]
        kpis = data['kpis']
        assert kpis['contagens'] == {'melhoraram': 2, 'pioraram': 1, 'estaveis': 1}
        assert kpis['percentuais'] == {'melhoraram': 50, 'pioraram': 25, 'estaveis': 25}
        assert kpis['sem_comparacao'] == 1
        assert kpis['mediana'] == kpis['acumulada'] == 12.5
        assert kpis['acumulada_comparaveis'] == 4
        assert kpis['acumulada_sem_comparacao'] == 1


def test_accumulated_uses_first_available_record_and_selected_month(engine):
    def records(month, positions):
        return [dict(original=name, nome=name, posicao=position, mes=month)
                for name, position in positions.items()]
    with Session(engine) as session:
        persist(session, 2027, 'previous.xlsx', records(12, {'BETANIA': 999}))
        persist(session, 2028, 'first.xlsx', records(2, {
            'BETANIA': 100, 'BURITI DOS MONTES': 30, 'CAMPO LARGO': 6,
            'CRISTINO CASTRO': 10}))
        persist(session, 2028, 'selected.xlsx', records(4, {
            'BETANIA': 75, 'BURITI DOS MONTES': 20, 'CAMPO LARGO': 6,
            'CRISTINO CASTRO': 15, 'JERUMENHA': 1}))
        persist(session, 2028, 'future.xlsx', records(5, {'BETANIA': 1}))
        data = dashboard(session, 2028, 4)
        items = data['accumulated_data']
        assert [item['evolucao'] for item in items] == [25, 10, 0, -5, None]
        assert [item['situacao'] for item in items] == [
            'Melhorou', 'Melhorou', 'Permaneceu estável', 'Piorou', 'Sem comparação']
        assert items[0]['posicao_inicial'] == 100
        assert items[0]['mes_inicial'] == 'FEVEREIRO'
        assert items[0]['posicao_atual'] == 75
        assert items[0]['mes_atual'] == 'ABRIL'
        # The monthly comparison remains unavailable across a gap.
        assert all(row['evolucao'] is None for row in data['rows'])
        mid = items[0]['municipio_id']
        assert dashboard(session, 2028, 4, mid)['accumulated_data'] == items[:1]
        assert dashboard(session, 2028, 3)['accumulated_data'] == []
        assert all(item['evolucao'] is None for item in dashboard(session, 2028, 2)['accumulated_data'])
        assert dashboard(session, 2028, 5)['accumulated_data'][0]['evolucao'] == 99


def test_accumulated_matches_real_workbook(engine):
    with Session(engine) as session:
        for month in (1, 6, 9):
            data = dashboard(session, 2026, month)
            expected = {}
            for chart in data['charts']:
                values = [v for v in chart['values'] if v is not None]
                expected[chart['nome']] = values[0] - values[-1] if len(values) > 1 else None
            assert {item['nome']: item['evolucao'] for item in data['accumulated_data']} == expected
            comparable = [item['evolucao'] for item in data['accumulated_data'] if item['evolucao'] is not None]
            assert comparable == sorted(comparable, reverse=True)
