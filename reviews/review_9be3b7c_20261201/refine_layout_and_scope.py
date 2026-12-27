from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 's_hetmoo_2026/paper/review_revision_9be3b7c_20261201'
f = P / 'S_HetMOO_Operations_Research_Manuscript.tex'
t = f.read_text(encoding='utf-8')
start = t.index(' Its mean run-maximum exceedance at $N=800$ is $5.61')
end = t.index('\n\n', start)
t = t[:start] + r''' At $N=300$ and $N=500$, \texttt{Hom-S-MOO} and \texttt{Unrep-HetMOO} have higher, non-significant mean HV. Confirmation uses a larger share of these smaller budgets. The $N=500$ threshold study (EC Table~\ref{ec:tab:threshold}) shows that increasing $\gamma_{\mathrm{term}}$ from $0.45$ to $0.82$ reduces mean CVR from $38.47\%$ to $29.14\%$ and increases entirely feasible runs from $10\%$ to $40\%$. Strict HV remains in $[0.4588,0.4650]$ for $\gamma_{\mathrm{term}}\ge0.65$.''' + t[end:]
f.write_text(t, encoding='utf-8')
f = P / 'S_HetMOO_Electronic_Companion.tex'
t = f.read_text(encoding='utf-8').replace('\\clearpage', '\\FloatBarrier')
f.write_text(t, encoding='utf-8')
f = P / 'Cover_Letter_OR_Draft.md'
t = f.read_text(encoding='utf-8').replace('Dear Area Editor,Please', 'Dear Area Editor,\n\nPlease')
f.write_text(t, encoding='utf-8')
# Only the label of the existing source-preservation check changes.
f = P / 'verify_or_v11_manuscript.py'
t = f.read_text(encoding='utf-8')
t = t.replace('check_zero_cheating_git_diff', 'check_protected_source_diff').replace('ZERO-CHEATING VIOLATION', 'PROTECTED-SOURCE CHANGE').replace('zero-cheating', 'protected-source')
t = t.replace('9. Page bounds (Main <=35, non-ref <=30, EC<=35)', '9. Build-log diagnostics; PDF page counts are checked separately')
f.write_text(t, encoding='utf-8')
f = Path(__file__).parent / 'THEORY_REVIEW.md'
t = f.read_text(encoding='utf-8').replace('并随重复数减少', '并随重复数增加而减少')
f.write_text(t, encoding='utf-8')
print('Applied readable layout and verification-scope corrections.')
