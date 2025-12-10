from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE
import pulp 

class DeadlockDetectorILP:
    # Khởi tạo Deadlock Detector với symbolicNet đã được parsed từ file PNML
    def __init__(self, symbolicNet):
        self.net = symbolicNet
        self.places = self.net.places
        self.transitions = self.net.transitions

    # Tìm deadlock bằng cách kết hợp ILP và BDD.
    def detectDeadlock(self, reachableMarkingsBDD): 
        
        # [CHANGE 1]: Quay lại LpMinimize hoặc không set gì cả (mặc định) để solver tìm nghiệm đầu tiên thấy.
        # Điều này giúp tránh việc lao đầu vào tìm các nghiệm "nhiều token" nhưng unreachable.
        ilpProblem = pulp.LpProblem("Deadlock_Detector", pulp.LpMaximize)
        
        # Tạo biến ILP: placeVars[p] = 1 nếu place p có token, ngược lại = 0
        placeVars = {p: pulp.LpVariable(f"x_{p}", cat='Binary') for p in self.places}

        # Transition t bị disable nếu: Tổng token ở input places < Số lượng input places
        for transitionName, transitionObj in self.transitions.items():
            inputPlaces = transitionObj.inputPlaces
            
            # [KEEP LOGIC FIX]: Giữ lại logic này để đảm bảo đúng đắn.
            # Nếu transition không có input, nó LUÔN enable -> Không bao giờ có Deadlock.
            if not inputPlaces:
                ilpProblem += 1 <= 0, f"Always_Enabled_{transitionName}"
                continue
            
            # sum(x[p]) <= len(inputs) - 1
            inputPlaceVars = [placeVars[p] for p in inputPlaces]
            ilpProblem += pulp.lpSum(inputPlaceVars) <= len(inputPlaces) - 1, f"Disable_{transitionName}"

        # Tìm ứng viên từ ILP -> Kiểm tra bằng BDD
        iterationCount = 0
        while True:
            iterationCount += 1
            # Giải ILP
            solveStatus = ilpProblem.solve(pulp.PULP_CBC_CMD(msg=0))
            
            # Nếu không tìm thấy nghiệm ILP -> Hệ thống Live
            if solveStatus != pulp.LpStatusOptimal:
                print("The system is Live! No Deadlock Found.")
                return False, None, iterationCount
            
            # Trích xuất candidateMarking
            candidateMarkingMap = {p: int(pulp.value(placeVars[p]) or 0) for p in self.places}
            
            # Kiểm tra xem candidateMarking có thuộc tập Reachable không
            candidateBDDExpr = BDDONE
            for pName, val in candidateMarkingMap.items():
                if pName in self.net.place_mappings:
                    BDDVarIndex = self.net.place_mappings[pName]
                    if val == 1:
                        candidateBDDExpr &= self.net.X[BDDVarIndex]
                    else:
                        candidateBDDExpr &= ~self.net.X[BDDVarIndex]
            
            # Giao BDD: Reachable & Candidate
            if not (reachableMarkingsBDD & candidateBDDExpr).is_zero():
                # Tìm thấy Deadlock thật sự
                deadlockVector = [candidateMarkingMap[p] for p in self.places]
                return True, deadlockVector, iterationCount
            
            else:
                # Dead Marking nhưng Unreachable -> Thêm Cut Constraint
                activeVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 1]
                inactiveVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 0]
                
                constraintName = f"Cut_Spurious_Sol_{iterationCount}"
                ilpProblem += (pulp.lpSum(activeVars) - pulp.lpSum(inactiveVars)) <= len(activeVars) - 1, constraintName

if __name__ == "__main__":
    import time
    import os
    from Task1_Parser import PetriNet
    from Task3_Symbolic import SymbolicPetriNet

    # Danh sách file cần test
    files = ['Test1.pnml', 'Test2.pnml', 'Test_Spurious.pnml']

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}'

        print(f"\n{'='*20} {filename} {'='*20}")
        
        start_time = time.time()
        
        try:
            # 1. Parse
            net = PetriNet()
            if not os.path.exists(filepath):
                print(f"Lỗi: Không tìm thấy file {filepath}")
                continue
            net.parsePNML(filepath)
            
            # 2. Xây dựng BDD
            sym_net = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),
                                       places=list(net.places.keys()),
                                       transitions=net.transitions)
            reachable_bdd = sym_net.build_graph()
            
            # 3. Chạy thuật toán tìm Deadlock
            detector = DeadlockDetectorILP(sym_net)
            is_deadlock, vector, iters = detector.detectDeadlock(reachable_bdd)
            
            run_time = time.time() - start_time

            # --- IN KẾT QUẢ ---
            print(f"-> Places: {len(net.places)}")
            print(f"-> Transitions: {len(net.transitions)}")
            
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
            import traceback
            traceback.print_exc()
            
    print("\n" + "="*60)