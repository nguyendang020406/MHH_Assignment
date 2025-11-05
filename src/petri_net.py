# petri_net.py
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Place:
    id: str
    name: Optional[str] = None
    # Không kiểm tra 1-safe, chỉ lưu số token ban đầu.
    initial_marking: int = 0


@dataclass
class Transition:
    id: str
    name: Optional[str] = None


@dataclass
class Arc:
    id: str
    source: str   # id của place/transition
    target: str   # id của transition/place
    weight: int = 1


@dataclass
class PetriNet:
    places: Dict[str, Place] = field(default_factory=dict)
    transitions: Dict[str, Transition] = field(default_factory=dict)
    arcs: List[Arc] = field(default_factory=list)

    # adjacency cho các task sau (explicit, BDD, ILP)
    pre: Dict[str, List[Arc]] = field(default_factory=dict)   # t_id -> list arc p -> t
    post: Dict[str, List[Arc]] = field(default_factory=dict)  # t_id -> list arc t -> p

    def add_place(self, place: Place) -> None:
        if place.id in self.places or place.id in self.transitions:
            raise ValueError(f"Duplicate id detected for place: {place.id}")
        self.places[place.id] = place

    def add_transition(self, transition: Transition) -> None:
        if transition.id in self.transitions or transition.id in self.places:
            raise ValueError(f"Duplicate id detected for transition: {transition.id}")
        self.transitions[transition.id] = transition

    def add_arc(self, arc: Arc) -> None:
        self.arcs.append(arc)

        src_is_place = arc.source in self.places
        tgt_is_place = arc.target in self.places
        src_is_trans = arc.source in self.transitions
        tgt_is_trans = arc.target in self.transitions

        # place -> transition
        if src_is_place and tgt_is_trans:
            self.pre.setdefault(arc.target, []).append(arc)
        # transition -> place
        elif src_is_trans and tgt_is_place:
            self.post.setdefault(arc.source, []).append(arc)
        # các trường hợp còn lại sẽ bị bắt trong verify_consistency()

    def get_initial_marking(self) -> Dict[str, int]:
        """Trả về marking ban đầu: place_id -> số token."""
        return {pid: p.initial_marking for pid, p in self.places.items()}

    def verify_consistency(self) -> None:
        """
        Kiểm tra:
        - Mọi arc phải trỏ tới node tồn tại.
        - Mỗi arc nối place với transition (không được place-place hoặc trans-trans).
        """
        for arc in self.arcs:
            src_in_places = arc.source in self.places
            src_in_trans = arc.source in self.transitions
            tgt_in_places = arc.target in self.places
            tgt_in_trans = arc.target in self.transitions

            if not (src_in_places or src_in_trans):
                raise ValueError(f"Arc {arc.id} has unknown source: {arc.source}")
            if not (tgt_in_places or tgt_in_trans):
                raise ValueError(f"Arc {arc.id} has unknown target: {arc.target}")

            # Arc sai kiểu (place->place hoặc trans->trans)
            if (src_in_places and tgt_in_places) or (src_in_trans and tgt_in_trans):
                raise ValueError(
                    f"Arc {arc.id} connects same-type nodes ({arc.source} -> {arc.target})"
                )
