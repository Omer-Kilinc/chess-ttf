"""Alternative in-font learned policy for a Player with a score register at cursor+1."""
from collections import defaultdict
from player.move_generator import Player
from font.opentype import class_rules
from player.policy_weights import Prior


class PolicyPlayer(Player):
    def __init__(self,board,prior=None,rays=False):
        self.prior=prior or Prior()
        self.rays=rays
        super().__init__(board,level=1)

    def groom(self):
        # Same board cell and address, with one of six cheapest attacking pieces
        # and an independent bit indicating whether a Black defender remains.
        self.tagged={}
        self.by_status=defaultdict(list)
        self.status={}
        for role,tab in [('s',self.s),('d',self.d),('k',self.kd)]:
            for status in range(2 if role=='k' else 12):
                for (i,c),g in tab.items():
                    tag=g if not status else self.alloc('eval'+role+str(status)+'_',i,c)
                    self.tagged[g,status]=tag
                    self.status[tag]=(g,status,role)
                    self.by_status[status].append(tag)
                    which=self.active_s if role=='s' else self.active_d
                    which[tag]=(i,c)
        self.where={v:i for v,(i,c) in {**self.active_s,**self.active_d}.items()}
        self.base_dst={g:i for (i,c),g in self.d.items()}
        super().groom()

    def tag_pressure(self):
        p=self.p
        where={v:self.where[v] for v in self.by_status[0] if self.status[v][2]!='k'}
        w_actions={}
        for char,rank in zip('pnbrqk',(1,2,2,3,4,5)):
            op=p.single({v:self.tagged[v,rank*2] for v in where},'Cheapest attacker '+char)
            w_actions[char]=[op]
        enemy=self.attacks(where,True,w_actions)
        ally_tags={v:self.tagged[g,x+1] for v,(g,x,r) in self.status.items() if not x%2}
        ally=p.single(ally_tags,'Guarded by Black')
        support=self.attacks({v:self.where[v] for v in ally_tags},False,dict.fromkeys('pnbrqk',[ally]))
        self.pressure=[enemy,support]

    def to_score(self,slots,adjust,flags,title):
        # Class of the active cell indexes a score delta. The rest of the
        # board is skipped with a mark filter, so cursor and score follow it.
        groups={}
        cases=[]
        lookup={}
        for v,(i,c) in slots.items():
            delta=adjust(c,self.status[v][1],self.doubles[v]) if hasattr(self,"doubles") else adjust(c,self.status[v][1])
            if not delta:continue
            if delta not in lookup:
                lookup[delta]=len(lookup)+1
                cases.append((lookup[delta],(),(0,0),(),[(2,self.add(delta))]))
            groups[v]=lookup[delta]
        if not groups:return self.p.single({self.b.cur:self.b.cur})
        return self.p.put(6,class_rules(groups,cases),title,flags)
