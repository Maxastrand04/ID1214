# Lab 3: Rule-based automotive expert system

Examine a small rule-based diagnostic program in Python, test its existing rules, extend the knowledge base with at least one new rule, and analyse how the inference process behaves.

## Run the script

From the repository root:

```bash
.venv/bin/python labs/lab3/lab3.py
```

## Tasks

1. **Understand facts and rules.** Read `lab3.py`, run it, and answer the Task 1 questions in `analysis.md`.
2. **Test the existing rules.** Test the starter motor problem (Test case A) and low fuel (Test case B) scenarios in `lab3.py`. Record each diagnosis and explain which rule fired and why in `analysis.md`.
3. **Extend the knowledge base.** Add at least one new rule to `RULES` in `lab3.py` with a descriptive name, at least two required facts, a unique diagnosis identifier, and an explanation. Do not hard-code the diagnosis in `run_expert_system()`. Add a test case that triggers it and document it in `analysis.md`.
4. **Analyse the inference process.** Run at least two sets of facts (including one that activates your new rule) and complete the Task 4 section in `analysis.md`.
5. **Submit your lab.** Upload your work in Canvas under Lab 3: Submission.

## Canvas submission checklist

Submit in Canvas under Lab 3: Submission:

- `lab3.py` (direct upload or link to your GitHub repository)
- Short description of the new rule you implemented
- Results of at least two test cases
- Brief explanation of how facts and rules produce the conclusions
- Short discussion of one limitation of the expert system
