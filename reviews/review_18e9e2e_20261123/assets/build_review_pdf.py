from pathlib import Path
import re
import html
from urllib.parse import unquote

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
    PageBreak, Table, TableStyle, KeepTogether,
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / 'Review_18e9e2e_20261123.md'
PDF = MD.with_suffix('.pdf')


def absolute_link(match):
    label, target = match.groups()
    if target.startswith(('https://', 'http://', '<')):
        return match.group(0)
    suffix_match = re.search(r':(\d+)$', target)
    suffix = suffix_match.group(0) if suffix_match else ''
    raw_path = target[:-len(suffix)] if suffix else target
    resolved = (ROOT / unquote(raw_path)).resolve()
    if not resolved.exists():
        raise FileNotFoundError(resolved)
    return f'[{label}](<{resolved.as_posix()}{suffix}>)'


source = MD.read_text(encoding='utf-8')
source = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', absolute_link, source)
MD.write_text(source, encoding='utf-8')

pdfmetrics.registerFont(TTFont('ReviewCJK', 'C:/Windows/Fonts/msyh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('ReviewCJKBold', 'C:/Windows/Fonts/msyhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('ReviewCJK', normal='ReviewCJK', bold='ReviewCJKBold', italic='ReviewCJK', boldItalic='ReviewCJKBold')

INK = colors.HexColor('#243247')
MUTED = colors.HexColor('#526477')
BLUE = colors.HexColor('#245877')
base = dict(fontName='ReviewCJK', textColor=INK, wordWrap='CJK')
styles = {
    'body': ParagraphStyle('ReviewBody', fontSize=10, leading=16.5, spaceAfter=8, **base),
    'title': ParagraphStyle('ReviewTitle', fontSize=23, leading=33, alignment=TA_CENTER, spaceBefore=22, spaceAfter=24, **base),
    'h1': ParagraphStyle('ReviewH1', fontSize=15, leading=23, spaceBefore=18, spaceAfter=10, keepWithNext=True, **base),
    'h2': ParagraphStyle('ReviewH2', fontSize=11.5, leading=18, spaceBefore=12, spaceAfter=7, keepWithNext=True, **base),
    'bullet': ParagraphStyle('ReviewBullet', fontSize=10, leading=16.5, leftIndent=12, firstLineIndent=-10, spaceAfter=6, **base),
    'code': ParagraphStyle('ReviewCode', fontSize=9, leading=16, leftIndent=10, rightIndent=8, spaceBefore=6, spaceAfter=10, backColor=colors.HexColor('#EFF4F7'), borderPadding=9, **base),
    'cell': ParagraphStyle('ReviewCell', fontSize=8.6, leading=13.5, spaceAfter=1, **base),
    'sourcecell': ParagraphStyle('ReviewSourceCell', fontSize=8, leading=11.5, spaceAfter=0, **base),
    'toc': ParagraphStyle('ReviewTOC', fontSize=10, leading=19, leftIndent=0, rightIndent=20, **base),
}


def inline(text):
    placeholders = []

    def link(m):
        label, target = m.groups()
        target = target.strip('<>')
        if target.startswith(('http://', 'https://')):
            out = f'<link href="{html.escape(target, quote=True)}" color="#245877">{html.escape(label)}</link>'
        else:
            file_path = re.sub(r':\d+$', '', target)
            uri = Path(file_path).as_uri()
            out = f'<link href="{html.escape(uri, quote=True)}" color="#245877">{html.escape(label)}</link>'
        placeholders.append(out)
        return f'@@LINK{len(placeholders)-1}@@'

    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, text)
    text = html.escape(text)
    text = re.sub(r'`([^`]+)`', r'<font color="#43586A">\1</font>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    for i, rendered in enumerate(placeholders):
        text = text.replace(f'@@LINK{i}@@', rendered)
    return text


class ReviewDocument(BaseDocTemplate):
    def afterFlowable(self, item):
        if isinstance(item, Paragraph) and item.style.name == 'ReviewH1':
            title = item.getPlainText()
            key = f'section-{title.split(".")[0]}'
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, 0, False)
            self.notify('TOCEntry', (0, title, self.page, key))


def page_decor(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFont('ReviewCJK', 8)
    canvas.setFillColor(MUTED)
    if doc.page > 1:
        canvas.drawString(48, h-30, 'S-HetMOO 科学审阅 · 18e9e2e')
        canvas.drawRightString(w-48, h-30, '2026-11-23')
        canvas.setStrokeColor(colors.HexColor('#CDD7DF'))
        canvas.line(48, h-36, w-48, h-36)
    canvas.drawString(48, 25, '审阅档案｜对应 Markdown 含完整本地证据链接')
    canvas.drawRightString(w-48, 25, str(doc.page))
    canvas.restoreState()


doc = ReviewDocument(str(PDF), pagesize=A4, leftMargin=48, rightMargin=48,
                     topMargin=51, bottomMargin=45, title='S-HetMOO 改进版本科学审阅报告',
                     author='Codex', subject='Scientific review of commit 18e9e2e')
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id='content',
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates(PageTemplate(id='review', frames=frame, onPage=page_decor))

story = []
lines = source.splitlines()
i = 0
toc_added = False
while i < len(lines):
    line = lines[i].strip()
    if not line:
        i += 1
        continue
    if line.startswith('# '):
        story.append(Paragraph(inline(line[2:]), styles['title']))
        i += 1
    elif line.startswith('## '):
        if not toc_added:
            story.append(Spacer(1, 13))
            story.append(Paragraph('阅读目录', styles['h2']))
            toc = TableOfContents()
            toc.levelStyles = [styles['toc']]
            story.append(toc)
            story.append(PageBreak())
            toc_added = True
        if line.startswith('## 15.'):
            story.append(PageBreak())
        story.append(Paragraph(inline(line[3:]), styles['h1']))
        i += 1
    elif line.startswith('### '):
        story.append(Paragraph(inline(line[4:]), styles['h2']))
        i += 1
    elif line.startswith('```'):
        content = []
        i += 1
        while i < len(lines) and not lines[i].startswith('```'):
            content.append(html.escape(lines[i]))
            i += 1
        story.append(Paragraph('<br/>'.join(content), styles['code']))
        i += 1
    elif line.startswith('|'):
        rows = []
        is_sources = '本地源文件' in line
        while i < len(lines) and lines[i].strip().startswith('|'):
            cells = [x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?', x) for x in cells):
                rows.append([Paragraph(inline(x), styles['sourcecell'] if is_sources else styles['cell']) for x in cells])
            i += 1
        if is_sources:
            widths = [36, doc.width-36]
        elif len(rows[0]) == 2:
            widths = [doc.width*0.26, doc.width*0.74]
        elif len(rows[0]) == 3:
            widths = [doc.width*0.46, doc.width*0.27, doc.width*0.27]
        else:
            widths = [doc.width/len(rows[0])]*len(rows[0])
        table = Table(rows, colWidths=widths, repeatRows=1, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#E6EEF3')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F5F8FA')]),
            ('LINEBELOW', (0,0), (-1,0), 0.7, colors.HexColor('#9EAFBC')),
            ('LINEBELOW', (0,-1), (-1,-1), 0.5, colors.HexColor('#C6D1DA')),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('LEFTPADDING', (0,0), (-1,-1), 7),
            ('RIGHTPADDING', (0,0), (-1,-1), 7),
            ('TOPPADDING', (0,0), (-1,-1), 3 if is_sources else 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3 if is_sources else 6),
        ]))
        story.extend([table, Spacer(1, 11)])
    elif line.startswith('- '):
        story.append(Paragraph('• '+inline(line[2:]), styles['bullet']))
        i += 1
    else:
        content = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(('#', '|', '- ', '```')):
            content.append(lines[i].strip())
            i += 1
        story.append(Paragraph('<br/>'.join(inline(s) for s in content), styles['body']))

doc.multiBuild(story)
print(PDF)
