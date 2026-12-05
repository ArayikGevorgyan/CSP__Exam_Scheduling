# CSP Exam Scheduling

This Python project schedules university exams using Constraint Satisfaction Problems (CSP). It minimizes time slots while avoiding student conflicts and respecting room capacities.

## Algorithms

- Backtracking, MRV and Forward Checking
- Graph Coloring
- Maximum Flow for room allocation

## How to Run

Install the required libraries:

```bash
python3 -m pip install networkx matplotlib
```

Run the program:

```bash
python3 exam_scheduler.py
```

## Results

The program schedules six exams in three time slots, validates the schedule and generates visualizations in the `results` folder.
