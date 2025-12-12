from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE
import pulp 

class DeadlockDetectorILP:
    #khởi tạo
    def __init__(self, symbolicNet):
        self.net = symbolicNet
        self.places = self.net.places
        self.transitions = self.net.transitions

    def detectDeadlock(self, reachableMarkingsBDD): 
        
        ilpProblem = pulp.LpProblem("Deadlock_Detector", pulp.LpMaximize)
        
        # Tạo placeVars[p] = 1 nếu place p có token, ngược lại = 0
        placeVars = {p: pulp.LpVariable(f"x_{p}", cat='Binary') for p in self.places}

        # Transition t bị disable nếu tổng token ở input places < số lượng input places
        for transitionName, transitionObj in self.transitions.items():
            inputPlaces = transitionObj.inputPlaces
            
            # Nếu transition không có input thì luôn enable và không có deadlock
            if not inputPlaces:
                ilpProblem += 1 <= 0, f"Always_Enabled_{transitionName}"
                continue
            
            inputPlaceVars = [placeVars[p] for p in inputPlaces]
            ilpProblem += pulp.lpSum(inputPlaceVars) <= len(inputPlaces) - 1, f"Disable_{transitionName}"

        iterationCount = 0
        while True:
            iterationCount += 1
            solveStatus = ilpProblem.solve(pulp.PULP_CBC_CMD(msg=0))
            
            # ILP vô nghiệm thì hệ thống live
            if solveStatus != pulp.LpStatusOptimal:
                print("Không có Deadlock.")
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
            
            # Giao BDD: Reachable & Candidate và tìm thấy Deadlock thật sự
            if not (reachableMarkingsBDD & candidateBDDExpr).is_zero():
                deadlockVector = [candidateMarkingMap[p] for p in self.places]
                return True, deadlockVector, iterationCount
            
            else:
                # Dead Marking nhưng Unreachable thì thêm Cut Constraint
                activeVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 1]
                inactiveVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 0]
                
                constraintName = f"Cut_Spurious_Sol_{iterationCount}"
                ilpProblem += (pulp.lpSum(activeVars) - pulp.lpSum(inactiveVars)) <= len(activeVars) - 1, constraintName

if __name__ == "__main__":
    import time
    import os
    from Task1_Parser import PetriNet
    from Task3_Symbolic import SymbolicPetriNet

    print(f"{'='*60}")
    print(f"{' TASK 4: DEADLOCK DETECTION':^60}")
    print(f"{'='*60}")

    files = ['Test1.pnml', 'Test2.pnml', 'Task4_Spurious.pnml']

    for filename in files:
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}'

        print(f"\n{'='*20} {filename} {'='*20}")
        
        start_time = time.time()
        
        try:
            net = PetriNet()
            if not os.path.exists(filepath):
                print(f"Lỗi: Không tìm thấy file {filepath}")
                continue
            net.parsePNML(filepath)
            net.verifyConsistency()
            
            sym_net = SymbolicPetriNet(init_state=net.getInitialMarkingMap(),
                                       places=list(net.places.keys()),
                                       transitions=net.transitions)
            reachable_bdd, build_iterations = sym_net.build_graph()
            
            detector = DeadlockDetectorILP(sym_net)
            is_deadlock, vector, iters = detector.detectDeadlock(reachable_bdd)
            
            run_time = time.time() - start_time

            print(f"+ Places: {len(net.places)}")
            print(f"+ Transitions: {len(net.transitions)}")
            
            try:
                count = int(reachable_bdd.satisfy_count())
                print(f"+ Số trạng thái tới được: {count}")
            except:
                print(f"+ Số trạng thái tới được: (Không đếm được)")

            print(f"+ Deadlock: {'Có' if is_deadlock else 'Không'}")
            if is_deadlock:
                print(f"   (Vector: {vector})")
                
            print(f"+ Số vòng lặp): {iters}")
            print(f"+ Thời gian thực thi: {run_time:.4f} seconds")
            
        except Exception as e:
            print(f"Có lỗi khi chạy file: {e}")
            import traceback
            traceback.print_exc()
            
    print("\n" + "="*60)