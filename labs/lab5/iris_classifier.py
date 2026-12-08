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

print("Flowers:")
names = iris.target_names

for flower in names:
    print(f"- {flower}")

# TODO 2: Split the data into training and test sets
# Use test_size=0.2, random_state=42, and stratify=y.
# Print the number of samples in each set.
data = train_test_split(X, random_state=42, train_size=0.8, stratify=y)
print(f"Training sample size: {len(data[0])}, Test sample size: {len(data[1])}")


# TODO 3: Create and train the default decision tree
# Use DecisionTreeClassifier() and fit() on the training data.

# TODO 4: Predict the test labels
# Use predict() and print the predicted and actual classes for the test samples.

# TODO 5: Evaluate the model
# Calculate and print accuracy and macro F1-score using accuracy_score() and f1_score(..., average="macro").

# TODO 6: Investigate model complexity
# Repeat the experiment with max_depth=1 and max_depth=3 on the same train/test split.
# Calculate and compare accuracy and macro F1-score for all three models.
