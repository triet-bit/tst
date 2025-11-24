from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE, bdd2expr
import functools
import subprocess
import copy 
from utils.Parser import *
import numpy as np
from utils.DFS import *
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
            print('enable_term', bdd2expr(enable_term))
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
            print('update_term', bdd2expr(update_term))
            # frame condition
            frame_term = BDDONE
            common_places  = set_inputs.union(set_outputs)

            for name in self.places: 
                if name not in common_places: 
                    idx = self.place_mappings[name]
                    frame_term = frame_term &  ~(self.X_prime[idx] ^ self.X[idx] )
            print('frame_term',frame_term)
            
            transition_term = enable_term & update_term & frame_term
            print('transition_term',bdd2expr(transition_term))
            print('before total', bdd2expr(total))
            total = total | transition_term
            print('after total', bdd2expr(total))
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

class OptimizingTargetFunc: 
    def __init__(self, reachables,weights,image): 
        self.reachables = [np.array(reachable) for reachable in reachables]
        self.image = image
        self.weights = np.array(weights)
        self.n_places = len(self.weights)
    def naive_method(self): 
        res = -10e9
        save = None
        for candidate in self.reachables: 
            t = np.dot(candidate,self.weights)
            if t > res: 
                res = t
                save = candidate     
        return int(res), save.tolist()
    def dynamic_programming_method(self): 
        dp_value = {}
        dp_cand = {}
        weights = self.weights.tolist()
        def compute_value(node,i): 
            key = (id(node),i)

            if key in dp_value: 
                return dp_value[key]

            if node.root == -1: 
                dp_value[key] = float('-inf')
                return float('-inf')
            if node.root == -2: 
                result = sum(weights[j] for j in range(i,self.n_places))
                dp_value[key] = result
                return result
            if i>= self.n_places: 
                dp_value[key] = 0 
                return 0 
            
            var_index = node.root - 1
            if var_index > i: 
                if self.weights[i] >0: 
                    result = weights[i] + compute_value(node,i+1)
                    dp_cand[key] =1
                else: 
                    result = compute_value(node,i+1)
                    dp_cand[key] = 0 
                dp_value[key] = result
                return result
            low = compute_value(node.lo, i+1)
            high = weights[i] + compute_value(node.hi,i+1)
            if high >= low: 
                dp_value[key] = high
                dp_cand[key] = 1
            else: 
                dp_value[key] = low
                dp_cand[key] = 0 
            return dp_value[key]
        def trace_route(node,i): 
            marking = []
            cur_node = node
            cur_i = i 
            while cur_i < self.n_places: 
                key = (id(cur_node),cur_i)

                if cur_node.root == -1: 
                    break
                if cur_node.root == -2: 
                    for j in range(cur_i, self.n_places): 
                        marking.append(1 if self.weights[j]>0 else 0)
                    break
                var_index = cur_node.root - 1

                if var_index > cur_i: 
                    choice = dp_cand.get(key,0)
                    marking.append(choice)
                    cur_i += 1
                    continue
                choice = dp_cand.get(key,0)
                marking.append(choice)

                if choice == 1: 
                    cur_node = cur_node.hi
                else: 
                    cur_node = cur_node.lo
                cur_i += 1
            return marking
        optimal_value = compute_value(self.image.node, 0)
        
        if optimal_value == float('-inf'):
            return optimal_value, np.array([])
        optimal_marking = trace_route(self.image.node, 0)
        
        return optimal_value, optimal_marking

if __name__ == "__main__":

    net = PetriNet()
    net.parsePNML('data/test.pnml')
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
    graph2image(image)
    print(bdd2expr(image))
    print("-" * 30)
    reachables = ReachabilityProbing(transitions=net.transitions, initial_state=net.getInitialMarkingMap()).run()
    optim = OptimizingTargetFunc(reachables=reachables,
                                weights=weights, 
                                image=image
                                )
    print(optim.dynamic_programming_method())
    print(optim.naive_method())
