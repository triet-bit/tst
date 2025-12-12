from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE, bdd2expr
import functools
import subprocess
import copy 
import numpy as np
import tracemalloc
import sys
import os
import time
from Task1_Parser import PetriNet
from Task2_Explicit import ReachabilityProbing

def graph2image(graph, output_name="bdd"): 
    dot_file = f"{output_name}.dot"
    png_file = f"{output_name}.png"
    
    with open(dot_file,'w') as f: 
        f.write(graph.to_dot())
    
    try:
        subprocess.run(["dot", "-Tpng", dot_file, "-o", png_file], check=True)
        # print(f"   [INFO] Đã tạo ảnh minh họa BDD: {png_file}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

class SymbolicPetriNet: 
    def __init__(self, init_state, places, transitions=None): 
        self.init_states = copy.deepcopy(init_state)
        self.cur_states = copy.deepcopy(init_state)
        self.places = sorted(copy.deepcopy(places))
        self.place_mappings = {name: i for i, name in enumerate(sorted(places))}
        self.X = bddvars('x', len(places))
        self.X_prime = bddvars('x_pr', len(places))
        self.encoded_init_state = self.state_encode(init_state)
        self.transitions = transitions
        self.node_mappings = {self.X_prime[i]: self.X[i] for i in range(len(places))}

    def state_encode(self, init_state): 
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
        total = BDDZERO 
        for transition_name, transition_obj in self.transitions.items(): 
            input_places = transition_obj.inputPlaces
            enable_term = BDDONE
            for input_name in input_places: 
                idx = self.place_mappings[input_name]
                enable_term = enable_term & self.X[idx]
            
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
            
            frame_term = BDDONE
            common_places  = set_inputs.union(set_outputs)

            for name in self.places: 
                if name not in common_places: 
                    idx = self.place_mappings[name]
                    frame_term = frame_term & ~(self.X_prime[idx] ^ self.X[idx])
            
            transition_term = enable_term & update_term & frame_term
            total = total | transition_term
        return total

    def compute_image(self, cur_state): 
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
            
            if new_total_R.equivalent(R):
                return R, i
            
            R = new_total_R
            i += 1
        return R, i

if __name__ == "__main__":
    # Danh sách file test
    files = ['Test1.pnml', 'Test2.pnml', 'Task3_Spurious.pnml']

    print(f"{'='*60}")
    print(f"{'TASK 3 BENCHMARK: EXPLICIT vs SYMBOLIC':^60}")
    print(f"{'='*60}")

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath): filepath = f'data/{filename}'
        if not os.path.exists(filepath): continue

        print(f"\n>>> PROCESSING: {filename}")
        
        try:
            net = PetriNet()
            net.parsePNML(filepath)
            net.verifyConsistency()
            
            # Explicit
            print("   [1] Running Explicit Reachability (BFS)...")
            tracemalloc.start()
            start_ex = time.time()
            
            if hasattr(net, 'get_explicit_reachable_markings'):
                explicit_states = net.get_explicit_reachable_markings()
                num_explicit = len(explicit_states)
            else:
                rp = ReachabilityProbing(net.transitions, net.getInitialMarkingMap())
                explicit_list = rp.run()
                num_explicit = len(explicit_list)

            time_ex = time.time() - start_ex
            _, peak_ex = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(f"       -> Done. Found {num_explicit} states.")


            # Symbolic
            print("   [2] Running Symbolic Reachability (BDD)...")
            petri_net_bdd = SymbolicPetriNet(
                init_state=net.getInitialMarkingMap(),
                places=list(net.places.keys()),
                transitions=net.transitions
            )

            tracemalloc.start()
            start_sym = time.time()
            
            bdd_image, iterations = petri_net_bdd.build_graph()
            
            time_sym = time.time() - start_sym
            _, peak_sym = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            try:
                num_sym = int(bdd_image.satisfy_count())
            except:
                num_sym = -1 # Quá lớn

            print(f"       -> Done. Converged in {iterations} iterations.")

            print("\n" + "-"*65)
            print(f"{'METRIC':<20} | {'EXPLICIT (BFS)':<20} | {'SYMBOLIC (BDD)':<20}")
            print("-"*65)
            print(f"{'Time (seconds)':<20} | {time_ex:<20.5f} | {time_sym:<20.5f}")
            
            mem_ex_mb = peak_ex / 1024 / 1024
            mem_sym_mb = peak_sym / 1024 / 1024
            print(f"{'Memory (MB)':<20} | {mem_ex_mb:<20.5f} | {mem_sym_mb:<20.5f}")
            
            print(f"{'Total States':<20} | {num_explicit:<20} | {num_sym if num_sym != -1 else 'Huge':<20}")
            print("-"*65)

            if time_sym < time_ex:
                print(f"   => Symbolic NHANH HƠN gấp {time_ex/time_sym:.1f} lần.")
            else:
                print(f"   => Symbolic chậm hơn (do overhead khởi tạo với mạng nhỏ).")
            
            if mem_sym_mb < mem_ex_mb:
                print(f"   => Symbolic TIẾT KIỆM BỘ NHỚ hơn gấp {mem_ex_mb/mem_sym_mb:.1f} lần.")
            
            # Vẽ ảnh nếu mạng nhỏ
            if len(net.places) < 20:
                base_name = os.path.splitext(filename)[0]
                graph2image(bdd_image, output_name=f"Minh_hoa_{base_name}")

        except Exception as e:
            print(f"   [ERROR] {e}")

    print("\n" + "="*60)