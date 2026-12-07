"""Contract checks for HTML structure and nonvisual access to real chart data."""
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as web
from app.database import Base
from app.services.import_service import parse_excel, persist


class Document(HTMLParser):
    voids = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
             'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self, html):
        super().__init__()
        self.nodes, self.stack = [], []
        self.feed(html)
        assert not self.stack, 'Unclosed HTML elements'

    def handle_starttag(self, tag, attrs):
        node = {'tag': tag, 'attrs': dict(attrs), 'text': '', 'children': []}
        if self.stack:
            self.stack[-1]['children'].append(node)
        self.nodes.append(node)
        if tag not in self.voids:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1]['tag'] == tag, f'Mismatched closing tag: {tag}'
        self.stack.pop()

    def handle_data(self, data):
        for node in self.stack:
            node['text'] += data


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "semantics.db"}',
                           connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    fixture = Path(__file__).resolve().parents[1] / 'examples' / 'COLOCAÇÃO PACTO.xlsx'
    with Session(engine) as session:
        persist(session, 2026, fixture.name, parse_excel(fixture.read_bytes(), fixture.name, 2026, 0))
    monkeypatch.setattr(web, 'engine', engine)
    monkeypatch.setattr(web, 'SessionLocal', sessionmaker(bind=engine))
    with TestClient(web.app) as client:
        yield client
    engine.dispose()


@pytest.mark.parametrize('path', ['/dashboard', '/dashboard?ano=2026&mes=1',
                                  '/dashboard?ano=2025', '/municipios/1', '/imports'])
def test_semantic_structure_and_accessible_references(client, path):
    response = client.get(path)
    assert response.status_code == 200
    doc = Document(response.text)
    ids = [n['attrs']['id'] for n in doc.nodes if 'id' in n['attrs']]
    assert len(ids) == len(set(ids)), 'Duplicate IDs break accessible associations'
    indexed = {n['attrs']['id']: n for n in doc.nodes if 'id' in n['attrs']}
    for node in doc.nodes:
        for attr in ('aria-labelledby', 'aria-describedby', 'aria-controls'):
            for target in node['attrs'].get(attr, '').split():
                assert target in indexed, f'Broken {attr}: {target}'
        if node['tag'] == 'label' and 'for' in node['attrs']:
            assert indexed[node['attrs']['for']]['tag'] in {'input', 'select', 'textarea'}
        if node['tag'] == 'section':
            assert node['attrs'].get('aria-labelledby') or node['attrs'].get('aria-label')
    assert sum(n['tag'] == 'main' for n in doc.nodes) == 1
    assert indexed['main-content']['attrs']['tabindex'] == '-1'
    levels = [int(n['tag'][1]) for n in doc.nodes if n['tag'] in {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}]
    assert levels.count(1) == 1
    assert all(current <= previous + 1 for previous, current in zip(levels, levels[1:]))
    for table in (n for n in doc.nodes if n['tag'] == 'table'):
        assert table['attrs'].get('aria-labelledby') or any(c['tag'] == 'caption' for c in table['children'])
    assert all(n['attrs'].get('scope') in {'row', 'col'} for n in doc.nodes if n['tag'] == 'th')


@pytest.mark.parametrize('month', [1, 9, 11])
def test_charts_expose_positions_and_comparison_without_a_pointer(client, month):
    doc = Document(client.get(f'/dashboard?ano=2026&mes={month}').text)
    indexed = {n['attrs']['id']: n for n in doc.nodes if 'id' in n['attrs']}
    assert indexed['cumulative-bars']['tag'] == 'ol'
    rows = [n for n in doc.nodes if 'cumulative-row' in n['attrs'].get('class', '').split()]
    assert len(rows) == 12
    for row in rows:
        assert row['tag'] == 'li'
        assert row['attrs']['tabindex'] == '0'
        tooltip = indexed[row['attrs']['aria-describedby']]
        assert tooltip['attrs']['role'] == 'tooltip'
        for label in ('Início:', 'Atual:', 'Situação:'):
            assert label in tooltip['text']
    charts = [n for n in doc.nodes if n['tag'] == 'canvas' and 'data-series' in n['attrs']]
    assert len(charts) == len(rows)
    for chart in charts:
        table = indexed[chart['attrs']['aria-describedby']]
        assert table['tag'] == 'table'
        body = next(child for child in table['children'] if child['tag'] == 'tbody')
        assert len(body['children']) == month
        assert chart['attrs']['role'] == 'img'
