"""Quantized Black policy. Its five one-dimensional projections compile to GSUB."""
from pathlib import Path
from collections import defaultdict

PCS='pnbrqk'
PRICE=(10,31,32,50,90,120,0)
CLASSES=(1,2,2,3,4,5,0)
MINPRICE=(0,10,31,50,90,120)
VCODE={'P':0,'N':1,'B':2,'R':3,'Q':4,'K':5,'.':6}
BASE=str.maketrans('UTEute','KRPkrp')

def pst(p,i):
    x,y=i%8,i//8
    center=3-min(abs(x-3),abs(x-4))+3-min(abs(y-3),abs(y-4))
    return ((6-y if y<=6 else 0)+(int(2<=x<=5)+int(3<=x<=4))*int(y in (3,4)),
        center-int(y==7),(center+1)//2-int(y==7),int(x in (3,4))+2*int(y==1),
        min(1,center//3)-int(y<4),int(y==7)*2-(7-y)+int(x in (1,6)))[p]

def exposure(p,status):
    a=status//2
    if not a or p==5:return 0
    return max(0,PRICE[p]-(MINPRICE[a] if status&1 else 0))

class Prior:
    def __init__(self,path,scale=5,mat=0.0,escape=.85,activity=0,check=0,castle=0):
        path=Path(path)
        self.raw=defaultdict(dict)
        for line in path.read_text().splitlines():
            tag,*vals,s=line.split('\t')
            if tag=='mode':self.mode=int(s)
            else:self.raw[tag][tuple(map(int,vals))]=float(s)
        self.scale=scale
        self.mat=mat
        self.escape=escape
        self.activity=activity
        self.check=check
        self.castle=castle
