"""Update notation scope and compile the inherited semantic register with its delta."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
P = ROOT / 's_hetmoo_2026/paper/review_revision_9be3b7c_20261201'
f = P / 'generate_sfa_audit.py'
t = f.read_text(encoding='utf-8')
t = t.replace('Zero-Collision Symbol Registry', 'Registered Notation Groups').replace('Zero-Collision Symbol Bijection', 'Registered Notation Groups')
t = t.replace('Zero-Collision Notation Groups:', 'Registered notation groups (not individual symbols):')
t = t.replace('(all 12 prior symbol overloads disambiguated 1-to-1 across Main & EC).', '(manual reading aid; the scoped semantic-object register is separate).')
t = t.replace('Master Zero-Collision Symbol Bijection Registry', 'Registered notation groups')
t = t.replace('Total-SSE shift', 'weighted within-design sum-of-squares calibration')
t = t.replace('r0=r0^', 'r0=r0^')
t = t.replace('out_md = repo_root / "Symbol_Formula_Acronym_Audit_ORv11_20261201.md"', 'out_md = here / "NOTATION_AND_EQUATION_CATALOG.md"')
t = t.replace('r"ranking-and-selection\\s*\\(r\\\\?&s\\)"', 'r"ranking(?:-and-| and )selection\\s*\\(r\\\\?&s\\)"')
t = t.replace('tok_pat = re.compile(rf"(?<![A-Za-z0-9\\\\_-]){re.escape(acr)}(?![A-Za-z0-9_-])")', 'token = r"R\\\\?&S" if acr == "R&S" else re.escape(acr)\n        tok_pat = re.compile(rf"(?<![A-Za-z0-9\\\\_-]){token}(?![A-Za-z0-9_-])")')
f.write_text(t, encoding='utf-8')
f = P / 'verify_or_v11_manuscript.py'
t = f.read_text(encoding='utf-8')
t = t.replace('Comprehensive 13-point semantic verifier', 'Selected structural and recorded-evidence checks')
t = re.sub('zero-cheating', 'protected-source', t, flags=re.I)
t = t.replace(' + page bounds (Main <= 35 total / non-ref <= 30; EC <= 35).', '. PDF page counts require a separate compiled-file check.')
f.write_text(t, encoding='utf-8')

old = (ROOT / 'reviews/review_b72d1f1_20261130/Review_b72d1f1_20261130.md').read_text(encoding='utf-8')
rows = re.findall(r'^\| [MLEO]\d{3} \|.*$', old, re.M)
assert len(rows) == 382, len(rows)
theory = (OUT / 'THEORY_REVIEW.md').read_text(encoding='utf-8')
newrows = re.findall(r'^\| M2(?:17|18|19|20|21|22|23) \|.*$', theory, re.M)
assert len(newrows) == 7
lines = ['# 有作用域的数学对象登记与本轮增量', '',
    '本表继承已提交审阅的382个语义对象族，增列本轮完整尾校准说明中的7个对象，共389个。',
    '同一对象的标量、索引族、向量形式合计一族；带作用域的局部定理变量与标准算子单独归类。这个口径不是TeX命令数、字符数或37个便于阅读的记号组。',
    '前382行的文件行号保留为原登记锚点，因本次插入文字已有偏移；查阅以符号及所属章节为准。新增7行给出本轮首次定义。',
    '已有主文定义供EC继承。局部证明的绑定指标可在明确作用域内复用；不同全局数学对象采用不同标记。', '',
    '## 继承对象', '', '| 编号 | 符号族 | 数学或物理含义 | 原登记位置 |', '|---|---|---|---|']
for r in rows:
    r = r.replace('已确认近同方差', '约束方差拟合强收缩').replace('v_{post', 'v_{comb')
    lines.append(r)
lines += ['', '## 本轮新增定义', '', '| 编号 | 对象 | 含义与定义位置 | 与旧对象关系 |', '|---|---|---|---|', *newrows]
(OUT / 'SCOPED_SYMBOL_REGISTER.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
subprocess.run([sys.executable, str(P / 'generate_sfa_audit.py')], check=True)
