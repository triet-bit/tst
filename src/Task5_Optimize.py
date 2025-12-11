
from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE, bdd2expr
import functools
import subprocess
import copy 
import numpy as np
from Task1_Parser import *
from Task2_Explicit import *
class OptimizingTargetFunc: 
    def __init__(self, reachables,weights,image, sym_net): 
        self.reachables = [np.array(reachable) for reachable in reachables]
        self.image = image
        self.weights = np.array(weights)
        self.n_places = len(self.weights)
        self.root_to_index = {}

        if hasattr(sym_net, 'X'):
            for i in range(self.n_places):
                if i < len(sym_net.X):
                    # .node.root là ID định danh của biến trong hệ thống PyEDA
                    bdd_var_id = sym_net.X[i].node.root
                    self.root_to_index[bdd_var_id] = i
        else:
            print("[ERROR] sym_net truyền vào không phải là object SymbolicPetriNet hợp lệ!")

    # Xử lý bằng Brute force
    def naive_method(self): 
        res = -10e9
        save = None
        for candidate in self.reachables: 
            t = np.dot(candidate,self.weights)
            if t > res: 
                res = t
                save = candidate     
        return int(res), save.tolist()
    

    # Xử lí bằng Dynamic program
    def dynamic_programming_method(self):
        # map dp_value: (node_id, i) => value
        # dùng để lưu giá trị của đường đi tối ưu từ node có key: (node_id, i) tới node cuối
        dp_value = {}

        # map dp_cand: (node_id, i) => routing value (0 hoặc 1)
        # dùng để lưu quyết định chọn node đi tiếp từ node có key: (node_id, i)
        dp_cand = {}

        weights = self.weights.tolist()

        def compute_value(node,i):
            # node của hàm đệ quy đầu sẽ là root của BDD

            # i là biến đếm dùng để xử lí trường hợp "nhảy" node của BDD rút gọn
            # i sẽ tăng lên 1 mỗi lần gọi đệ quy
            key = (id(node),i)

            # Nếu gặp kết quả đã tính
            if key in dp_value: 
                return dp_value[key]

            # Base case 1: Đường cụt (False)
            if node.root == -1: 
                dp_value[key] = float('-inf')
                return float('-inf')
            
            # Base case 2: Về đích (True)
            if node.root == -2:
                # result = sum(weights[j] for j in range(i,self.n_places))
                # dp_value[key] = result
                # return result

                # Xử lí những node "don't care" sau node cuối:
                # chỉ cộng vào result nếu trọng số của những node sau (nếu có) khi weight của chúng > 0
                result = sum(w for w in weights[i:] if w > 0)

                dp_value[key] = result
                return result
            
            # Nếu biến đếm i vượt qua số node của BDD
            if i>= self.n_places: 
                dp_value[key] = 0 
                return 0 
            
            # var_index dùng để đánh số thứ tự của node đang xét, dùng để đối chiếu với i để phát hiện "nhảy" node
            var_index = node.root - 1

            # Nếu đang "nhảy node" => gọi đệ quy tới khi var_index == i
            if var_index > i: 
                if self.weights[i] >0: 
                    result = weights[i] + compute_value(node,i+1)
                    dp_cand[key] =1
                else: 
                    result = compute_value(node,i+1)
                    dp_cand[key] = 0 
                dp_value[key] = result
                return result
            
            # Nếu không rơi vào base cases hay đang "nhảy" node => tính và so sánh low/high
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
            cur_node = node # node truyền vào là root của BDD
            cur_i = i

            # lặp tới i nào size của marking = n_place
            while cur_i < self.n_places: 
                key = (id(cur_node),cur_i)

                # Nếu node dẫn về False
                if cur_node.root == -1: 
                    break
                    
                # Nếu node dẫn về True
                if cur_node.root == -2:
                    # Xử lý những node "don't care" (nếu có):
                    for j in range(cur_i, self.n_places): 
                        marking.append(1 if self.weights[j]>0 else 0)
                    break

                var_index = cur_node.root - 1

                # Nếu có "nhảy" node thì xử lí như hàm trên
                if var_index > cur_i: 
                    choice = dp_cand.get(key,0)
                    marking.append(choice)
                    cur_i += 1
                    continue
                
                # Nếu không rơi vào base cases hay đang "nhảy" node => quyết định node tiếp theo dựa vào dp_cand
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

    def branch_and_bound_method(self):
        # 1. Precompute (Tính trước) bảng Heuristic cho Cận trên (Upper Bound)
        # max_remaining[i] = Tổng tất cả các trọng số DƯƠNG từ i đến hết.
        # Ý nghĩa: Đây là số điểm tối đa có thể kiếm thêm được từ bước i.
        max_remaining = [0] * (self.n_places + 1)
        for i in range(self.n_places - 1, -1, -1):
            weight = self.weights[i]
            max_remaining[i] = max_remaining[i+1] + (weight if weight > 0 else 0)

        # Biến lưu kỷ lục toàn cục
        self.best_val = float('-inf')
        self.best_path = []

        def solve(node, i, current_score, current_path):
            # Nếu điểm hiện tại + điểm tối đa có thể kiếm thêm <= Kỷ lục hiện có  -> Nhánh không thể tối ưu hơn, bỏ
            if i < self.n_places:
                potential_max = current_score + max_remaining[i]
                if potential_max <= self.best_val:
                    return

            # Base case 1: Đường cụt (False)
            if node == BDDZERO.node:
                return

            # Base case 2: Về đích (True)
            if node == BDDONE.node:
                # Cộng nốt các trọng số dương còn lại
                final_score = current_score
                suffix_path = []
                for j in range(i, self.n_places):
                    if self.weights[j] > 0:
                        final_score += self.weights[j]
                        suffix_path.append(1)
                    else:
                        suffix_path.append(0)
                
                # Cập nhật kỷ lục nếu tìm thấy đường ngon hơn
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

            # --- XỬ LÝ REDUCED BDD (Biến bị "nhảy") ---
            var_index = self.root_to_index.get(node.root, i)
            if var_index > i:
                # Tính điểm các biến bị thiếu (Greedy: dương lấy 1, âm lấy 0)
                gap_score = 0
                gap_path = []
                for j in range(i, var_index):
                    if self.weights[j] > 0:
                        gap_score += self.weights[j]
                        gap_path.append(1)
                    else:
                        gap_path.append(0)
                
                # Đệ quy tiếp với node hiện tại nhưng index nhảy đến var_index
                solve(node, var_index, current_score + gap_score, current_path + gap_path)
                return

            # --- RẼ NHÁNH (BRANCHING) ---
            # Chiến thuật: Thử nhánh "ngon" trước để cập nhật best_val sớm -> Tỉa tốt hơn
            
            # Nếu trọng số dương -> Nhánh 1 (High) hứa hẹn hơn
            if self.weights[i] > 0:
                # Thử nhánh 1 trước
                solve(node.hi, i + 1, current_score + self.weights[i], current_path + [1])
                # Sau đó thử nhánh 0
                solve(node.lo, i + 1, current_score, current_path + [0])
            else:
                # Nếu trọng số âm/bằng 0 -> Nhánh 0 (Low) hứa hẹn hơn (đỡ bị trừ điểm)
                solve(node.lo, i + 1, current_score, current_path + [0])
                solve(node.hi, i + 1, current_score + self.weights[i], current_path + [1])

        # Bắt đầu chạy thuật toán từ Root
        # Lưu ý: Cần bọc node lại nếu self.image là object wrapper, còn nếu là node trần thì truyền thẳng
        start_node = self.image.node if hasattr(self.image, 'node') else self.image
        solve(start_node, 0, 0, [])

        return int(self.best_val), self.best_path


if __name__ == "__main__":
    import time
    import os
    # Import class Symbolic từ file Task3 (đảm bảo file Task3_Symbolic.py nằm cùng thư mục)
    from Task3_Symbolic import SymbolicPetriNet

    # Danh sách các file test (Dựa theo ảnh anh cung cấp)
    files = ['Test1.pnml', 'Test2.pnml', 'eval_opt_deep.pnml']

    print(f"{'='*30} TASK 5: OPTIMIZATION {'='*30}")

    for filename in files:
        filepath = f'../data/{filename}'
        
        # Kiểm tra file tồn tại
        if not os.path.exists(filepath):
            print(f"[SKIP] Không tìm thấy file: {filepath}")
            continue

        print(f"\n>>> Đang xử lý file: {filename}")
        
        try:
            # 1. Parse PNML và lấy Trọng số
            net = PetriNet()
            if not net.parsePNML(filepath):
                continue
            
            # Lấy vector trọng số (đảm bảo thứ tự sort theo ID place)
            weight_map = net.getWeightMap()
            weights = list(weight_map.values())
            print(f"   + Weights vector: {weights}")

            # 2. Chuẩn bị dữ liệu cho Naive Method (Cần tập reachable tường minh)
            print("   + Đang chạy Explicit Search (cho Naive Method)...")
            explicit_start = time.time()
            # Lưu ý: Hàm này trả về set(tuple), cần convert sang list(list)
            explicit_markings_set = net.get_explicit_reachable_markings()
            explicit_markings_list = [list(m) for m in explicit_markings_set]
            print(f"     -> Tìm thấy {len(explicit_markings_list)} trạng thái (Time: {time.time()-explicit_start:.4f}s)")

            # 3. Chuẩn bị dữ liệu cho Symbolic Method (Cần BDD Image)
            print("   + Đang xây dựng BDD Image (cho DP & BnB)...")
            sym_start = time.time()
            sym_net = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),
                                       places=list(net.places.keys()),
                                       transitions=net.transitions)
            bdd_image = sym_net.build_graph() # Hàm này trả về node BDD đại diện tập Reachable
            print(f"     -> BDD xây dựng xong (Time: {time.time()-sym_start:.4f}s)")

            # 4. KHỞI TẠO BỘ TỐI ƯU HÓA
            optimizer = OptimizingTargetFunc(
                reachables=explicit_markings_list,
                weights=weights,
                image=bdd_image,
                sym_net = sym_net
            )

            print("\n   --- SO SÁNH HIỆU NĂNG 3 PHƯƠNG PHÁP ---")

            # --- Method 1: Naive (Brute Force) ---
            t1 = time.time()
            val_naive, vec_naive = optimizer.naive_method()
            time_naive = time.time() - t1
            print(f"   [1] Naive Method:       Max = {val_naive} | Time = {time_naive:.6f}s")

            # --- Method 2: Dynamic Programming on BDD ---
            t2 = time.time()
            val_dp, vec_dp = optimizer.dynamic_programming_method()
            time_dp = time.time() - t2
            print(f"   [2] Dynamic Prog (BDD): Max = {val_dp} | Time = {time_dp:.6f}s")

            # --- Method 3: Branch and Bound on BDD ---
            t3 = time.time()
            val_bnb, vec_bnb = optimizer.branch_and_bound_method()
            time_bnb = time.time() - t3
            print(f"   [3] Branch & Bound:     Max = {val_bnb} | Time = {time_bnb:.6f}s")

            # 5. Kiểm tra kết quả
            if val_naive == val_dp == val_bnb:
                print(f"   => KẾT QUẢ KHỚP NHAU! Vector tối ưu: {vec_bnb}")
            else:
                print(f"   => CẢNH BÁO: Kết quả lệch nhau!")
                print(f"      Naive: {val_naive}, DP: {val_dp}, BnB: {val_bnb}")

        except Exception as e:
            print(f"   [ERROR] Lỗi khi chạy file {filename}: {e}")
            import traceback
            traceback.print_exc()
            
    print("\n" + "="*80)