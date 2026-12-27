from pathlib import Path
import json,re,difflib
b=Path(__file__).resolve().parent
p=b.parents[1]/'s_hetmoo_2026/paper/review_revision_b72d1f1_20261130'
requests=json.loads((b/'references/reference_requests.json').read_text(encoding='utf8'))
urls={
'Balandat2020':'https://proceedings.neurips.cc/paper_files/paper/2020/hash/f5b1b89d98b7286673128a5fb112cb9a-Abstract.html',
'ChowdhuryGopalan2017':'https://proceedings.mlr.press/v70/chowdhury17a.html',
'Daulton2021':'https://papers.nips.cc/paper/2021/hash/11704817e347269b7254e744b5e22dac-Abstract.html',
'Daulton2022':'https://proceedings.mlr.press/v180/daulton22a.html',
'Eriksson2019':'https://proceedings.neurips.cc/paper/2019/file/6c990b7aca7bc7058f5e98ea909e924b-Paper.pdf',
'Eriksson2021':'https://proceedings.mlr.press/v161/eriksson21a.html',
'ErikssonPoloczek2021':'https://proceedings.mlr.press/v130/eriksson21a.html',
'Gelbart2014':'https://scholar.harvard.edu/files/hips/files/gelbart-constrained-uai-2014.pdf',
'Wan2021':'https://proceedings.mlr.press/v139/wan21b.html',
'WuFrazier2016':'https://proceedings.neurips.cc/paper/2016/hash/18d10dc6e666eab6de9215ae5b3d54df-Abstract.html',
'Kish1965':'https://books.google.com/books?id=yoppAAAAMAAJ',
'Buhlmann2011':'https://doi.org/10.1007/978-3-642-20192-9',
'Hunter2019':'https://doi.org/10.1145/3299872'}
verified={}
for x in requests:
 k=x['key']
 if k in urls:
  verified[k]={'url':urls[k],'doi':urls[k].split('doi.org/')[-1] if 'doi.org/' in urls[k] else None,'source':'publisher/proceedings/author full text; Kish book front matter','original':x['original']}
  continue
 cs=json.loads((b/'references'/f'{k}.json').read_text(encoding='utf8'))['candidates']
 norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
 c=cs[1] if k=='Amaran2016' else max(cs,key=lambda c:difflib.SequenceMatcher(None,norm(x['title']),norm(c.get('title',[''])[0])).ratio())
 assert difflib.SequenceMatcher(None,norm(x['title']),norm(c.get('title',[''])[0])).ratio()>.96,k
 verified[k]={'url':'https://doi.org/'+c['DOI'],'doi':c['DOI'],'source':'Crossref publisher-deposited metadata, manually compared author/year/venue/pages','original':x['original'],'metadata':c}
# Retain issue-year conventions, not Crossref's sometimes earlier online dates.
for filename in ['bibliography_or_v10.tex','bibliography_ec_or_v10.tex']:
 f=p/filename;t=f.read_text(encoding='utf8')
 for k,v in verified.items():
  pattern=r'(\\bibitem(?:\[[^\n]+?\])?\{'+re.escape(k)+r'\}\n)(.*?)(?=\n\\bibitem|\n\\end\{thebibliography\})'
  def append(m):
   body=m[2].rstrip()
   if k=='Hunter2019':body=body.replace('multi-objective simulation optimization','multiobjective simulation optimization')
   # Avoid long URLs in printed references; full source links remain in audit.
   if v['doi']:body+=' '+r'\href{'+v['url']+'}{doi:'+v['doi']+'}.'
   return m[1]+body+'\n'
  t=re.sub(pattern,append,t,flags=re.S)
 # Removed because its sole use was an unnecessary conformal disclaimer.
 t=re.sub(r'\\bibitem\[[^\n]+\]\{Lei2018\}.*?(?=\\bibitem|\\end\{thebibliography\})','',t,flags=re.S)
 anon=r'''\bibitem[Anonymous(2023)]{Anonymous2023Working}
Anonymous (2023). A probabilistically constrained bi-objective simulation-based stochastic optimization framework for urban transportation problems. Unpublished working manuscript. Author details withheld for double-blind review.

'''
 t=t.replace(r'\end{thebibliography}',anon+r'\end{thebibliography}')
 f.write_text(t,encoding='utf8')
(b/'references/verified_metadata.json').write_text(json.dumps(verified,ensure_ascii=False,indent=2),encoding='utf8')
out=['# 71 项原参考文献逐条元数据核对','',
'范围：逐项比对题名、作者顺序、年份、刊名、卷期页码与 DOI。Crossref 搜索仅产生候选，不直接接受首项：Amaran 存在同名不同期刊文章；Kish 命中了别人的同名条目；Bühlmann 命中书评；多篇 PMLR/NeurIPS 未匹配，均另查原会议/出版社或作者原文。没有把这些错误候选写入论文。',
'','当前71项未发现需要变更作者顺序、期刊卷期页码的实质错误；Hunter题名拼写统一为原文 Multiobjective。补充已核实 DOI，未给无 DOI 的会议论文编造 DOI。原有 Lei2018 因无关防御句删除而撤出当前稿；恢复 Tan 未发表前稿匿名条目，当前主文仍71项。','',
'元数据正确不等于所有引用语义都正确。最重要的语义更正是恢复 VEPM 直接谱系，区分软件与收敛理论，限定 Lasso/DKW/UK 条件结果，取消将一般近邻论文当作本项目改编算法的原样实现。完整全文对标见逐篇文献审阅；其余条目按涉及的概念/摘要/来源页核对，不声称对71篇每一条定理均重新证明。','']
for i,(k,v) in enumerate(verified.items(),1):
 out += [f'## {i}. {k}',v['original'],'',f"来源：[已核对的出版信息]({v['url']})。 DOI：{v['doi'] or '未确认分配；保留正式来源链接'}。",'']
(b/'REFERENCE_AUDIT.md').write_text('\n'.join(out),encoding='utf8')
print(len(verified),'reference records checked and retained with verified identifiers')
