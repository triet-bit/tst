from dataclasses import dataclass, field
from typing import Dict, List, Optional

from collections import deque

import sys
import xml.etree.ElementTree as ET

# @dataclass thay thế __init__ 
@dataclass
class Place:  
    id: str
    name: str = ""
    initialMarking: int = 0
    weight: int = 0
    inputTransitions: List[str] = field(default_factory = list)
    outputTransitions: List[str] = field(default_factory = list)

@dataclass
class Transition:
    id: str
    name: str = ""
    inputPlaces: List[str] = field(default_factory = list)
    outputPlaces: List[str] = field(default_factory = list)

@dataclass
class Arc:
    id: str
    source: str
    target: str

@dataclass
class PetriNet:

    PNML_NAMESPACE_URI = "http://www.pnml.org/version-2010/grammar/pnml"

    places: Dict[str, Place] = field(default_factory = dict)
    transitions: Dict[str, Transition] = field(default_factory = dict)
    arcs: List[Arc] = field(default_factory = list)

    #tìm kiếm các thông số trong file pnml tiêu chuẩn, nó sẽ có fallback với các thẻ không có namespace
    def findWithFallback(self, element: ET.Element, tagPath: str) -> Optional[ET.Element]: 
        nsTagPathParts = tagPath.split('/')
        nsTagPathParts[0] = f'{{{self.PNML_NAMESPACE_URI}}}{nsTagPathParts[0]}'
        nsTagPath = '/'.join(nsTagPathParts)
        
        result = element.find(nsTagPath)
        
        if result is None:
            result = element.find(tagPath)
        return result

    #tìm kiếm text trong thẻ <name>/<text> 
    def getName(self, element: ET.Element) -> str:
        nameElement = self.findWithFallback(element, 'name/text') 
        
        if nameElement is not None and nameElement.text:
            return nameElement.text.strip()
        return ""
    
    #tìm kiếm giá trị initial marking trong place
    def getInitialMarking(self, placeElement: ET.Element) -> int:
        markingElement = self.findWithFallback(placeElement, 'initialMarking/text') 
        
        if markingElement is None or not markingElement.text:
            return 0
        try:
            return int(markingElement.text.strip())
        except ValueError:
            return 0
                        
    #tạo danh sách initial marking theo place
    def getInitialMarkingVector(self):
        sortedPlaceIds = sorted(self.places.keys())
        markingVector = [self.places[pID].initialMarking for pID in sortedPlaceIds]
        return markingVector
    # tạo init marking dưới dạng map
    def getInitialMarkingMap(self): 
        sortedPlaceIds = sorted(self.places.keys())
        markingMap = {pID:self.places[pID].initialMarking for pID in sortedPlaceIds}
        return markingMap 
    #hàm đọc file pnml
    def parsePNML(self, filePath):
        try:
            tree = ET.parse(filePath)
            root = tree.getroot()
        except Exception as e:
            raise Exception(f"Lỗi đọc tệp PNML: {e}")

        netElement = root.find(f'{{{self.PNML_NAMESPACE_URI}}}net')
        if netElement is None:
            netElement = root.find('net') 

        if netElement is None:
            print("Lỗi: Không tìm thấy thẻ <net> trong tệp PNML.")
            return False 
        
        self.parsePlaces(netElement)
        self.parseTransitions(netElement)
        self.parseArcs(netElement) 
        self.verifyConsistency()
        return True
    
    #dùng để tìm ra danh sách các thẻ cùng loại (place, transition, arc)
    def parseElements(self, netElement: ET.Element, tag: str) -> List[ET.Element]:
        elements = netElement.findall(f'{{{self.PNML_NAMESPACE_URI}}}{tag}')
        if not elements:
            elements = netElement.findall(tag)
        return elements

    #tạo ra các place
    def parsePlaces(self, netElement: ET.Element):
        for placeElement in self.parseElements(netElement, 'place'): 
            placeID = placeElement.get('id')
            placeName = self.getName(placeElement)
            placeInitialMarking = self.getInitialMarking(placeElement)
            
            # --- CODE MỚI: Đọc weight ---
            placeWeight = 0
            try:
                # Thử lấy attribute 'weight', mặc định là 0
                placeWeight = int(placeElement.get('weight', 0))
            except ValueError:
                placeWeight = 0
            # ---------------------------

            # Cập nhật constructor với weight
            self.places[placeID] = Place(
                id=placeID, 
                name=placeName, 
                initialMarking=placeInitialMarking, 
                weight=placeWeight # <--- THÊM weight VÀO ĐÂY
            )

    #tạo ra các transition
    def parseTransitions(self, netElement: ET.Element):
        for transitionElement in self.parseElements(netElement, 'transition'): 
            transitionId = transitionElement.get('id')
            transitionName = self.getName(transitionElement)
            self.transitions[transitionId] = Transition(transitionId, transitionName)
    
    #tạo ra các arc
    def parseArcs(self, netElement: ET.Element): 
        for arcElement in self.parseElements(netElement, 'arc'): 
            arcId = arcElement.get('id')
            arcSource = arcElement.get('source')
            arcTarget = arcElement.get('target')
            
            self.arcs.append(Arc(arcId, arcSource, arcTarget))
            
            if arcSource in self.places and arcTarget in self.transitions:
                self.places[arcSource].outputTransitions.append(arcTarget) 
                self.transitions[arcTarget].inputPlaces.append(arcSource) 
            elif arcSource in self.transitions and arcTarget in self.places:
                self.transitions[arcSource].outputPlaces.append(arcTarget) 
                self.places[arcTarget].inputTransitions.append(arcSource) 
            else:
                 print(f"Cảnh báo: Cung không hợp lệ hoặc kết nối giữa hai Place/Transition: {arcSource} -> {arcTarget}")
    
    #kiểm tra đầu vào của file
    def verifyConsistency(self):
        allGood = True
        
        for tID, transition in self.transitions.items():
            if not transition.inputPlaces: 
                print(f"Cảnh báo: Transition '{tID}' không có cung đầu vào.")
                allGood = False
            if not transition.outputPlaces: 
                print(f"Cảnh báo: Transition '{tID}' không có cung đầu ra.")
                allGood = False
                
        for pID, place in self.places.items():
            isConnected = place.inputTransitions or place.outputTransitions 
            if not isConnected and place.initialMarking == 0:
                print(f"Cảnh báo: Place '{pID}' không có kết nối và không có token ban đầu.")
                allGood = False
            
        if allGood:
            print("Kiểm tra tính nhất quán cấu trúc cơ bản: Hoàn thành.")
        else:
            print("Kiểm tra tính nhất quán cấu trúc cơ bản: Có cảnh báo/lỗi.")

    #in ra petri net 
    def printPetriNet(self):
        print(f"Petri Net Places ({len(self.places)}):" , ", ".join(self.places.keys()))
        print(f"Transitions ({len(self.transitions)}):" , ", ".join(self.transitions.keys()))
        print(f"Arc ({len(self.arcs)}):")
        for a in self.arcs:
            # Loại bỏ hiển thị weight
            print(f" {a.id}: {a.source} -> {a.target}")
        print("Initial Marking:")
        for a, b in sorted(self.places.items()):
            print(f"  {a} = {b.initialMarking}")

    def getWeightMap(self): 
        sortedPlaceIds = sorted(self.places.keys())
        # Trả về map {place_id: weight} theo thứ tự đã sort
        weightMap = {pID: self.places[pID].weight for pID in sortedPlaceIds}
        return weightMap


    # --- PHẦN MÃ MỚI CHO TASK 2 ---
    def get_explicit_reachable_markings(self):        
        sorted_place_ids = sorted(self.places.keys())
        
        # 1. Lấy trạng thái ban đầu
        initial_marking_map = self.getInitialMarkingMap()
        initial_marking_tuple = tuple(initial_marking_map[p_id] for p_id in sorted_place_ids)
        
        # 2. Khởi tạo cấu trúc dữ liệu BFS
        queue = deque([initial_marking_tuple])
        # 'visited' sẽ lưu trữ tất cả các trạng thái có thể đạt được
        visited = {initial_marking_tuple} 
        
        print(f"\nBắt đầu BFS từ trạng thái ban đầu (thứ tự places: {sorted_place_ids}):")
        print(f"{initial_marking_tuple}")

        while queue:
            current_marking_tuple = queue.popleft()
            
            # Chuyển tuple_state về dict_state (tạm thời) để kiểm tra logic
            current_marking_map = dict(zip(sorted_place_ids, current_marking_tuple))
            
            # Tìm tất cả các transition được kích hoạt (enabled)
            enabled_transitions = []
            for t_id, transition in self.transitions.items():
                is_enabled = True
                
                # Kiểm tra tất cả các input places của transition
                # (Bài toán giả định là 1-safe, nên chỉ cần kiểm tra > 0) 
                for p_id in transition.inputPlaces:
                    if current_marking_map.get(p_id, 0) == 0:
                        is_enabled = False
                        break
                
                if is_enabled:
                    enabled_transitions.append(transition)
            
            # Với mỗi transition được kích hoạt, "bắn" (fire) nó và tạo trạng thái mới
            for transition in enabled_transitions:
                # Tạo trạng thái (marking) tiếp theo
                next_marking_map = current_marking_map.copy()
                
                # Tiêu thụ token từ input places
                for p_id in transition.inputPlaces:
                    next_marking_map[p_id] -= 1
                
                # Sản xuất token ở output places
                for p_id in transition.outputPlaces:
                    next_marking_map[p_id] += 1
                    
                # Chuyển về dạng tuple để hash
                next_marking_tuple = tuple(next_marking_map[p_id] for p_id in sorted_place_ids)
                
                # Nếu đây là trạng thái mới chưa từng thấy
                if next_marking_tuple not in visited:
                    visited.add(next_marking_tuple)
                    queue.append(next_marking_tuple)
                    
        print(f"BFS hoàn tất. Tìm thấy tổng cộng {len(visited)} trạng thái có thể đạt được.")
        return visited
if __name__ == "__main__":
    import os
    import time

    # Danh sách các file cần test cho Task 1
    files = ['Test1.pnml', 'Test2.pnml', 'Test_Spurious.pnml']

    print(f"{'='*30} TASK 1: PARSER & CONSISTENCY CHECK {'='*30}")

    for filename in files:
        # Xử lý đường dẫn file (hỗ trợ cả chạy từ thư mục con hoặc thư mục gốc)
        filepath = f'../data/{filename}'
        if not os.path.exists(filepath):
             filepath = f'data/{filename}'

        print(f"\n{'='*20} {filename} {'='*20}")
        
        print(f"\n>>> Đang xử lý file: {filename}")
        start_time = time.time()

        try:
            # 1. Khởi tạo và Parse
            net = PetriNet()
            if not os.path.exists(filepath):
                print(f"   [SKIP] Không tìm thấy file: {filepath}")
                continue
            
            success = net.parsePNML(filepath)
            
            if success:
                # 2. In thông tin thống kê cơ bản
                print(f"   + Parse thành công!")
                print(f"   + Số lượng Places: {len(net.places)}")
                print(f"   + Số lượng Transitions: {len(net.transitions)}")
                print(f"   + Số lượng Arcs: {len(net.arcs)}")
                print(f"   + Initial Marking Vector: {net.getInitialMarkingVector()}")
                
                # 3. Kiểm tra tính nhất quán
                print("   + Kết quả verifyConsistency():")
                net.verifyConsistency()
                
                # 4. (Tùy chọn) In chi tiết nếu file nhỏ
                if len(net.places) < 10:
                    print("\n   --- Chi tiết mạng ---")
                    net.printPetriNet()
            
            run_time = time.time() - start_time
            print(f"   -> Thời gian thực thi: {run_time:.4f}s")

        except Exception as e:
            print(f"   [ERROR] Lỗi khi xử lý file {filename}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*80)