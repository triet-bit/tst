from dataclasses import dataclass, field
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

@dataclass
class Place:  
    id: str
    name: str = ""
    initialMarking: int = 0
    inputTransitions: List[str] = field(default_factory=list)
    outputTransitions: List[str] = field(default_factory=list)
    weight: int = 0 

@dataclass
class Transition:
    id: str
    name: str = ""
    inputPlaces: List[str] = field(default_factory=list)
    outputPlaces: List[str] = field(default_factory=list)

@dataclass
class Arc:
    id: str
    source: str
    target: str

@dataclass
class PetriNet:
    places: Dict[str, Place] = field(default_factory=dict)
    transitions: Dict[str, Transition] = field(default_factory=dict)
    arcs: List[Arc] = field(default_factory=list)
    place_mappings: Dict[str, int] = field(default_factory=dict) # Thêm mapping index

    # Hàm tiện ích để bỏ qua namespace trong XML (VD: {http://...}place -> place)
    def _strip_ns(self, tag):
        return tag.split('}', 1)[1] if '}' in tag else tag

    def parsePNML(self, filePath):
        try:
            tree = ET.parse(filePath)
            root = tree.getroot()
        except Exception as e:
            print(f"Lỗi đọc file: {e}")
            return False

        # Tìm thẻ 'net' bất kể namespace
        net = None
        for el in root.iter():
            if self._strip_ns(el.tag) == 'net':
                net = el
                break
        
        if net is None:
            # Fallback cho trường hợp simple.pnml cấu trúc lạ
            net = root 

        # Dùng .iter() để quét toàn bộ cây con, tìm trong cả <page>
        # 1. Parse Places
        for el in net.iter():
            tag = self._strip_ns(el.tag)
            if tag == 'place':
                p_id = el.get('id')
                
                # Lấy tên
                name = ""
                name_tag = el.find(".//text") # Tìm text con bất kể độ sâu
                if name_tag is not None and name_tag.text:
                    name = name_tag.text.strip()
                else:
                    name = p_id

                # Lấy Initial Marking
                init_m = 0
                init_tag = None
                # Tìm thẻ initialMarking (có thể có namespace)
                for child in el.iter():
                    if self._strip_ns(child.tag) == 'initialMarking':
                        init_tag = child
                        break
                
                if init_tag:
                    text_tag = init_tag.find(".//text") # namespace-agnostic search
                    if text_tag is None: # Thử tìm trực tiếp
                        for sub in init_tag.iter():
                            if self._strip_ns(sub.tag) == 'text':
                                text_tag = sub
                                break
                    
                    if text_tag is not None and text_tag.text:
                        try:
                            init_m = int(text_tag.text.strip())
                        except: pass
                
                # Trọng số (cho bài tối ưu)
                weight = 0
                if 'weight' in el.attrib:
                    weight = int(el.attrib['weight'])

                self.places[p_id] = Place(id=p_id, name=name, initialMarking=init_m, weight=weight)

        # 2. Parse Transitions
        for el in net.iter():
            tag = self._strip_ns(el.tag)
            if tag == 'transition':
                t_id = el.get('id')
                name = t_id
                # Lấy tên hiển thị nếu có
                for child in el.iter():
                     if self._strip_ns(child.tag) == 'name':
                         for sub in child.iter():
                             if self._strip_ns(sub.tag) == 'text':
                                 if sub.text: name = sub.text.strip()
                
                self.transitions[t_id] = Transition(id=t_id, name=name)

        # 3. Parse Arcs
        for el in net.iter():
            tag = self._strip_ns(el.tag)
            if tag == 'arc':
                a_id = el.get('id')
                src = el.get('source')
                tgt = el.get('target')
                
                self.arcs.append(Arc(a_id, src, tgt))

                # Liên kết Place <-> Transition
                if src in self.places and tgt in self.transitions:
                    self.places[src].outputTransitions.append(tgt)
                    self.transitions[tgt].inputPlaces.append(src)
                elif src in self.transitions and tgt in self.places:
                    self.transitions[src].outputPlaces.append(tgt)
                    self.places[tgt].inputTransitions.append(src)

        # Tạo mapping index (quan trọng cho BDD)
        sorted_places = sorted(self.places.keys())
        self.place_mappings = {name: i for i, name in enumerate(sorted_places)}
        
        return True

    def getInitialMarkingMap(self):
        return {p.id: p.initialMarking for p in self.places.values()}