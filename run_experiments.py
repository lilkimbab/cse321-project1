import random
import time

from cse321_ass1 import BPlusTreeIndex, BStarTreeIndex, BTreeIndex, load_students

CSV_FILE = "data/student.csv"
OUTPUT_FILE = "experiment_results.txt"
TREES = [("B-tree", BTreeIndex), ("B*-tree", BStarTreeIndex), ("B+-tree", BPlusTreeIndex)]

ORDERS = [3, 5, 10]
SEARCH_COUNT = 10000
DELETE_COUNT = 2000
RANGE_START = 202100000
RANGE_END = 202400000
RANGE_RUNS = 20
RANDOM_SEED = 321

SELECTIVITY_ORDER = 10
SELECTIVITY_LEVELS = [("1%", 0.01), ("10%", 0.10), ("50%", 0.50)]

def print_section(lines, title, header, rows):
    block = ["", title, ",".join(header)]
    block.extend(",".join(str(x) for x in row) for row in rows)
    for line in block:
        print(line)
        lines.append(line)


def range_stats(tree, records, start_key=RANGE_START, end_key=RANGE_END):
    total_time = 0.0
    for _ in range(RANGE_RUNS):
        start = time.perf_counter()
        rids = tree.range_query(start_key, end_key)
        gpa_sum = 0.0
        height_sum = 0.0
        male_count = 0
        for rid in rids:
            row = records[rid]
            if row["Gender"] == "Male":
                male_count += 1
                gpa_sum += row["GPA"]
                height_sum += row["Height"]
        avg_gpa = gpa_sum / male_count if male_count else 0.0
        avg_height = height_sum / male_count if male_count else 0.0
        total_time += time.perf_counter() - start
        rid_count = len(rids)
    return total_time / RANGE_RUNS, avg_gpa, avg_height, rid_count


def run_required(records, lines):
    rng = random.Random(RANDOM_SEED)
    all_rids = list(range(len(records)))
    query_keys = [records[rid]["Student ID"] for rid in rng.sample(all_rids, min(SEARCH_COUNT, len(records)))]
    del_keys = [records[rid]["Student ID"] for rid in rng.sample(all_rids, min(DELETE_COUNT, len(records)))]
    ins_rows, search_rows, range_rows, del_rows = [], [], [], []
    for order in ORDERS:
        for tree_name, tree_cls in TREES:
            tree = tree_cls(order)
            start = time.perf_counter()
            for rid in all_rids:
                tree.insert(records[rid]["Student ID"], rid)
            insert_time = time.perf_counter() - start
            ins_rows.append([tree_name, order, len(records), f"{insert_time:.6f}", f"{tree.utilization():.6f}", tree.split_count])
            
            start = time.perf_counter()
            for key in query_keys:
                tree.search(key)
            search_mean = (time.perf_counter() - start) / len(query_keys)
            search_rows.append([tree_name, order, len(query_keys), f"{search_mean:.9f}"])

            t, gpa, height, _ = range_stats(tree, records)
            range_rows.append([tree_name, order, RANGE_START, RANGE_END, f"{gpa:.6f}", f"{height:.6f}", f"{t:.9f}"])

            start = time.perf_counter()
            for key in del_keys:
                tree.delete(key)
            del_rows.append([tree_name, order, len(del_keys), f"{time.perf_counter() - start:.6f}", tree.validate()])

    print_section(lines, "Insertion & Parameter Tuning", ["tree", "order", "records", "time_sec", "node_utilization", "splits"], ins_rows)
    print_section(lines, "Point Search", ["tree", "order", "queries", "mean_time_sec"], search_rows)
    print_section(lines, "Range Query", ["tree", "order", "start_key", "end_key", "avg_male_gpa", "avg_male_height", "mean_time_sec"], range_rows)
    print_section(lines, "Deletion & Structural Integrity", ["tree", "order", "deleted_records", "time_sec", "structure_valid"], del_rows)


def build_tree(tree_cls, order, records, all_rids):
    tree = tree_cls(order)
    for rid in all_rids:
        tree.insert(records[rid]["Student ID"], rid)
    return tree


def make_middle_range(sorted_keys, fraction):
    count = max(1, int(len(sorted_keys) * fraction))
    start_idx = (len(sorted_keys) - count) // 2
    end_idx = start_idx + count - 1
    return sorted_keys[start_idx], sorted_keys[end_idx]


def run_additional_experiment(records, lines):
    all_rids = list(range(len(records)))
    sorted_keys = sorted(row["Student ID"] for row in records)
    built_trees = []
    for tree_name, tree_cls in TREES:
        tree = build_tree(tree_cls, SELECTIVITY_ORDER, records, all_rids)
        built_trees.append((tree_name, tree))
    rows = []
    for selectivity_label, fraction in SELECTIVITY_LEVELS:
        start_key, end_key = make_middle_range(sorted_keys, fraction)
        times = {}
        counts = []
        for tree_name, tree in built_trees:
            t, _, _, rid_count = range_stats(tree, records, start_key, end_key)
            times[tree_name] = t
            counts.append(rid_count)
        rows.append([selectivity_label, SELECTIVITY_ORDER, start_key, end_key, counts[0], f"{times['B-tree']:.9f}", f"{times['B*-tree']:.9f}", f"{times['B+-tree']:.9f}",])
    print_section(lines, "Additional Experiments - Range Selectivity Sweep", ["selectivity", "order", "start_key", "end_key", "matched_rids", "btree_time_sec", "bstar_time_sec", "bplus_time_sec"], rows)


def main():
    lines = []
    records = load_students(CSV_FILE)
    run_required(records, lines)
    run_additional_experiment(records, lines)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
