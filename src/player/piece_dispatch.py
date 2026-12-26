"""Inline the move programs for all piece types in a square's class switch."""
from font.opentype import class_rules

class Dispatch:
    def dispatch(self,i,groups):
        # h8 falls outside the control glyph's 64-slot input window.
        # Keep the ordinary two-window dispatcher for that square.
        if i==63:return super().dispatch(i,groups)
        ids={g:7 for g in self.normal}
        ids.update({g:8 for g in self.risk.values()})
        cases=[]
        for kind,(pc,src) in enumerate(groups.items(),1):
            ids.update({g:kind for g in src})
            rest=[0]*63
            rest[i]=kind
            cases.append((7,(),rest,(),self.kernel_records(i,pc)))
            if pc!='k':
                cases.append((8,(),rest,(),[self.endrisk,*self.kernel_records(i,pc,True)]))
        return self.p.match(class_rules(ids,cases),'Inline move programs '+str(i))
