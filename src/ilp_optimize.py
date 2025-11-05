# ilp_optimize.py
import time
from typing import Dict, List, Optional, Tuple


def optimize_over_reachable(net_places: List[str],
                            reachable: List[Dict[str, int]],
                            c: Dict[str, int]) -> Optional[Tuple[Dict[str, int], float, float]]:
    """
    Cho hàm mục tiêu maximize sum(c[p] * M[p]) với M ∈ reachable.
    Thực hiện bằng cách duyệt hết reachable (đủ tốt vì mô hình nhỏ).
    
    Trả về:
      - best_M: marking tối ưu (dict place -> 0/1)
      - best_val: giá trị mục tiêu c^T M
      - elapsed: thời gian chạy (giây)
    """
    start_time = time.time()

    best_val = None
    best_M = None

    for M in reachable:
        val = sum(c[p] * M[p] for p in net_places)
        if (best_val is None) or (val > best_val):
            best_val = val
            best_M = M

    elapsed = time.time() - start_time

    if best_M is None:
        print("[OPT] No feasible marking found.")
        print(f"[OPT] Time: {elapsed:.6f} s")
        return None

    print(f"[OPT] Optimal reachable marking = {best_M}, value = {best_val}")
    print(f"[OPT] Time: {elapsed:.6f} s")
    return best_M, best_val, elapsed
