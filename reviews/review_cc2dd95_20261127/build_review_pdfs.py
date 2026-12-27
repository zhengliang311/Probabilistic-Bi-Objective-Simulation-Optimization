"""Render the review, plan, and editorial application deliverables; no research computation."""
from pathlib import Path
from copy import deepcopy
import html
import re
from urllib.parse import quote

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from pypdf import PdfReader

BASE = Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('ReviewCJK', 'C:/Windows/Fonts/msyh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('ReviewCJKBold', 'C:/Windows/Fonts/msyhbd.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('ReviewSymbols', 'C:/Windows/Fonts/seguisym.ttf'))
pdfmetrics.registerFont(TTFont('ReviewMath', 'C:/Windows/Fonts/cambria.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('ReviewCJK', normal='ReviewCJK', bold='ReviewCJKBold', italic='ReviewCJK', boldItalic='ReviewCJKBold')

NAVY = colors.HexColor('#18344A')
TEAL = colors.HexColor('#176D76')
INK = colors.HexColor('#202B34')
MUTED = colors.HexColor('#66727C')
WIDTH, HEIGHT = A4

STYLES = {
    'body': ParagraphStyle('Body', fontName='ReviewCJK', fontSize=10.2, leading=16,
        textColor=INK, wordWrap='CJK', spaceAfter=6, alignment=TA_LEFT,
        allowWidows=0, allowOrphans=0, splitLongWords=True),
    'title': ParagraphStyle('Title', fontName='ReviewCJKBold', fontSize=20, leading=28,
        textColor=NAVY, wordWrap='CJK', spaceAfter=14, keepWithNext=True),
    'h2': ParagraphStyle('H2', fontName='ReviewCJKBold', fontSize=14, leading=21,
        textColor=NAVY, wordWrap='CJK', spaceBefore=13, spaceAfter=7, keepWithNext=True),
    'h3': ParagraphStyle('H3', fontName='ReviewCJKBold', fontSize=11.5, leading=18,
        textColor=TEAL, wordWrap='CJK', spaceBefore=9, spaceAfter=5, keepWithNext=True),
    'list': ParagraphStyle('List', fontName='ReviewCJK', fontSize=10.2, leading=16,
        textColor=INK, wordWrap='CJK', leftIndent=12, firstLineIndent=-10,
        spaceAfter=7, allowWidows=0, allowOrphans=0, splitLongWords=True),
}

CHAR_WIDTHS = pdfmetrics.getFont('ReviewCJK').face.charWidths
SYMBOL_WIDTHS = pdfmetrics.getFont('ReviewSymbols').face.charWidths
MISSING = set()


def escaped(text):
    text = text.translate(str.maketrans({'\u2013': '-', '\u2014': '-', '\u2011': '-'}))
    out = []
    # Render mathematical subscripts with explicit positioning, not missing glyphs.
    subs = {'ᵢ': 'i', 'ₖ': 'k', '₀': '0', '₁': '1', '₂': '2'}
    supers = {'²': '2', '³': '3'}
    for char in re.findall(r'.[\u0302\u0303]|.', text):
        if len(char) == 2:
            out.append('<font name="ReviewMath">' + html.escape(char) + '</font>')
        elif char in subs:
            out.append('<sub>' + subs[char] + '</sub>')
        elif char in supers:
            out.append('<super>' + supers[char] + '</super>')
        elif ord(char) in CHAR_WIDTHS or char.isspace():
            out.append(html.escape(char))
        elif ord(char) in SYMBOL_WIDTHS:
            out.append('<font name="ReviewSymbols">' + html.escape(char) + '</font>')
        else:
            MISSING.add(char)
            out.append(html.escape(char))
    return ''.join(out)


def inline(text):
    tokens = []

    def save(fragment):
        tokens.append(fragment)
        return f'@@TOKEN{len(tokens) - 1}@@'

    def link(match):
        label, url = match.group(1), match.group(2).strip('<>')
        if re.match(r'^[A-Za-z]:/', url):
            if not Path(url).is_file():
                raise FileNotFoundError('Broken local evidence link: ' + url)
            url = 'file:///' + quote(url, safe='/:')
        return save('<link href="' + html.escape(url, quote=True) + '" color="#176D76"><u>' + escaped(label) + '</u></link>')

    text = re.sub(r'\[([^\]]+)\]\((<[^>]+>|[^)]+)\)', link, text)
    text = re.sub(r'`([^`]+)`', lambda m: save('<font color="#3A5568">' + escaped(m.group(1)) + '</font>'), text)
    text = re.sub(r'\*\*([^*]+)\*\*', lambda m: save('<b>' + escaped(m.group(1)) + '</b>'), text)
    text = escaped(text)
    for index, fragment in reversed(list(enumerate(tokens))):
        text = text.replace(f'@@TOKEN{index}@@', fragment)
    return text


class ReviewDoc(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ('H2', 'H3'):
            self.section_index += 1
            key = f'section-{self.section_index}'
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(), key,
                level=0 if flowable.style.name == 'H2' else 1, closed=False)


def build(stem, label):
    source = BASE / (stem + '.md')
    target = BASE / (stem + '.pdf')
    text = source.read_text(encoding='utf-8')
    styles = deepcopy(STYLES)
    if 'Plan' in stem:
        styles['body'].leading = 15.3
        styles['body'].spaceAfter = 4
        styles['h2'].spaceBefore = 11
        styles['h2'].spaceAfter = 5
        styles['h3'].spaceBefore = 7
        styles['h3'].spaceAfter = 4
        styles['list'].leading = 15.3
        styles['list'].spaceAfter = 5
    doc = ReviewDoc(str(target), pagesize=A4, leftMargin=48, rightMargin=48,
        topMargin=48, bottomMargin=47, title=text.splitlines()[0].lstrip('# '),
        author='Independent project review', subject='cc2dd95 research review, 2026-11-27')
    doc.section_index = 0

    def page(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#D8E0E6'))
        canvas.setLineWidth(.5)
        canvas.line(48, HEIGHT-30, WIDTH-48, HEIGHT-30)
        canvas.setFont('ReviewCJK', 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(48, HEIGHT-23, 'OR 研究项目  |  ' + label)
        canvas.drawRightString(WIDTH-48, HEIGHT-23, 'cc2dd95 · 2026-11-27')
        canvas.line(48, 33, WIDTH-48, 33)
        canvas.drawString(48, 21, '独立审阅与修订建议')
        canvas.drawRightString(WIDTH-48, 21, str(document.page))
        canvas.restoreState()

    story = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.splitlines()
        if block.startswith('# '):
            story.append(Paragraph(inline(block[2:]), styles['title']))
        elif block.startswith('## '):
            story.append(Paragraph(inline(block[3:]), styles['h2']))
        elif block.startswith('### '):
            story.append(Paragraph(inline(block[4:]), styles['h3']))
        elif all(re.match(r'^(?:- |\d+\. )', line) for line in lines):
            for line in lines:
                if line.startswith('- '):
                    line = '• ' + line[2:]
                story.append(Paragraph(inline(line), styles['list']))
        else:
            story.append(Paragraph(inline(' '.join(lines)), styles['body']))
    doc.build(story, onFirstPage=page, onLaterPages=page)
    reader = PdfReader(target)
    print(f'{target.name}: {len(reader.pages)} pages, {target.stat().st_size:,} bytes')
    pdf_text = '\n'.join(p.extract_text() or '' for p in reader.pages)
    (BASE / 'tmp' / (stem + '_pdf_text.txt')).write_text(pdf_text, encoding='utf-8')
    for phrase in ['cc2dd95']:
        assert phrase in pdf_text, (target.name, phrase)


if __name__ == '__main__':
    (BASE / 'tmp').mkdir(exist_ok=True)
    build('Review_cc2dd95_20261127', '完整评审意见')
    build('Improvement_Plan_cc2dd95_20261127', '分阶段改进方案')
    build('OR_Aligned_Writing_Draft_cc2dd95_20261127', 'OR对标与英文应用稿')
    if MISSING:
        raise ValueError('Unsupported characters: ' + repr(sorted(MISSING)))
