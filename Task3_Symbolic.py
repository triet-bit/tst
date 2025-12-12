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

# --- TỰ ĐỘNG IMPORT MODULE ---
try:
    from Task1_Parser import PetriNet
    from Task2_Explicit import ReachabilityProbing
except ImportError:
    try:
        from Task1_Parser import PetriNet
        from Task2_Explicit import ReachabilityProbing
    except ImportError:
        try:
            from Task1_Parser import PetriNet
            from Task2_Explicit import ReachabilityProbing
        except ImportError:
             pass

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
    files = ['Test1.pnml', 'Test2.pnml']

    print(f"{'='*30} TASK 3: SYMBOLIC REACHABILITY (BDD) {'='*30}")

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}' # Fallback
        
        if not os.path.exists(filepath): continue

        print(f"\n{'='*20} {filename} {'='*20}")
        
        start_time = time.time()

        try:
            net = PetriNet()
            net.parsePNML(filepath)
            
            petri_net_bdd = SymbolicPetriNet(
                init_state=net.getInitialMarkingMap(),
                places=list(net.places.keys()),
                transitions=net.transitions
            )

            tracemalloc.start()
            
            bdd_image, iterations = petri_net_bdd.build_graph()
            
            current_mem, peak_mem = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            run_time = time.time() - start_time
            
            print(f"+ Số vòng lặp (Iterations): {iterations}")
            
            try:
                total_states = bdd_image.satisfy_count()
                print(f"+ Tổng số trạng thái (Reachable States): {int(total_states)}")
            except:
                print(f"+ Tổng số trạng thái: (Quá lớn để đếm)")

            print(f"+ Thời gian thực thi: {run_time:.4f}s")
            print(f"+ Bộ nhớ tiêu thụ (Peak): {peak_mem / 1024 / 1024:.4f} MB")
            print("-" * 40) 

            if len(net.places) < 20: # Chỉ vẽ nếu mạng nhỏ
                base_name = os.path.splitext(filename)[0]
                graph2image(bdd_image, output_name=f"Minh_hoa_{base_name}")

        except Exception as e:
            print(f"[ERROR] Lỗi khi xử lý file {filename}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)