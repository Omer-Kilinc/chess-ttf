from player.tree_search import Quest

class BoundTree(Quest):
    # If a single reply makes the new White move worse than a previous one,
    # further defenses can only reinforce that result. Turn off the generator
    # until the saved target and the attacking unit have been restored.
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.cut={g:self.f.g('reply.hidden.'+str(g)) for g in self.normal}
