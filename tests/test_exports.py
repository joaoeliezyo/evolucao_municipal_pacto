from io import BytesIO
from html.parser import HTMLParser
from pathlib import Path
import struct
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as web
from app.database import Base
from app.presentation import municipality_name
from app.services.import_service import parse_excel, persist
from app.services.export_service import build_report, ExportUnavailable
from app.services.ranking_service import dashboard


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "report.db"}', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        fixture = Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx'
        records = parse_excel(fixture.read_bytes(), fixture.name, 2026, 0)
        persist(session, 2026, fixture.name, records)
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with TestClient(web.app) as client:
        from app.services.import_service import MESES
        client.latest_period = f'{MESES[max(record["mes"] for record in records) - 1]} / 2026'
        yield client
    engine.dispose()


def test_png_exports_three_images_in_16_10(client):
    response = client.get('/api/exports/png?ano=2026&mes=9')
    assert response.status_code == 200, response.text if response.status_code != 200 else ''
    assert response.headers['content-type'] == 'application/zip'
    with ZipFile(BytesIO(response.content)) as archive:
        assert len(archive.namelist()) == 3
        for filename in archive.namelist():
            assert filename.startswith('pacto-2026-09-') and filename.endswith('.png')
            data = archive.read(filename)
            assert data[:8] == b'\x89PNG\r\n\x1a\n'
            assert struct.unpack('>II', data[16:24]) == (1600, 1000)


@pytest.mark.parametrize('query,period,count', [
    ('', 'SETEMBRO / 2026', 12),
    ('?ano=2026&mes=6', 'JUNHO / 2026', 12),
    ('?ano=2026&mes=1&municipio_id=1', 'JANEIRO / 2026', 1),
])
def test_pdf_is_three_pages_with_searchable_text_and_selected_filters(client, query, period, count):
    if not query:
        period = client.latest_period
    response = client.get('/api/exports/pdf' + query)
    assert response.status_code == 200, response.text if response.status_code != 200 else ''
    assert response.headers['content-type'] == 'application/pdf'
    pdf = PdfReader(BytesIO(response.content))
    assert len(pdf.pages) == 3
    for page in pdf.pages:
        assert float(page.mediabox.width) / float(page.mediabox.height) == pytest.approx(1.6)
        assert period in page.extract_text()
        assert 'PACTO PELO PIAUÍ' in page.extract_text()
    assert 'Evolução mediana' in pdf.pages[0].extract_text()
    overview = pdf.pages[1].extract_text()
    assert 'Posições atuais' in overview
    assert 'Evolução acumulada no ano' in overview
    assert 'Histórico no ano' not in overview
    params = dict(part.split('=') for part in query.lstrip('?').split('&') if part)
    context = web.dashboard_context(**{key: int(value) for key, value in params.items()})
    for item in context['accumulated_data']:
        assert municipality_name(item['nome']) in overview
        assert f'{item["mes_inicial"][:3].title()} {item["posicao_inicial"]}º' in overview
        assert f'{item["mes_atual"][:3].title()} {item["posicao_atual"]}º' in overview
        assert item['situacao'] in overview
        if item['evolucao']:
            assert f'{item["evolucao"]:+d}' in overview
    if count == 1:
        assert 'Sem comparação' in overview
    text = pdf.pages[2].extract_text()
    assert 'Betânia do Piauí' in text
    if count == 12:
        assert 'Coronel José Dias' in text and 'Jerumenha' in text
    else:
        assert 'Jerumenha' not in text and 'Buriti dos Montes' not in text
    if 'mes=6' in query:
        assert 'Jun' in text and 'Set' not in text


def test_export_invalid_filters_empty_data_and_browser_failure(client, monkeypatch):
    assert client.get('/api/exports/other').status_code == 422
    assert client.get('/api/exports/pdf?mes=13').status_code == 400
    assert client.get('/api/exports/png?ano=2025').status_code == 400
    assert client.get('/api/exports/png?municipio_id=9999').status_code == 404
    import app.services.export_service as service
    def unavailable(*args):
        raise ExportUnavailable('Navegador indisponível.')
    monkeypatch.setattr(service, 'render_export', unavailable)
    response = client.get('/api/exports/pdf')
    assert response.status_code == 503
    assert response.json()['detail'] == 'Navegador indisponível.'


def test_report_has_searchable_svg_charts_and_no_external_resources(client):
    with web.SessionLocal() as session:
        context = dashboard(session, 2026, 6)
    report = build_report(context, web.templates.env, web.ROOT)
    assert report.count('class="report-page"') == 3
    assert '<canvas' not in report
    assert '<svg' in report and '<polyline' in report
    assert 'report-series-values' in report
    assert 'data:font/ttf;base64,' in report
    assert 'Radio Canada Big' in report and 'Red Hat Text' in report
    assert 'report-header-logo' in report and 'report-footer-logo' in report
    assert report.count('aria-labelledby="indicator-') == 8
    assert 'report-comparison-detail' in report
    assert 'brasao-pi.png' not in report
    assert 'data:image/svg+xml;base64,' in report
    assert 'src="http' not in report and '<script' not in report


class Bars(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.bars = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'cumulative-fill' in attrs.get('class', '').split():
            styles = dict(rule.strip().split(':', 1) for rule in attrs['style'].split(';') if rule.strip())
            self.bars.append({key: float(styles[key].strip().rstrip('%')) for key in ('left', 'width')})


def accumulated_report_html(values):
    from app.services.import_service import MESES
    items = [dict(nome=f'Município {i}', evolucao=value,
                  mes_inicial='FEVEREIRO', posicao_inicial=100,
                  mes_atual='ABRIL', posicao_atual=100-(value or 0),
                  situacao='Sem comparação' if value is None else 'Permaneceu estável' if value == 0 else 'Melhorou' if value > 0 else 'Piorou')
             for i, value in enumerate(values)]
    return web.templates.env.get_template('partials/dashboard_accumulated.html').render(
        accumulated_data=items, ano=2026, mes=4, meses=MESES, report_mode=True)


def test_accumulated_report_direction_proportion_and_missing_comparison():
    html = accumulated_report_html([20, 10, 0, -10, None])
    bars = Bars(html).bars
    assert len(bars) == 3
    zero = bars[0]['left']
    # Percentages use the same rounding as the live chart.
    assert bars[0]['width'] == pytest.approx(2 * bars[1]['width'], abs=1)
    assert bars[2]['left'] + bars[2]['width'] == pytest.approx(zero, abs=.5)
    assert '+20' in html and '-10' in html and 'Sem comparação' in html
    assert 'Fev 100º' in html and 'Abr 80º' in html and 'Permaneceu estável' in html
    assert '<line' not in html


@pytest.mark.parametrize('values', [[20, 10], [-20, -10], [20, -10], [0, None]])
def test_accumulated_report_uses_only_required_sides(values):
    bars = Bars(accumulated_report_html(values)).bars
    if values[0] > 0:
        if min(values) < 0:
            assert bars[1]['left'] == 0
            assert bars[1]['width'] == pytest.approx(bars[0]['left'], abs=.5)
        else:
            assert bars[0] == {'left': 0, 'width': 100}
    elif values[0] < 0:
        assert bars[0] == {'left': 0, 'width': 100}
    else:
        assert bars == []


def test_print_sparkline_keeps_gaps_and_rank_direction():
    from xml.etree import ElementTree as ET
    from app.services.export_service import svg_sparkline
    root = ET.fromstring(str(svg_sparkline(dict(nome='BETANIA', values=[20, None, 10, 5], labels=['Jan','Fev','Mar','Abr']))))
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    assert len(root.findall('svg:polyline', ns)) == 2
    assert len(root.findall('svg:polygon', ns)) == 2
    points = root.findall('svg:circle', ns)
    assert len(points) == 3
    assert float(points[0].attrib['cy']) > float(points[-1].attrib['cy'])
    assert root.attrib['aria-label'] == 'Histórico de Betânia do Piauí'
