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
from Task1_Parser import *
from Task2_Explicit import *

def graph2image(graph): 
    dot_file = "bdd.dot"
    with open(dot_file,'w') as f: 
        f.write(graph.to_dot())
    png_file = 'minh hoa.png'
    subprocess.run(["dot", "-Tpng", dot_file, "-o", png_file])
    print("-" * 30)
    print("Da tao ra hinh anh minh hoa:", png_file)
    print("-" * 30)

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
            # Tính trạng thái tiếp theo
            next_R = self.compute_image(R)
            
            # Hợp với trạng thái cũ
            new_total_R = R | next_R
            
            # Kiểm tra hội tụ (Fixed point)
            if new_total_R.equivalent(R):
                # Đã hội tụ, trả về R và số vòng lặp i
                return R, i
            
            R = new_total_R
            i += 1
            
        return R, i

def graph2image(graph, output_name="bdd"): 
    dot_file = f"{output_name}.dot"
    png_file = f"{output_name}.png"
    
    with open(dot_file,'w') as f: 
        f.write(graph.to_dot())
    
    # Kiểm tra xem có lệnh dot (Graphviz) không để tránh lỗi crash
    try:
        subprocess.run(["dot", "-Tpng", dot_file, "-o", png_file], check=True)
        print(f"   [INFO] Đã tạo ảnh minh họa BDD: {png_file}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"   [WARNING] Không thể tạo ảnh (cần cài đặt Graphviz). File dot vẫn được lưu tại: {dot_file}")

if __name__ == "__main__":
    # Danh sách file test cho Task 3
    files = ['Test1.pnml', 'Test2.pnml']

    print(f"{'='*30} TASK 3: SYMBOLIC REACHABILITY (BDD) {'='*30}")

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}' # Fallback
        
        if not os.path.exists(filepath): continue

        print(f"\n{'='*20} {filename} {'='*20}")
        print(f">>> Đang xử lý file: {filename}")
        
        start_time = time.time()

        try:
            # 1. Parse
            net = PetriNet()
            net.parsePNML(filepath)
            
            # 2. Setup Symbolic Net
            print(f"   + Khởi tạo Symbolic Petri Net...")
            petri_net_bdd = SymbolicPetriNet(
                init_state=net.getInitialMarkingMap(),
                places=list(net.places.keys()),
                transitions=net.transitions
            )

            # 3. Build BDD Graph
            print(f"   + Đang xây dựng BDD (Reachability Analysis)...")
            tracemalloc.start()
            
            # --- CẬP NHẬT: Nhận về cả số vòng lặp ---
            bdd_image, iterations = petri_net_bdd.build_graph()
            
            current_mem, peak_mem = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            # 4. In kết quả chi tiết
            run_time = time.time() - start_time
            
            print("-" * 40)
            print(f"   [KẾT QUẢ]")
            print(f"   + Số vòng lặp (Iterations): {iterations}")
            
            # Đếm tổng số trạng thái đạt được (Reachable Markings)
            # Hàm satisfy_count() trả về số lượng tổ hợp biến làm hàm BDD = 1
            try:
                total_states = bdd_image.satisfy_count()
                print(f"   + Tổng số trạng thái (Reachable States): {int(total_states)}")
            except:
                print(f"   + Tổng số trạng thái: (Quá lớn để đếm)")

            print(f"   + Thời gian thực thi: {run_time:.4f}s")
            print(f"   + Bộ nhớ tiêu thụ (Peak): {peak_mem / 1024 / 1024:.4f} MB")
            print("-" * 40)

            # 5. Tạo ảnh minh họa (tên file ảnh dựa theo tên file pnml)
            if len(net.places) < 20: # Chỉ vẽ nếu mạng nhỏ
                base_name = os.path.splitext(filename)[0]
                graph2image(bdd_image, output_name=f"Minh_hoa_{base_name}")

        except Exception as e:
            print(f"   [ERROR] Lỗi khi xử lý file {filename}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*80)