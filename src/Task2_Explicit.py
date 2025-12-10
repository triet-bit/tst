from Task1_Parser import *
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

if __name__ == "__main__":
    import os
    import time
    
    # Danh sách file test cho Task 2
    files = ['Test1.pnml', 'Test2.pnml', 'Test_Spurious.pnml']

    print(f"{'='*30} TASK 2: EXPLICIT REACHABILITY {'='*30}")

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}'

        print(f"\n{'='*20} {filename} {'='*20}")

        print(f"\n>>> Đang xử lý file: {filename}")
        start_time = time.time()

        try:
            # 1. Parse
            net = PetriNet()
            if not os.path.exists(filepath):
                print(f"   [SKIP] Không tìm thấy file: {filepath}")
                continue
            net.parsePNML(filepath)

            # 2. Chạy thuật toán BFS/Explicit
            print(f"   + Đang chạy BFS tìm không gian trạng thái...")
            reachable_markings = net.get_explicit_reachable_markings()
            
            # 3. In kết quả
            count = len(reachable_markings)
            print(f"   + Tổng số trạng thái tìm thấy: {count}")
            
            # Chỉ in danh sách nếu số lượng nhỏ để tránh tràn màn hình
            if count <= 20:
                print(f"   + Danh sách các trạng thái (Markings):")
                sorted_markings = sorted(list(reachable_markings))
                for m in sorted_markings:
                    print(f"     {m}")
            else:
                print(f"   (Danh sách quá dài, ẩn chi tiết...)")

            run_time = time.time() - start_time
            print(f"   -> Thời gian thực thi: {run_time:.4f}s")

        except Exception as e:
            print(f"   [ERROR] Lỗi khi xử lý file {filename}: {e}")

    print("\n" + "="*80)