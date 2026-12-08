from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

# TODO 1: Load and inspect the Iris dataset
# Store input features in X and target labels in y.
# Print the number of samples, number of features, and the three flower species names.
iris = load_iris()
X = iris.data
y = iris.target

print(f"Sample size: {len(X)}, Features: {len(X[0])}")

print("\n\nFlowers:")
names = iris.target_names

for flower in names:
    print(f"- {flower}")

# TODO 2: Split the data into training and test sets
# Use test_size=0.2, random_state=42, and stratify=y.
# Print the number of samples in each set.
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=42, train_size=0.8, stratify=y)
print(f"\n\nTraining sample size: {len(X_train)}, Test sample size: {len(X_test)}")


# TODO 3: Create and train the default decision tree
# Use DecisionTreeClassifier() and fit() on the training data.

tree = DecisionTreeClassifier()

tree.fit(X_train, y_train, sample_weight=None, check_input=True)

# TODO 4: Predict the test labels
# Use predict() and print the predicted and actual classes for the test samples.

y_pred = tree.predict(X_test, check_input=True)

# TODO 5: Evaluate the model
# Calculate and print accuracy and macro F1-score using accuracy_score() and f1_score(..., average="macro").

print("\n")
for i, prediction in enumerate(y_pred):
    print(f"y_test = {y_test[i]}, y_pred = {prediction}")


ac = accuracy_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred, average="macro")

print(f"\n\nAccuracy score = {ac}, F1 score = {f1}")
# TODO 6: Investigate model complexity
# Repeat the experiment with max_depth=1 and max_depth=3 on the same train/test split.
# Calculate and compare accuracy and macro F1-score for all three models.

depth_1_tree = DecisionTreeClassifier(max_depth=1)
depth_3_tree = DecisionTreeClassifier(max_depth=3)


depth_1_tree.fit(X_train, y_train, sample_weight=None, check_input=True)
depth_3_tree.fit(X_train, y_train, sample_weight=None, check_input=True)

y_pred_1 = depth_1_tree.predict(X_test)
y_pred_3 = depth_3_tree.predict(X_test)

ac_1 = accuracy_score(y_test, y_pred_1)
ac_3 = accuracy_score(y_test, y_pred_3)

f1_1 = f1_score(y_test, y_pred_1, average="macro")
f1_3 = f1_score(y_test, y_pred_3, average="macro")

print(f"\n\nDepth = 1: Accuracy score = {ac_1}, F1 score = {f1_1}")
print(f"\n\nDepth = 3: Accuracy score = {ac_3}, F1 score = {f1_3}")
