class ReachabilityProbing:
    def __init__(self, transitions, initial_state):
        self.transitions = transitions
        self.initial_state = initial_state
        self.results = []  


    def dfs(self, i, init_state):
        if list(init_state.values()) in self.results:
            return True
        if  i > 2**len(init_state): 
            return True
        self.results.append(list(init_state.values()))
        for transition in self.transitions: 
            if not all(init_state[p] == 1 for p in self.transitions[transition].inputPlaces):
                continue  
            if len(self.transitions[transition].inputPlaces) !=0: # transition has input
                next_state = init_state.copy()
                for inputplace in self.transitions[transition].inputPlaces: 
                    if next_state[inputplace] == 1: 
                        next_state[inputplace] = 0
                for outputplace in self.transitions[transition].outputPlaces: 
                        next_state[outputplace] = min(1,next_state[outputplace]+1)
                self.dfs(i+1,next_state)
        return False
    def run(self):
        self.dfs(0, self.initial_state)
        self.results.sort()
        return self.results