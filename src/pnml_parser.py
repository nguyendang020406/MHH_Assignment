# pnml_parser.py
import xml.etree.ElementTree as ET
from typing import Optional

from petri_net import PetriNet, Place, Transition, Arc


class PNMLParsingError(Exception):
    """Custom exception cho lỗi parse PNML."""
    pass


def _get_child_text(elem: ET.Element, local_tag: str) -> Optional[str]:
    """
    Lấy nội dung <text> bên trong con có tên local_tag,
    ví dụ: <name><text>...</text></name>
    Xử lý luôn trường hợp có namespace (tag kiểu '{ns}name').
    """
    child = None
    for c in elem:
        if c.tag.endswith(local_tag):
            child = c
            break
    if child is None:
        return None

    text_elem = None
    for c in child:
        if c.tag.endswith("text"):
            text_elem = c
            break

    if text_elem is None or text_elem.text is None:
        return None
    return text_elem.text.strip()


def parse_pnml(file_path: str) -> PetriNet:
    """
    Đọc file PNML và trả về đối tượng PetriNet.

    Giả định theo đề:
    - Mô hình đã 1-safe sẵn, KHÔNG kiểm tra 1-safe.
    - Chỉ cần parse đúng place, transition, arc, initial marking.
    - Trọng số arc (nếu có) trong <inscription><text>...</text>, mặc định = 1.
    """
    try:
        tree = ET.parse(file_path)
    except Exception as e:
        raise PNMLParsingError(f"Cannot parse PNML file '{file_path}': {e}")

    root = tree.getroot()

    # Tìm <net> (dùng endswith để không bị dính namespace)
    net_elem = None
    for child in root.iter():
        if child.tag.endswith("net"):
            net_elem = child
            break

    if net_elem is None:
        raise PNMLParsingError("No <net> element found in PNML file.")

    pn = PetriNet()

    # 1. Parse places
    for place_elem in net_elem.iter():
        if not place_elem.tag.endswith("place"):
            continue

        pid = place_elem.get("id")
        if pid is None:
            raise PNMLParsingError("Found <place> without id attribute.")

        name = _get_child_text(place_elem, "name")

        init_mark_str = _get_child_text(place_elem, "initialMarking")
        if init_mark_str is None:
            initial_marking = 0
        else:
            try:
                # không hạn chế 0/1, theo đề không cần check 1-safe
                initial_marking = int(init_mark_str)
            except ValueError:
                raise PNMLParsingError(
                    f"Invalid initial marking '{init_mark_str}' for place {pid}"
                )

        place = Place(id=pid, name=name, initial_marking=initial_marking)
        pn.add_place(place)

    # 2. Parse transitions
    for trans_elem in net_elem.iter():
        if not trans_elem.tag.endswith("transition"):
            continue

        tid = trans_elem.get("id")
        if tid is None:
            raise PNMLParsingError("Found <transition> without id attribute.")

        name = _get_child_text(trans_elem, "name")
        trans = Transition(id=tid, name=name)
        pn.add_transition(trans)

    # 3. Parse arcs
    for arc_elem in net_elem.iter():
        if not arc_elem.tag.endswith("arc"):
            continue

        aid = arc_elem.get("id")
        if aid is None:
            raise PNMLParsingError("Found <arc> without id attribute.")

        src = arc_elem.get("source")
        tgt = arc_elem.get("target")
        if src is None or tgt is None:
            raise PNMLParsingError(f"Arc {aid} missing source or target.")

        weight_str = _get_child_text(arc_elem, "inscription")
        if weight_str is None:
            weight = 1
        else:
            try:
                weight = int(weight_str)
            except ValueError:
                raise PNMLParsingError(
                    f"Invalid weight '{weight_str}' for arc {aid}"
                )

        arc = Arc(id=aid, source=src, target=tgt, weight=weight)
        pn.add_arc(arc)

    # 4. Kiểm tra consistency (node tồn tại, đúng loại)
    try:
        pn.verify_consistency()
    except ValueError as e:
        raise PNMLParsingError(str(e))

    return pn
