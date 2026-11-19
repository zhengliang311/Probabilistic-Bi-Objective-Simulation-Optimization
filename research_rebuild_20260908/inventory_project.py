"""Read-only project inventory; text extraction is not a claim of human review."""
from pathlib import Path
import os, json, hashlib, collections, zipfile, xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = BASE / 'audit'
OUT.mkdir(exist_ok=True)
SKIP = {'.git', '__pycache__', '.pytest_cache', 'node_modules', '.venv'}
TEXT = {'.md', '.tex', '.bib', '.py', '.json', '.yaml', '.yml', '.toml', '.txt'}
errors, rows, docrows = [], [], []
for parent, dirs, files in os.walk(ROOT, onerror=lambda e: errors.append(str(e))):
    dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith('.pytest')
               and (Path(parent) / d) != BASE]
    for name in files:
        p = Path(parent) / name
        try:
            s = p.stat()
            row = {'path': p.relative_to(ROOT).as_posix(), 'bytes': s.st_size,
                   'extension': p.suffix.lower(), 'mtime': s.st_mtime}
            # Hash bounded source/document files; do not read credential/raw-chat material.
            sensitive = any(t in name.lower() for t in ('credential', 'secret', '.env', 'raw_chat'))
            if p.suffix.lower() in TEXT and s.st_size <= 2000000 and not sensitive:
                raw = p.read_bytes()
                row['sha256'] = hashlib.sha256(raw).hexdigest()
                if p.suffix.lower() in {'.md', '.tex'}:
                    text = raw.decode('utf-8-sig', errors='replace')
                    row['lines'] = len(text.splitlines())
                    row['headings'] = [line[:250] for line in text.splitlines()
                                       if line.startswith(('# ', '## ', '### ', '\\title', '\\section'))][:80]
            rows.append(row)
        except (OSError, ValueError) as e:
            errors.append(f'{p}: {e}')

with (OUT / 'project_file_inventory.jsonl').open('w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
counts = collections.Counter(r['extension'] for r in rows)
groups = collections.Counter(r['path'].split('/')[0] for r in rows)
hashes = collections.defaultdict(list)
for r in rows:
    if 'sha256' in r:
        hashes[r['sha256']].append(r['path'])
duplicates = [v for v in hashes.values() if len(v) > 1]
(OUT / 'duplicate_text_groups.json').write_text(json.dumps(duplicates, ensure_ascii=False, indent=2), encoding='utf-8')
summary = {'files':len(rows), 'total_bytes':sum(r['bytes'] for r in rows),
           'extensions':dict(counts.most_common()), 'top_level_counts':dict(groups.most_common()),
           'hashed_bounded_text_files':sum('sha256' in r for r in rows),
           'duplicate_text_groups':len(duplicates), 'errors':errors,
           'coverage':'Metadata inventory of accessible project files, bounded text hashes and headings. Not a line-by-line review of all raw simulations or binary files.',
           'excluded_directories': sorted(SKIP) + ['.pytest*', BASE.name]}
(OUT / 'inventory_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))

# Extract legacy manuscripts for content comparison without modifying originals.
extract = OUT / 'legacy_document_text'
extract.mkdir(exist_ok=True)
for r in rows:
    if r['extension'] not in {'.docx', '.pdf'}:
        continue
    p = ROOT / r['path']
    # All docx, and project-root PDFs plus current manuscript; avoid duplicates of journal libraries.
    if r['extension'] == '.pdf' and len(p.relative_to(ROOT).parts) > 1 and p.name != 'Final_Revised_Manuscript_OR.pdf':
        continue
    target = extract / (hashlib.sha256(r['path'].encode()).hexdigest()[:12] + '.txt')
    try:
        if p.suffix.lower() == '.docx':
            with zipfile.ZipFile(p) as z:
                xml = ET.fromstring(z.read('word/document.xml'))
                paragraphs = []
                ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                for para in xml.findall('.//w:p', ns):
                    paragraphs.append(''.join(n.text or '' for n in para.findall('.//w:t', ns)))
                content = '\n'.join(paragraphs)
            pages = None
        else:
            from pypdf import PdfReader
            pdf = PdfReader(p)
            content = '\n'.join(f'\n[PAGE {i+1}]\n' + (page.extract_text() or '') for i,page in enumerate(pdf.pages))
            pages = len(pdf.pages)
        target.write_text(content, encoding='utf-8')
        docrows.append({'source':r['path'],'text':target.relative_to(BASE).as_posix(),'pages':pages,'characters':len(content)})
    except Exception as e:
        docrows.append({'source':r['path'],'error':str(e)})
(OUT / 'legacy_document_extraction.json').write_text(json.dumps(docrows, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'extracted_legacy_documents':len(docrows),'errors':sum('error' in r for r in docrows)}, ensure_ascii=False))
