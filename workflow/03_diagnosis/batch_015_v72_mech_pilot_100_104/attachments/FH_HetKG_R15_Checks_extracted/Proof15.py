"""SymPy certificate fragments plus deterministic finite lattice checks.
No repo or simulator needed. Fractions throughout the discrete examples.
"""
from fractions import Fraction as F
from itertools import combinations,product
import sympy as s
z,b,za,t=s.symbols('z b za s',real=True)
assert s.expand((za+t*(z-za+b))-za-t*(z+b-za))==0
g1,g2,t1,t2=s.symbols('g1 g2 t1 t2',positive=True)
m1=(g1+t1)/2
m2=(g1*g2+t1*t2)/(g1+t1)
assert s.cancel(m1*m2-(g1*g2+t1*t2)/2)==0
p,q,r,eta=s.symbols('p q r eta')
assert s.expand((p*(1-eta)-eta*(1-p))-(p-eta))==0
# Compressed Gaussian variance reduction and posterior signal correlation
v,n,k=s.symbols('v n k',positive=True)
assert s.cancel(v-1/(1/v+k/n)-v**2/(v+n/k))==0
# Sherman-Morrison diagonal edit and Schur append
a,d,e,x,y,u,delta=s.symbols('a d e x y u delta')
A=s.Matrix([[a,e],[e,d]])
I=s.eye(2)
one=s.Matrix([1,0])
W=A.inv()
V=W-delta*(W*one)*(W*one).T/(1+delta*W[0,0])
assert ((A+delta*one*one.T)*V-I).applyfunc(s.cancel)==s.zeros(2)
K=s.Matrix([x,y])
Z=W*K
schur=u-(K.T*Z)[0]
B=A.row_join(K).col_join(K.T.row_join(s.Matrix([u])))
V=(W+Z*Z.T/schur).row_join(-Z/schur).col_join((-Z.T/schur).row_join(s.Matrix([1/schur])))
assert (B*V-s.eye(3)).applyfunc(s.cancel)==s.zeros(3)
# Exact singleton competitor and step discontinuity
assert F(81,100)*(4*F(76,100)-3)==F(81,2500)
assert (F(64,100)+F(243,100))/F(324,100)==F(307,324)
assert F(1,5)*F(3,5)+F(1,4)*F(9,10)-F(9,20)*F(3,5)==F(3,40)
assert F(1,9)*F(3,2)**8 < 3
print('SymPy and rational identities passed, including both rank updates and threshold jump.')
# Exact deletion oracle for increasing-x decreasing-y antichain restrictions.
def verify(P):
    n=len(P)
    X=[r[0] for r in P]+[1]
    Y=[r[1] for r in P]+[1]
    pi=[r[2] for r in P]+[0]
    def edge(i,j,k):
        return (X[k]-X[j])*((Y[i]-Y[j])*(4*pi[j]-3)+(1-Y[i])*max(pi[i],pi[j]))
    def score(S):
        return sum((edge(i,j,k) for i,j,k in zip((-1,)+S,S,S[1:]+(n,))),F(0))
    paths=[T for l in range(n+1) for T in combinations(range(n),l)
           if all(X[i]<X[j] and Y[i]>Y[j] for i,j in zip(T,T[1:]))]
    # Independent area partition with sharp arbitrary-dependence value.
    def actual(S):
        xs=sorted({1}|{X[j] for j in S})
        ys=sorted({1}|{Y[j] for j in S})
        ans=0
        for x,x1 in zip(xs,xs[1:]):
            for y,y1 in zip(ys,ys[1:]):
                L=[pi[i] for i in S if X[i]<=x and Y[i]<=y]
                if L:ans+=(x1-x)*(y1-y)*(max(L) if len(L)>1 else 4*L[0]-3)
        return ans
    for T in paths:
        assert score(T)<=actual(T)
        if len(T)<=2:assert score(T)==actual(T)
    succ={j:[k for k in range(j+1,n) if X[k]>X[j] and Y[k]<Y[j]]+[n] for j in range(n)}
    D={(-1,k):0 for k in range(n+1)}
    for j in range(n):
        for k in succ[j]:
            D[j,k]=max(D[i,j]+edge(i,j,k) for i in range(-1,j) if (i,j) in D)
    H={}
    for i,j in sorted(D,reverse=True):
        H[i,j]=0 if j==n else max(edge(i,j,k)+H[j,k] for k in succ[j])
    best=max(score(T) for T in paths)
    assert best==max(D[i,j] for i,j in D if j==n)
    for l in range(n):
        omit=max(D[i,j]+H[i,j] for i,j in D if i<l<j)
        assert omit==max(score(T) for T in paths if l not in T)
    return len(paths)
count=0
for ys in [(7,6,5,4,3,2),(3,7,2,6,5,1),(6,6,2,7,4,4)]:
    for ps in product((F(3,4),F(9,10),F(1)),repeat=6):
        count+=verify([(F(i+1,10),F(y,10),p) for i,(y,p) in enumerate(zip(ys,ps))])
print('Enumerated 2187 six-point archives, 13122 deletion queries and',count,'paths. All checks passed.')

