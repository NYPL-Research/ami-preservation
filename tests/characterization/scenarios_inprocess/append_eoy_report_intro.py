"""append_eoy_report_intro.py: PyPDF2 concatenation (no services)."""
from PyPDF2 import PdfWriter


def _pdf(path, pages):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(612, 792)
    with open(path, 'wb') as f:
        w.write(f)


def _setup(sb):
    _pdf(sb / 'intro.pdf', 2)
    _pdf(sb / 'Stats_FY25.pdf', 3)


M = 'append_eoy_report_intro'
SCENARIOS = [
    {'name': f'{M}-explicit-output', 'module': M, 'setup': _setup,
     'args': lambda sb: ['--intro', str(sb / 'intro.pdf'), '-s', str(sb / 'Stats_FY25.pdf'), '-o', str(sb / 'out.pdf')]},
    {'name': f'{M}-default-desktop-output', 'module': M, 'setup': _setup,
     'args': lambda sb: ['--intro', str(sb / 'intro.pdf'), '-s', str(sb / 'Stats_FY25.pdf')]},
    {'name': f'{M}-missing-intro', 'module': M, 'setup': _setup,
     'args': lambda sb: ['--intro', str(sb / 'nope.pdf'), '-s', str(sb / 'Stats_FY25.pdf')]},
]
