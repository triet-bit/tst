from src.Parser import PetriNet
from src.Explicit import ReachabilityProbing

# res = []
# def dfs(i,init_state,transitions): 
#     if list(init_state.values()) in res:
#         return True
#     if  i > 2**len(init_state): 
#         return True
#     res.append(list(init_state.values()))
#     # finding next transition
#     for transition in transitions: 
#         print("1.", transition)
#         if not all(init_state[p] == 1 for p in transitions[transition].inputPlaces):
#             continue  
#         if len(transitions[transition].inputPlaces) !=0: # transition co input
#             next_state = init_state.copy()
#             for inputplace in transitions[transition].inputPlaces: 
#                 if next_state[inputplace] == 1: 
#                     next_state[inputplace] = 0
#             for outputplace in transitions[transition].outputPlaces: 
#                     next_state[outputplace] = min(1,next_state[outputplace]+1)
#             dfs(i+1,next_state,transitions)
#     return False
    
if __name__ == "__main__":
    net = PetriNet()
    try:
        if net.parsePNML('data/mutex2.pnml'):
            print("\n--- Task 1: Biểu Diễn Petri Net Nội Bộ ---")
            net.printPetriNet()
            print("\nInitial Marking Vector (theo ID Place được sắp xếp):")
            print(net.getInitialMarkingVector())


            print("\n--- Task 2: Tính Toán Trạng Thái Có Thể Đạt Được ---")
            # Chạy thuật toán BFS
            reachable_markings = net.get_explicit_reachable_markings()
            
            # In ra các trạng thái
            sorted_place_ids = sorted(net.places.keys())
            print(f"Danh sách các trạng thái (marking vector) theo thứ tự các Place trong vector: {sorted_place_ids}:")
            
            # Sắp xếp kết quả để dễ đọc
            for marking in sorted(list(reachable_markings)):
                print(f"{marking}")

        
    except FileNotFoundError:
        print("Lỗi: Không tìm thấy tệp 'test.pnml'. Vui lòng kiểm tra lại đường dẫn.")
    except Exception as e:
        print(f"Lỗi xảy ra trong quá trình phân tích PNML: {e}")