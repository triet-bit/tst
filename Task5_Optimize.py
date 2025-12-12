from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE, bdd2expr
import functools
import subprocess
import copy 
import numpy as np
import sys
import os
import time
import tracemalloc

# Tự động import module (hỗ trợ cả chạy từ thư mục gốc và thư mục con)
try:
    from Task1_Parser import PetriNet
    from Task2_Explicit import ReachabilityProbing
    from Task3_Symbolic import SymbolicPetriNet
except ImportError:
    try:
        from Task1_Parser import PetriNet
        from Task2_Explicit import ReachabilityProbing
        from Task3_Symbolic import SymbolicPetriNet
    except ImportError:
         pass

class OptimizingTargetFunc: 
    def __init__(self, reachables, weights, image, sym_net): 
        self.reachables = [np.array(reachable) for reachable in reachables]
        self.image = image
        self.weights = np.array(weights)
        self.n_places = len(self.weights)
        self.root_to_index = {}

        if hasattr(sym_net, 'X'):
            for i in range(self.n_places):
                if i < len(sym_net.X):
                    bdd_var_id = sym_net.X[i].node.root
                    self.root_to_index[bdd_var_id] = i
        else:
            print("[ERROR] sym_net truyền vào không phải là object SymbolicPetriNet hợp lệ!")

    # --- METHOD 1: NAIVE (BRUTE FORCE) ---
    def naive_method(self): 
        res = -float('inf')
        save = []
        count = 0 # Biến đếm số trạng thái đã kiểm tra
        
        if not self.reachables: return 0, [], 0

        for candidate in self.reachables: 
            count += 1
            t = np.dot(candidate, self.weights)
            if t > res: 
                res = t
                save = candidate     
        
        # Trả về: Giá trị Max, Vector, Số trạng thái đã duyệt
        return int(res), (save.tolist() if save is not None else []), count
    
    # --- METHOD 2: BRANCH AND BOUND (BDD) ---
    def branch_and_bound_method(self):
        # Precompute Heuristic (Cận trên)
        max_remaining = [0] * (self.n_places + 1)
        for i in range(self.n_places - 1, -1, -1):
            weight = self.weights[i]
            max_remaining[i] = max_remaining[i+1] + (weight if weight > 0 else 0)

        self.best_val = float('-inf')
        self.best_path = []
        self.nodes_visited = 0 # Biến đếm số node BDD đã duyệt

        def solve(node, i, current_score, current_path):
            self.nodes_visited += 1 # Tăng biến đếm mỗi khi thăm 1 node
            
            # Pruning (Cắt tỉa cận)
            if i < self.n_places:
                potential_max = current_score + max_remaining[i]
                if potential_max <= self.best_val:
                    return

            # Base case 1: Đường cụt (Zero Node)
            if node == BDDZERO.node: 
                return

            # Base case 2: Đích (One Node)
            if node == BDDONE.node:  
                final_score = current_score
                suffix_path = []
                for j in range(i, self.n_places):
                    if self.weights[j] > 0:
                        final_score += self.weights[j]
                        suffix_path.append(1)
                    else:
                        suffix_path.append(0)
                
                if final_score > self.best_val:
                    self.best_val = final_score
                    self.best_path = current_path + suffix_path
                return

            # Base case 3: Hết biến (Out of bound)
            if i >= self.n_places:
                if current_score > self.best_val:
                    self.best_val = current_score
                    self.best_path = current_path
                return

            # Map Index
            var_index = self.root_to_index.get(node.root, i)
            
            # Xử lý Reduced BDD (Biến bị nhảy cóc)
            if var_index > i:
                gap_score = 0
                gap_path = []
                for j in range(i, var_index):
                    if self.weights[j] > 0:
                        gap_score += self.weights[j]
                        gap_path.append(1)
                    else:
                        gap_path.append(0)
                
                solve(node, var_index, current_score + gap_score, current_path + gap_path)
                return

            # Branching 
            # Ưu tiên nhánh hứa hẹn hơn (Greedy strategy)
            if self.weights[i] > 0:
                solve(node.hi, i + 1, current_score + self.weights[i], current_path + [1])
                solve(node.lo, i + 1, current_score, current_path + [0])
            else:
                solve(node.lo, i + 1, current_score, current_path + [0])
                solve(node.hi, i + 1, current_score + self.weights[i], current_path + [1])

        # Bắt đầu thuật toán
        start_node = self.image.node if hasattr(self.image, 'node') else self.image
        solve(start_node, 0, 0, [])

        # Trả về: Giá trị Max, Vector, Số node đã duyệt
        return int(self.best_val), self.best_path, self.nodes_visited

if __name__ == "__main__":
    # Danh sách file test cụ thể theo yêu cầu
    files = ['Test1.pnml', 'Task5_medium.pnml', 'Task5_deep.pnml']

    print(f"{'='*30} TASK 5: OPTIMIZATION {'='*30}")

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}' # Fallback path
        
        if not os.path.exists(filepath):
            print(f"[SKIP] Không tìm thấy file: {filepath}")
            continue

        print(f"\n{'='*30} {filename} {'='*30}")
        
        # --- CẤU HÌNH CHẠY ---
        run_naive = True
        # Nếu là file deep, chỉ chạy BnB (tắt Naive)
        if filename == 'Task5_deep.pnml' or filename == 'eval_opt_deep.pnml':
            run_naive = False
            print("   [CONFIG] File lớn/sâu -> Chỉ chạy Branch & Bound.")

        try:
            net = PetriNet()
            if not net.parsePNML(filepath): continue
            net.verifyConsistency()
            
            weight_map = net.getWeightMap()
            weights = list(weight_map.values())

            explicit_markings_list = []
            if run_naive:
                print("   + Đang chạy Explicit Search (cho Naive Method)...")
                explicit_start = time.time()
                tracemalloc.start()
                if hasattr(net, 'get_explicit_reachable_markings'):
                     explicit_markings_set = net.get_explicit_reachable_markings()
                     explicit_markings_list = [list(m) for m in explicit_markings_set]
                else:
                     rp = ReachabilityProbing(net.transitions, net.getInitialMarkingMap())
                     explicit_markings_list = [list(m.values()) for m in rp.run()]
                explicit_end = time.time() - explicit_start
                _, peak_ex = tracemalloc.get_traced_memory()
                tracemalloc.stop
                print(f"     -> Tìm thấy {len(explicit_markings_list)} trạng thái (Time: {explicit_end:.4f}s | Memory: {peak_ex/1024/1024:.4f} MB)")
            else:
                print("   + [SKIP] Bỏ qua Explicit Search (Không cần cho BnB).")

            print("   + Đang xây dựng BDD Image (cho BnB)...")
            tracemalloc.start()
            sym_start = time.time()
            sym_net = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),
                                       places=list(net.places.keys()),
                                       transitions=net.transitions)
            bdd_image, _ = sym_net.build_graph() 
            sym_end = time.time() - sym_start
            _, peak_sym = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(f"     -> BDD xây dựng xong (Time: {time.time()-sym_start:.4f}s | Memory: {peak_sym/1024/1024:.4f} MB)")

            optimizer = OptimizingTargetFunc(
                reachables=explicit_markings_list,
                weights=weights,
                image=bdd_image,
                sym_net=sym_net 
            )

            print("\n   --- KẾT QUẢ ---")

            # Naive (Nếu được bật) 
            if run_naive:
                tracemalloc.start()
                t1 = time.time()
                val_naive, vec_naive, nodes_naive = optimizer.naive_method()
                t1_end = time.time() - t1
                _, peak_naive = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                print(f"   [Naive] Max: {val_naive} | Time: {t1_end:.6f}s | Checked: {nodes_naive} states | Memory: {peak_naive/1024/1024:.4f} MB")
            
            # BnB (Luôn chạy)
            tracemalloc.start()
            t2 = time.time()
            val_bnb, vec_bnb, nodes_bnb = optimizer.branch_and_bound_method()
            t2_end = time.time() - t2
            _, peak_bnb = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            print(f"   [BnB]   Max: {val_bnb} | Time: {t2_end:.6f}s | Visited: {nodes_bnb} nodes | Memory: {peak_bnb/1024/1024:.4f} MB")

            # So sánh nếu chạy cả 2
            if run_naive:
                if val_naive == val_bnb:
                    print(f"   => KHỚP: Vector {vec_bnb}")
                else:
                    print(f"   => LỆCH: {val_naive} vs {val_bnb}")
            else:
                 print(f"   => Kết quả BnB: Vector {vec_bnb}")

        except Exception as e:
            print(f"   [ERROR] Lỗi khi chạy file {filename}: {e}")
            import traceback
            traceback.print_exc()
            
    print("\n" + "="*80)