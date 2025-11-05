# explicit_reachability.py
from collections import deque
from typing import Dict, List, Tuple, Set

from petri_net import PetriNet
# explicit_reachability.py – trong fire_transition hoặc trong vòng BFS


def is_enabled(net: PetriNet, marking: Dict[str, int], t_id: str) -> bool:
    """
    Kiểm tra transition t_id có enabled tại marking hiện tại hay không.
    Quy tắc:
      - Với mọi arc p -> t: M(p) >= weight
      - Nếu transition không có input (không có pre[t_id]) thì xem như luôn enabled.
    """
    input_arcs = net.pre.get(t_id, [])

    for arc in input_arcs:
        p_id = arc.source
        needed = arc.weight
        available = marking.get(p_id, 0)
        if available < needed:
            return False
    return True


def fire_transition(net: PetriNet,
                    marking: Dict[str, int],
                    t_id: str) -> Dict[str, int]:
    """
    Bắn transition t_id từ marking hiện tại, trả về marking mới.
    Giả định: t_id đã enabled.

    Quy tắc:
      - Với mỗi arc p -> t: M'(p) = M(p) - weight
      - Với mỗi arc t -> p: M'(p) = M'(p) + weight
    """
    new_marking = dict(marking)  # copy

    # Tiêu thụ token ở đầu vào (input arcs)
    for arc in net.pre.get(t_id, []):
        p_id = arc.source
        new_marking[p_id] = new_marking.get(p_id, 0) - arc.weight

    # Sinh token ở đầu ra (output arcs)
    for arc in net.post.get(t_id, []):
        p_id = arc.target
        new_marking[p_id] = new_marking.get(p_id, 0) + arc.weight

    return new_marking


def compute_reachable_markings(
    net: PetriNet,
    use_bfs: bool = True
) -> Tuple[List[str], Set[Tuple[int, ...]]]:
    """
    Tính toàn bộ reachable markings từ M0 bằng BFS (mặc định) hoặc DFS.

    Trả về:
      - place_ids: danh sách place_id theo thứ tự cố định
      - reachable: tập các trạng thái (tuple) tương ứng marking, theo place_ids
        ví dụ: state = (m[p0], m[p1], m[p2], ...)
    """


    # tùy bạn: hoặc continue, hoặc raise error

    # Giữ thứ tự place cố định để mã hóa marking thành tuple
    place_ids: List[str] = list(net.places.keys())

    # Marking ban đầu
    init_marking: Dict[str, int] = net.get_initial_marking()
    init_state: Tuple[int, ...] = tuple(init_marking[p] for p in place_ids)

    visited: Set[Tuple[int, ...]] = set()
    visited.add(init_state)

    if use_bfs:
        frontier = deque([init_state])
        pop = frontier.popleft
        push = frontier.append
    else:
        # DFS: dùng stack
        frontier = [init_state]
        pop = frontier.pop
        push = frontier.append

    while frontier:
        state = pop()

        # Giải mã state -> marking dạng dict place_id -> token
        marking = {pid: state[i] for i, pid in enumerate(place_ids)}

        # Thử bắn mọi transition
        for t_id in net.transitions.keys():
            if not is_enabled(net, marking, t_id):
                continue

            new_marking = fire_transition(net, marking, t_id)
            new_state = tuple(new_marking[p] for p in place_ids)

            if new_state not in visited:
                visited.add(new_state)
                push(new_state)

    return place_ids, visited


def pretty_print_reachable(place_ids: List[str],
                           reachable: Set[Tuple[int, ...]]) -> None:
    """
    Hàm tiện ích để in ra các marking reachable cho dễ nhìn.
    """
    print(f"Total reachable markings: {len(reachable)}\n")
    for state in reachable:
        marking_str = ", ".join(
            f"{p}={tokens}" for p, tokens in zip(place_ids, state)
        )
        print(f"  [{marking_str}]")
