from dataclasses import dataclass, field
from typing import Dict, List
import sys
import xml.etree.ElementTree as ET

@dataclass
class Place: 
    id: str
    name: str = ""
    initialMarking: int = 0

@dataclass
class Transition:
    id: str
    name: str = ""

@dataclass
class Arc:
    id: str
    source: str
    target: str

@dataclass
class PetriNet:
    places: Dict[str, Place] = field(default_factory = dict)
    transitions: Dict[str, Transition] = field(default_factory = dict)
    arcs: List[Arc] = field(default_factory=dict)

    def printPetriNet(self):
        print("PetriNet: ({len}")