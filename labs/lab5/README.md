# Lab 5: Iris decision tree classifier

Train and evaluate a Scikit-learn decision tree on the Iris dataset, then compare how tree depth affects test performance.

## Run the script

From the repository root:

```bash
.venv/bin/python labs/lab5/iris_classifier.py
```

## Tasks

1. **Load and inspect the data.** Load `load_iris()`, store features in `X` and labels in `y`, and print the number of samples, number of features, and species names.
2. **Split the data.** Use `train_test_split()` with `test_size=0.2`, `random_state=42`, and `stratify=y`. Print the sample count for each set.
3. **Train a decision tree.** Fit `DecisionTreeClassifier()` with default settings on the training set, predict on the test set, and print predicted vs actual classes.
4. **Evaluate the model.** Compute and print test accuracy with `accuracy_score()` and macro F1-score with `f1_score(..., average="macro")`. Answer the Task 4 questions in `analysis.md`.
5. **Investigate model complexity.** Train two more trees on the same split with `max_depth=1` and `max_depth=3`. Fill in the results table and answer the Task 5 questions in `analysis.md`.

## Canvas submission checklist

Submit in Canvas under Lab 5: submission:

- `iris_classifier.py`
- Results table showing test accuracy and macro F1-score for all three classifiers
- Short answers to the Task 4 and Task 5 questions from `analysis.md`
