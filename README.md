# CSE321 Project 1

## Environment

- Language: Python
- Tested version: Python 3.12.3
- Dependencies: none

No compilation or package installation is required.

## Files

- `cse321_ass1.py`: B-tree, B*-tree, and B+-tree implementations
- `run_experiments.py`: experiment runner
- `data/student.csv`: input dataset
- `experiment_results.txt`: generated experiment output

## How to Run

Run the following commands from the repository root:

```bash
python3 --version
python3 run_experiments.py
```

`run_experiments.py` runs all required experiments:

- Insertion and parameter tuning for orders 3, 5, and 10
- Point search with 10,000 random existing keys
- Range query for student IDs from `202100000` to `202400000`
- Deletion of 2,000 random existing keys with structural validation

It also runs one additional experiment:

- Range selectivity sweep at order 10 using 1%, 10%, and 50% middle key ranges

The program prints the results to the terminal and writes the same results to:

```text
experiment_results.txt
```

## Dataset Assumption

The dataset must be located at:

```text
data/student.csv
```

The program uses `Student ID` as the index key and the row position in the CSV
file as the RID.
