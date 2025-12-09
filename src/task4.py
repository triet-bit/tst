from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE
import pulp 

class DeadlockDetectorILP:
    #khởi tạo Deadloc Detector với symbolicNet đã được parsed từ file PNML
    def __init__(self, symbolicNet):
        self.net = symbolicNet
        self.places = self.net.places
        self.transitions = self.net.transitions

    #Tìm deadlock bằng cách kết hợp ILP  và BDD.
    def detectDeadlock(self, reachableMarkingsBDD): 
        
        # Khởi tạo bài toán ILP
        ilpProblem = pulp.LpProblem("Deadlock Detector", pulp.LpMaximize)
        
        # Tạo biến ILP: placeVars[p] = 1 nếu place p có token, ngược lại = 0
        placeVars = {p: pulp.LpVariable(f"x_{p}", cat='Binary') for p in self.places}

        # Transition t bị disable nếu: Tổng token ở input places < Số lượng input places
        for transitionName, transitionObj in self.transitions.items():
            inputPlaces = transitionObj.inputPlaces
            
            # Nếu transition không có input, nó luôn enable -> Không bao giờ có deadlock
            if not inputPlaces:
                continue 
            
            # sum(x[p]) <= len(inputs) - 1
            inputPlaceVars = [placeVars[p] for p in inputPlaces]
            ilpProblem += pulp.lpSum(inputPlaceVars) <= len(inputPlaces) - 1, f"Disable_{transitionName}"

        #Tìm ứng viên từ ILP -> Kiểm tra bằng BDD
        iterationCount = 0
        while True:
            iterationCount += 1
            # Giải ILP
            solveStatus = ilpProblem.solve(pulp.PULP_CBC_CMD(msg=0))
            
            # Nếu không tìm thấy nghiệm ILP, các marking luôn có token -> Không tồn tại marking nào (kể cả không reachable) làm chết hệ thống
            if solveStatus != pulp.LpStatusOptimal:
                print("The system is Live! No Deadlock Found.")
                return False, None, iterationCount
            
            # Trích xuất candidateMarking (Marking ứng viên) từ kết quả ILP
            candidateMarkingMap = {p: int(pulp.value(placeVars[p]) or 0) for p in self.places}
            
            # Kiểm tra xem candidateMarking có thuộc tập Reachable không
            # Tạo biểu thức BDD cho marking này
            candidateBDDExpr = BDDONE
            for pName, val in candidateMarkingMap.items():
                BDDVarIndex = self.net.place_mappings[pName]
                if val == 1:
                    candidateBDDExpr &= self.net.X[BDDVarIndex]
                else:
                    candidateBDDExpr &= ~self.net.X[BDDVarIndex]
            
            # Giao BDD: Reachable & Candidate
            # Nếu kết quả khác Zero -> Tìm thấy Deadlock thật sự
            if not (reachableMarkingsBDD & candidateBDDExpr).is_zero():
                
                # Chỉ in những Place có token (giá trị = 1) cho gọn
                deadlock_places = {p: v for p, v in candidateMarkingMap.items() if v > 0}
            
                deadlockVector = [candidateMarkingMap[p] for p in self.places]
                return True, deadlockVector, iterationCount
            
            else:
                # Trường hợp Dead Marking nhưng Unreachable 
                # Ta cần thêm một "Cut Constraint" vào ILP để loại bỏ nghiệm này và tìm nghiệm khác.
                # sum(vars_is_1) - sum(vars_is_0) <= count(vars_is_1) - 1
                
                activeVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 1]
                inactiveVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 0]
                
                constraintName = f"Cut_Spurious_Sol_{iterationCount}"
                ilpProblem += (pulp.lpSum(activeVars) - pulp.lpSum(inactiveVars)) <= len(activeVars) - 1, constraintName

if __name__ == "__main__":
    import time
    import os
    from Parser import PetriNet
    from task3 import SymbolicPetriNet

    # Danh sách file cần test
    files = ['simple.pnml', 'philo_5.pnml', 'philo_6.pnml', 'philo_10.pnml', 'philo_15.pnml', 'philo_20.pnml', 'philo_25.pnml', 'task4_deadlockSpurious.pnml']

    for filename in files:
        filepath = f'../data/{filename}'
        
        # Kiểm tra file tồn tại
        if not os.path.exists(filepath):
            print(f"\n[!] Không tìm thấy file: {filename}")
            continue

        print(f"\n{'='*20} ĐANG XỬ LÝ: {filename} {'='*20}")
        
        # Bắt đầu tính giờ
        start_time = time.time()
        
        try:
            # 1. Parse
            net = PetriNet()
            net.parsePNML(filepath)
            
            # 2. Xây dựng BDD
            sym_net = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),
                                       places=list(net.places.keys()),
                                       transitions=net.transitions)
            reachable_bdd = sym_net.build_graph()
            
            # 3. Chạy thuật toán tìm Deadlock
            detector = DeadlockDetectorILP(sym_net)
            is_deadlock, vector, iters = detector.detectDeadlock(reachable_bdd)
            
            # Kết thúc tính giờ
            run_time = time.time() - start_time

            # --- IN KẾT QUẢ ---
            print(f"-> Places: {len(net.places)}")
            print(f"-> Transitions: {len(net.transitions)}")
            
            # Đếm số trạng thái (nếu thư viện pyeda hỗ trợ satisfy_count, hoặc để 'N/A' nếu lỗi)
            try:
                count = int(reachable_bdd.satisfy_count())
                print(f"-> Reachable States (BDD nodes): {count}")
            except:
                print(f"-> Reachable States: (Không đếm được)")

            print(f"-> Deadlock Found: {'CÓ (YES)' if is_deadlock else 'KHÔNG (NO)'}")
            if is_deadlock:
                print(f"   (Vector: {vector})")
                
            print(f"-> Iterations (Số vòng lặp): {iters}")
            print(f"-> Execution Time: {run_time:.4f} seconds")
            
        except Exception as e:
            print(f"LỖI KHI CHẠY FILE NÀY: {e}")
            
    print("\n" + "="*60)
    print("HOÀN TẤT KIỂM TRA TOÀN BỘ.")