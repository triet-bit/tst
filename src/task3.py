from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE, bdd2expr
import functools
import subprocess
import copy 
import numpy as np
from Parser import *
from Explicit import *

def graph2image(graph): 
    dot_file = "bdd.dot"
    with open(dot_file,'w') as f: 
        f.write(graph.to_dot())
    png_file = 'bdd.png'
    subprocess.run(["dot", "-Tpng", dot_file, "-o", png_file])
    print("Created!", png_file)

class SymbolicPetriNet: 
    """
    init_state: map<string,int({0,1})>
    cur_state: map<string,int({0,1})> 
    
    places: list of places
    place_mappings: map<string,int(index)>
    """
    def __init__(self,init_state, places,transitions = None): 
        self.init_states = copy.deepcopy(init_state)
        self.cur_states = copy.deepcopy(init_state)
        self.places = sorted(copy.deepcopy(places))
        self.place_mappings = {name:i for i,name in enumerate(sorted(places))}
        self.X = bddvars('x',len(places))
        self.X_prime = bddvars('x_pr',len(places))
        self.encoded_init_state = self.state_encode(init_state)
        self.transitions = transitions
        self.node_mappings = {self.X_prime[i]: self.X[i] for i in range(len(places))}
    def state_encode(self,init_state): 
        bdd_res = BDDONE
        for name in self.places:    
            idx = self.place_mappings[name]
            value = init_state[name]

            if value == 1:
                bdd_res &= self.X[idx]
            else:
                bdd_res &= ~self.X[idx]
        return bdd_res.to_bdd() if hasattr(bdd_res, 'to_bdd') else bdd_res
    def transition_relating(self): 
        #iterate through each transition to get these 
        total = BDDZERO # disjuncton for all element
        for transition_name,transition_obj in self.transitions.items(): 
            # enable condition: 
            input_places = transition_obj.inputPlaces
            enable_term = BDDONE
            for input_name in input_places: 
                idx = self.place_mappings[input_name]
                enable_term = enable_term & self.X[idx]
            # update 
            #print('enable_term', bdd2expr(enable_term))
            # xet th p->t->p, tuc la self loop
            set_inputs = set(transition_obj.inputPlaces)
            set_outputs = set(transition_obj.outputPlaces)
            update_term = BDDONE
            true_input = set_inputs - set_outputs
            for input_name in true_input: 
                idx = self.place_mappings[input_name]
                update_term = update_term & ~self.X_prime[idx]

            for output_name in set_outputs: 
                idx = self.place_mappings[output_name]
                update_term = update_term & self.X_prime[idx]
            #print('update_term', bdd2expr(update_term))
            # frame condition
            frame_term = BDDONE
            common_places  = set_inputs.union(set_outputs)

            for name in self.places: 
                if name not in common_places: 
                    idx = self.place_mappings[name]
                    frame_term = frame_term &  ~(self.X_prime[idx] ^ self.X[idx] )
            #print('frame_term',frame_term)
            
            transition_term = enable_term & update_term & frame_term
            #print('transition_term',bdd2expr(transition_term))
            #print('before total', bdd2expr(total))
            total = total | transition_term
            #print('after total', bdd2expr(total))
        return total
    def compute_image(self,cur_state): 
        step1 = cur_state & self.transition_relating()
        step2 = step1.smoothing(self.X)
        next_states = step2.compose(self.node_mappings)
        return next_states
    def build_graph(self): 
        R = self.encoded_init_state
        i = 0
        while True:
            next_R = self.compute_image(R)
            
            new_total_R = R | next_R
            
            # Kiểm tra hội tụ (Fixed point)
            if new_total_R.equivalent(R):
                print(f"  Converged at iteration {i}. Total states encoded in BDD.")
                break
            
            R = new_total_R
            i += 1
        return R

if __name__ == "__main__":
    from task5 import OptimizingTargetFunc

    net = PetriNet()
    net.parsePNML('data/dining_3_philosophers.pnml')
    print('==',net.getInitialMarkingVector())
    print(">>>>>", ReachabilityProbing(transitions=net.transitions, initial_state=net.getInitialMarkingMap()).run())
    print("-" * 30)
    petri_net_bdd = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),places=list(net.places.keys()),transitions=net.transitions)
    weights = list(net.getWeightMap().values()) # access by indexing
    print("something", weights)
    print('****',petri_net_bdd.init_states)
    image = petri_net_bdd.build_graph()
    print(id(image.node))
    print(image.node)
    # graph2image(image)
    print(bdd2expr(image))
    print("-" * 30)
    reachables = ReachabilityProbing(transitions=net.transitions, initial_state=net.getInitialMarkingMap()).run()
    optim = OptimizingTargetFunc(reachables=reachables,
                                weights=weights, 
                                image=image
                                )
    print(optim.dynamic_programming_method())
    print(optim.naive_method())
    print(optim.branch_and_bound_method())
