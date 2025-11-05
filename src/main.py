# main.py
import os
import time
import tracemalloc



from pnml_parser import parse_pnml, PNMLParsingError
from explicit_reachability import compute_reachable_markings, pretty_print_reachable
from bdd_reachability import compute_reachable_bdd, enumerate_markings_from_bdd, pretty_print_bdd_reachable
from ilp_deadlock import find_deadlock_ilp
from ilp_optimize import optimize_over_reachable
# Đường dẫn tới file PNML
# path = os.path.join(os.path.dirname(__file__), "../examples/sample_simple_1safe_net.pnml")
# path = os.path.join(os.path.dirname(__file__), "../examples/simple_sync.pnml")
path = os.path.join(os.path.dirname(__file__), "../examples/text1.pnml")

def main():
    try:
        net = parse_pnml(path)
    except PNMLParsingError as e:
        print(f"Error while parsing PNML: {e}")
        return  

    print("=== BASIC NET INFO (Task 1) ===")
    print("Places:")
    for p in net.places.values():
        print(f"  {p.id} (name={p.name}, M0={p.initial_marking})")

    print("\nTransitions:")
    for t in net.transitions.values():
        print(f"  {t.id} (name={t.name})")

    print("\nArcs:")
    for a in net.arcs:
        print(f"  {a.id}: {a.source} -> {a.target}, w={a.weight}")

    print("\nInitial marking vector:")
    print(net.get_initial_marking())

    # ===== Task 2: Explicit Reachability =====
    print("\n=== EXPLICIT REACHABILITY (Task 2) ===")
    t0 = time.time()
    place_ids_exp, reachable_exp = compute_reachable_markings(net, use_bfs=True)
    t1 = time.time()
    pretty_print_reachable(place_ids_exp, reachable_exp)
    print(f"[Explicit] Time: {t1 - t0:.6f} s\n")

    # ===== Task 3: BDD-based Reachability =====
    print("=== BDD-BASED REACHABILITY (Task 3) ===")
    t2 = time.time()
    place_ids_bdd, x_vars, S_bdd = compute_reachable_bdd(net)
    markings_bdd = enumerate_markings_from_bdd(place_ids_bdd, x_vars, S_bdd)
    t3 = time.time()
    pretty_print_bdd_reachable(place_ids_bdd, markings_bdd)
    print(f"[BDD] Time: {t3 - t2:.6f} s\n")

    # So sánh số lượng marking (để chắc 2 kết quả trùng nhau)
    print("=== COMPARISON ===")
    print(f"Explicit count = {len(reachable_exp)}")
    print(f"BDD count      = {len(markings_bdd)}")

        # Explicit memory
    tracemalloc.start()
    _, reachable_exp = compute_reachable_markings(net)
    exp_mem = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()

    # BDD memory
    tracemalloc.start()
    _, _, S_bdd = compute_reachable_bdd(net)
    bdd_mem = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()

    print(f"[Explicit] Memory peak: {exp_mem:.1f} KB")
    print(f"[BDD] Memory peak: {bdd_mem:.1f} KB")

    # Sau khi đã có reachable_exp (từ Task 2)
    reachable_list = []
    for s in reachable_exp:
        M = {pid: s[i] for i, pid in enumerate(place_ids_exp)}
        reachable_list.append(M)

    # ===== Task 4: Deadlock detection =====
    print("\n=== ILP + BDD DEADLOCK DETECTION (Task 4) ===")
    deadlock = find_deadlock_ilp(net, reachable_list)
    if deadlock:
        print(f"Deadlock marking found: {deadlock}")
    else:
        print("No deadlock found.")

    # ===== Task 5: Optimization =====
    print("\n=== OPTIMIZATION OVER REACHABLE MARKINGS (Task 5) ===")
    # ví dụ chọn trọng số ngẫu nhiên (có thể thay tùy đề)
    c = {p: i + 1 for i, p in enumerate(place_ids_exp)}  # c[p1]=1, c[p2]=2, ...
    result = optimize_over_reachable(place_ids_exp, reachable_list, c)
    if result:
        M_opt, val, t_opt = result
        print(f"Optimal marking: {M_opt}, Objective value = {val}")

if __name__ == "__main__":
    main()
