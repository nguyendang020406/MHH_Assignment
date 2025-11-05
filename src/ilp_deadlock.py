# ilp_deadlock.py
import time
from typing import Dict, List, Optional
from pulp import (
    LpProblem,
    LpVariable,
    LpBinary,
    lpSum,
    LpStatusOptimal,
    PULP_CBC_CMD,
)
from petri_net import PetriNet


def find_deadlock_ilp(net: PetriNet,
                      reachable: List[Dict[str, int]]) -> Optional[Dict[str, int]]:
    """
    Dò tìm 1 dead marking trong tập reachable bằng ILP.
    Trả về marking dạng dict nếu có, None nếu không.
    In thêm thời gian chạy.
    """
    start_time = time.time()

    places = list(net.places.keys())
    trans = list(net.transitions.keys())

    solver = PULP_CBC_CMD(msg=False)  # tắt log solver

    for M in reachable:
        prob = LpProblem("DeadlockCheck")

        # Biến nhị phân cho mỗi place (0/1)
        x = {p: LpVariable(p, cat=LpBinary) for p in places}

        # Ràng buộc marking = M (đảm bảo M thuộc Reach(M0))
        for p in places:
            prob += x[p] == M[p]

        # Ràng buộc: không transition nào enabled
        for t in trans:
            pre_arcs = net.pre.get(t, [])
            if not pre_arcs:
                # Nếu transition không có input -> luôn enabled -> bỏ qua marking này
                break
            # ít nhất một input place của t phải 0 token
            prob += lpSum([1 - x[arc.source] for arc in pre_arcs]) >= 1
        else:
            # chỉ solve nếu không break (tức là mọi transition đều có input)
            prob.solve(solver)

            if prob.status == LpStatusOptimal:
                elapsed = time.time() - start_time
                print(f"[ILP] Deadlock found at marking: {M}")
                print(f"[ILP] Time: {elapsed:.6f} s")
                return M

    elapsed = time.time() - start_time
    print("[ILP] No deadlock found in reachable markings.")
    print(f"[ILP] Time: {elapsed:.6f} s")
    return None
