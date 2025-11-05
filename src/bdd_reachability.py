# bdd_reachability.py
from typing import Dict, List, Tuple, Set

from pyeda.inter import bddvars
from petri_net import PetriNet


def build_bdd_variables(place_ids: List[str]):
    """
    Tạo biến BDD:
      - x[i]  : trạng thái hiện tại của place_ids[i]
      - xp[i] : trạng thái tiếp theo của place_ids[i]
    """
    n = len(place_ids)
    x = bddvars("x", n)
    xp = bddvars("xp", n)
    return x, xp


def build_initial_bdd(net: PetriNet, place_ids: List[str], x):
    """
    Xây dựng BDD I(x) cho marking ban đầu M0.

    I(x) = ∧_i (x_i nếu M0[p_i]=1, ngược lại ~x_i)
    """
    M0: Dict[str, int] = net.get_initial_marking()
    I = None
    for i, pid in enumerate(place_ids):
        val = M0.get(pid, 0)
        lit = x[i] if val > 0 else ~x[i]
        I = lit if I is None else I & lit
    return I


def build_transition_relation(net: PetriNet, place_ids: List[str], x, xp):
    """
    Xây dựng BDD R(x, xp) = ∨_t R_t(x, xp) cho toàn bộ transitions.
    Giả định 1-safe, nhưng KHÔNG kiểm tra 1-safe (đúng theo yêu cầu đề).
    """
    # map place_id -> index
    idx_of: Dict[str, int] = {pid: i for i, pid in enumerate(place_ids)}

    R = None

    for t_id in net.transitions.keys():
        # tập place đầu vào và đầu ra của t
        pre_places = set()
        for arc in net.pre.get(t_id, []):
            pre_places.add(arc.source)

        post_places = set()
        for arc in net.post.get(t_id, []):
            post_places.add(arc.target)

        shared = pre_places & post_places
        pre_only = pre_places - shared
        post_only = post_places - shared

        # Bắt đầu xây dựng R_t
        Rt = None

        # 1. Điều kiện enabled: mọi p ∈ pre_places phải có token (x[p] = 1)
        for p in pre_places:
            i = idx_of[p]
            lit = x[i]
            Rt = lit if Rt is None else Rt & lit

        if Rt is None:
            # transition không có input place -> luôn enabled
            Rt = x[0].one  # BDD constant 1

        # 2. Ràng buộc trạng thái next (xp) dựa trên semantics firing

        # 2.1 pre_only: token bị tiêu thụ, xp = 0
        for p in pre_only:
            i = idx_of[p]
            Rt &= ~xp[i]

        # 2.2 post_only: place chỉ là output, xp = 1
        for p in post_only:
            i = idx_of[p]
            Rt &= xp[i]

        # 2.3 shared: p vừa là input vừa là output, token giữ nguyên, x=1, xp=1
        for p in shared:
            i = idx_of[p]
            Rt &= x[i] & xp[i]

        # 2.4 Các place không liên quan: xp = x (giữ nguyên)
        for p, i in idx_of.items():
            if p in pre_places or p in post_places:
                continue
            # xp[i] <-> x[i]  ≡ (x & xp) ∨ (~x & ~xp)
            Rt &= ((x[i] & xp[i]) | (~x[i] & ~xp[i]))

        # Gom vào R tổng
        if R is None:
            R = Rt
        else:
            R |= Rt

    # Nếu không có transition nào (lạ nhưng cứ xử lý)
    if R is None:
        R = x[0].zero  # BDD constant 0

    return R


def compute_reachable_bdd(net: PetriNet):
    """
    Tính reachability set bằng symbolic BDD-fixpoint.

    Trả về:
      - place_ids: danh sách place theo thứ tự cố định
      - x: biến BDD cho trạng thái hiện tại
      - S: BDD biểu diễn tập tất cả reachable markings (S(x)).
    """
    # Cố định thứ tự place để mapping x[i] <-> place_ids[i]
    place_ids: List[str] = list(net.places.keys())

    # Tạo biến BDD
    x, xp = build_bdd_variables(place_ids)

    # Initial set I(x)
    I = build_initial_bdd(net, place_ids, x)

    # Transition relation R(x, xp)
    R = build_transition_relation(net, place_ids, x, xp)

    # Fixed-point iteration:
    # S = I
    # lặp: S_next = S ∨ Post(S)
    # với Post(S)(xp) = ∃x ( S(x) ∧ R(x, xp) )
    S = I

    # tập biến x để loại bỏ khi existential
    X_vars = set(x)

    while True:
        # S(x) ∧ R(x, xp)
        SR = S & R

        # Existential quantification: ∃x SR(x, xp) => hàm theo xp
        Post_xp = SR.smoothing(X_vars)   # loại bỏ x, còn xp

        # Đổi xp -> x để gom vào S
        # mapping xp[i] -> x[i]
        subst_map = {xp[i]: x[i] for i in range(len(x))}
        Post_x = Post_xp.compose(subst_map)

        S_next = S | Post_x

        if S_next.equivalent(S):
            break
        S = S_next

    return place_ids, x, S


def enumerate_markings_from_bdd(place_ids: List[str], x, S) -> Set[Tuple[int, ...]]:
    """
    Duyệt tất cả nghiệm của BDD S(x) để lấy ra các marking reachable.
    Trả về set các tuple (m[p0], m[p1], ...)
    """
    markings: Set[Tuple[int, ...]] = set()

    for point in S.satisfy_all():
        # point là dict: { variable: 0/1 } nhưng có thể thiếu 1 số biến
        # nên dùng get(var, 0) để tránh KeyError
        state = tuple(int(point.get(var, 0)) for var in x)
        markings.add(state)

    return markings



def pretty_print_bdd_reachable(place_ids: List[str], markings: Set[Tuple[int, ...]]):
    print(f"[BDD] Total reachable markings: {len(markings)}")
    for state in markings:
        s = ", ".join(f"{p}={v}" for p, v in zip(place_ids, state))
        print(f"  [{s}]")
