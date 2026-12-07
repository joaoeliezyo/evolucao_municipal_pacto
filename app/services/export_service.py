"""Relatórios 16:10 com os componentes do dashboard e gráficos vetoriais."""
import base64
from datetime import datetime
from html import escape
from io import BytesIO
from math import ceil
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from zipfile import ZipFile, ZIP_DEFLATED
from zoneinfo import ZoneInfo

from markupsafe import Markup
from playwright.sync_api import sync_playwright, Error as BrowserError

from ..presentation import municipality_name
from .import_service import MESES

EXPORT_SLOTS = BoundedSemaphore(2)


class ExportUnavailable(Exception):
    pass


def svg_sparkline(series):
    """Static version of the site's filled line chart, preserving gaps and real positions."""
    width, height = 440, 96
    values = [value for value in series['values'] if value is not None]
    low, high = min(values, default=1), max(values, default=1)
    if low == high:
        low, high = low - 1, high + 1
    count = len(series['values'])
    x = lambda index: 30 + (width - 60) * (index / (count - 1) if count > 1 else .5)
    y = lambda value: 14 + (height - 28) * (value - low) / (high - low)
    segments, current = [], []
    for index, value in enumerate(series['values']):
        if value is None:
            if current:
                segments.append(current)
                current = []
        else:
            current.append((x(index), y(value), index))
    if current:
        segments.append(current)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="none" role="img" aria-label="Histórico de {escape(municipality_name(series["nome"]), quote=True)}">']
    for segment in segments:
        points = ' '.join(f'{px:.2f},{py:.2f}' for px, py, _ in segment)
        area = f'{segment[0][0]:.2f},{height-14} {points} {segment[-1][0]:.2f},{height-14}'
        out.append(f'<polygon points="{area}" fill="#d9e2ff" fill-opacity=".45"/>')
        out.append(f'<polyline points="{points}" fill="none" stroke="#16428b" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
        for px, py, index in segment:
            last = index == count - 1
            out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{4.5 if last else 3}" fill="{ "#002c69" if last else "#16428b"}" stroke="#fff" stroke-width="1.5"/>')
    out.append('</svg>')
    return Markup(''.join(out))


def build_report(context, templates, root):
    context = dict(context)
    context['meses'] = MESES
    context['report_mode'] = True
    context['mini_svgs'] = [svg_sparkline(item) for item in context['charts']]
    context['card_columns'] = min(4, max(1, len(context['rows'])))
    context['card_rows'] = max(1, ceil(len(context['rows']) / context['card_columns']))
    context['period_label'] = f'{MESES[context["mes"] - 1]} / {context["ano"]}'
    selected = next((m.nome_exibicao for m in context['municipios'] if m.id == context['municipio_id']), None)
    context['filter_label'] = municipality_name(selected) if selected else 'Todos os municípios'
    context['generated_at'] = datetime.now(ZoneInfo('America/Fortaleza')).strftime('%d/%m/%Y %H:%M')
    font_root = root / 'static' / 'fonts' / 'reference'
    def embed_font(match):
        data = base64.b64encode((font_root / match[1].strip("\"' ")).read_bytes()).decode()
        return f'url(data:font/ttf;base64,{data})'
    fonts = re.sub(r'url\(([^)]+)\)', embed_font, (font_root / 'fonts.css').read_text())
    context['report_fonts'] = Markup(fonts)
    context['report_css'] = Markup('\n'.join((root / 'static' / name).read_text()
                                           for name in ('reference.css', 'ui.css', 'report.css')))
    logo = base64.b64encode((root / 'static' / 'brand' / 'logo independente.svg').read_bytes()).decode()
    context['report_logo'] = f'data:image/svg+xml;base64,{logo}'
    return templates.get_template('report.html').render(**context)


def render_export(html, format_name, filename_prefix):
    if not EXPORT_SLOTS.acquire(blocking=False):
        raise ExportUnavailable('Há exportações em andamento. Aguarde alguns segundos e tente novamente.')
    try:
        with TemporaryDirectory(prefix='pacto-export-') as temporary, sync_playwright() as playwright:
            executable = os.getenv('EXPORT_BROWSER_PATH') or next(
                (path for name in ('google-chrome', 'chromium', 'chromium-browser') if (path := shutil.which(name))), None)
            browser = playwright.chromium.launch(executable_path=executable, headless=True)
            try:
                page = browser.new_page(viewport={'width': 1600, 'height': 1000}, device_scale_factor=1)
                page.set_default_timeout(30000)
                page.route('http://**/*', lambda route: route.abort())
                page.route('https://**/*', lambda route: route.abort())
                report = Path(temporary) / 'report.html'
                report.write_text(html)
                page.goto(report.as_uri(), wait_until='load')
                page.evaluate('document.fonts.ready')
                # A missing card or clipped text must not produce an incomplete report.
                overflow = page.locator('.report-body, .report-body article, .report-overview > *, .report-footer').evaluate_all(
                    '(items) => items.some(item => item.scrollHeight > item.clientHeight + 2 || item.scrollWidth > item.clientWidth + 2)')
                if overflow:
                    raise ExportUnavailable('O conteúdo não coube no relatório. Tente filtrar um município.')
                if format_name == 'pdf':
                    return page.pdf(width='1600px', height='1000px', print_background=True,
                                    prefer_css_page_size=True, margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
                output = BytesIO()
                with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
                    for index, name in enumerate(('kpis', 'posicoes-historico', 'municipios')):
                        image = page.locator('.report-page').nth(index).screenshot(type='png', animations='disabled')
                        archive.writestr(f'{filename_prefix}-{index+1}-{name}.png', image)
                return output.getvalue()
            finally:
                browser.close()
    except BrowserError as exc:
        raise ExportUnavailable('Não foi possível gerar o relatório. Verifique a instalação do navegador de exportação.') from exc
    finally:
        EXPORT_SLOTS.release()
