from pyeda.inter import *
from pyeda.boolalg.bdd import BDDZERO, BDDONE
import pulp 

class DeadlockDetectorILP:
    #khởi tạo Deadloc Detector với symbolicNet đã được parsed từ file PNML
    def __init__(self, symbolicNet):
        self.net = symbolicNet
        self.places = list(self.net.places.keys())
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
                return None
            
            # Trích xuất candidateMarking (Marking ứng viên) từ kết quả ILP
            candidateMarkingMap = {p: int(pulp.value(placeVars[p])) for p in self.places}
            
            # Kiểm tra xem candidateMarking có thuộc tập Reachable không
            # Tạo biểu thức BDD cho marking này
            candidateBDDExpr = BDDONE
            for pName, val in candidateMarkingMap.items():
                BDDVarIndex = self.net.place_mappings[pName]
                if val == 1:
                    candidateBDDExpr &= self.net.X[BDDVarIndex]
                else:
                    candidateBDDExpr &= ~self.net.X[BDDVarIndex]
            
            # Giao BDD: (Reachable) AND (Candidate)
            # Nếu kết quả khác Zero -> Tìm thấy Deadlock thật sự
            if not (reachableMarkingsBDD & candidateBDDExpr).is_zero():
                print(f"Result: Deadlock FOUND at iteration {iterationCount}!")
                
                # Chuyển đổi sang vector để return
                deadlockVector = [candidateMarkingMap[p] for p in self.places]
                print(f"Deadlock Marking Vector: {deadlockVector}")
                return deadlockVector
            
            else:
                # Trường hợp Dead Marking nhưng  Unreachable 
                # Ta cần thêm một "Cut Constraint" vào ILP để loại bỏ nghiệm này và tìm nghiệm khác.
                # sum(vars_is_1) - sum(vars_is_0) <= count(vars_is_1) - 1
                
                activeVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 1]
                inactiveVars = [placeVars[p] for p, v in candidateMarkingMap.items() if v == 0]
                
                constraintName = f"Cut_Spurious_Sol_{iterationCount}"
                ilpProblem += (pulp.lpSum(activeVars) - pulp.lpSum(inactiveVars)) <= len(activeVars) - 1, constraintName