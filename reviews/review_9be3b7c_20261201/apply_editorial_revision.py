"""Apply the reviewed prose changes to the preserved manuscript copy only."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 's_hetmoo_2026/paper/review_revision_9be3b7c_20261201'
path = PAPER / 'main_sec1_to_4.tex'
text = path.read_text(encoding='utf-8')

def replace(old, new):
    global text
    assert old in text, old[:100]
    text = text.replace(old, new)

draft = (Path(__file__).parent / 'EDITORIAL_REPLACEMENTS.md').read_text(encoding='utf-8')
blocks = re.findall(r'```latex\n(.*?)\n```', draft, re.S)
allocation = next(p for p in text.split('\n\n') if p.startswith('The allocation contribution'))
replace(allocation, blocks[0])
replace(' These software resources support experimentation, while the convergence statements belong to the individual algorithms and their assumptions.', '')
replace('The contribution lies in this estimation and allocation construction; neither anisotropic kernels nor replication identities alone are new.', blocks[1])
replace(r'The independent-sample quantile reference follows \citet{Massart1990}; the adaptive use of residuals is part of the working procedure rather than a distribution-free coverage theorem.', blocks[2])
old_tail = next(p for p in text.split('\n\n') if p.startswith('Structured approximation provides'))
prefix = old_tail.split('The comparison also retains')[0]
replace(old_tail, prefix + blocks[3])
replace('Learning heteroscedastic noise free of mean-model bias requires replicated pure-error anchors', 'Replicated pure-error anchors separate within-design variability from mean-model fitting error')
replace('establish the exact variance-efficiency rationale for', 'give a fixed-count, coverage-constrained variance-efficiency comparison motivating')
replace('when homoscedasticity is confirmed', 'under strong pooling of the constraint-variance model')
replace(r'the empirical $(1-\alpha)$-quantile', r'a sample-size-adjusted empirical upper quantile (EC Eq.~\eqref{ec:eq:tail_calibration})')
replace('post-pooling Total-SSE shift', 'aggregate variance calibration')
replace('Pure-Error-Anchored Sparse Log-Variance Learning and Post-Pooling Conservation', 'Pure-Error-Anchored Sparse Log-Variance Learning and Scale Calibration')
replace('Post-pooling Total-SSE identity and fixed-design', 'Weighted within-design sum-of-squares identity and fixed-design')
replace('post-pooling conservation identity', 'weighted within-design sum-of-squares identity')
# The four estimation steps are continuous explanatory paragraphs in the main
# paper; executable ordering remains in EC Algorithm A.2.
replace('Algorithm~A.2 addresses these four estimation issues through coordinated steps:\n\\begin{enumerate}[leftmargin=1.8em,itemsep=2pt]\n\\item \\emph{Moderated pure-error targets and anchor leverage capping.} On', 'Algorithm~A.2 addresses these four estimation issues through moderation, cross-design assessment, sparse estimation, and scale calibration. On')
replace(r'\item \emph{Disjoint $\mathcal{S}\to\mathcal{R}$ validation and epistemic-filtered fusion.} An', '\nAn')
replace(r'\item \emph{Weighted eBIC selection and $F$-referenced shrinkage.} Weighted', '\nWeighted')
replace(r'\item \emph{Weighted within-design sum-of-squares calibration.} Forming', '\nForming')
replace('while preserving the fitted spatial variance ratio.\n\\end{enumerate}', 'while preserving the fitted spatial variance ratio.')
path.write_text(text, encoding='utf-8')

path = PAPER / 'S_HetMOO_Operations_Research_Manuscript.tex'
text = path.read_text(encoding='utf-8')
replace(r'The experiments do not establish that a particular alternative dictionary is optimal when that structure is unknown.', '')
replace(r'Consistent with Proposition~\ref{prop:r0_opt}, default', r'In the empirical sensitivity comparison, default')
path.write_text(text, encoding='utf-8')

letter = draft.split('Dear Area Editor,', 1)[1].split('\n## 2.', 1)[0].strip()
(PAPER / 'Cover_Letter_OR_Draft.md').write_text('# Cover letter draft\n\nAuthor-specific declarations in square brackets require completion before submission.\n\nDear Area Editor,' + letter + '\n', encoding='utf-8')

path = PAPER / 'verify_symbolic_proofs.py'
text = path.read_text(encoding='utf-8')
text = text.replace('derivative singularity cancellation at r = 0', 'closed-form derivative with a continuous zero-distance extension')
path.write_text(text, encoding='utf-8')
print('Applied manuscript prose and cover-letter changes; algorithm and result files unchanged.')
