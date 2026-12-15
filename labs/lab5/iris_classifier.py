from sklearn.datasets import load_iris
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

iris = load_iris()
X = iris.data
y = iris.target

print(f"Sample size: {len(X)}, Features: {len(X[0])}")

print("\n\nFlowers:")
names = iris.target_names

for flower in names:
    print(f"- {flower}")

X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=42, train_size=0.8, stratify=y)
print(f"\n\nTraining sample size: {len(X_train)}, Test sample size: {len(X_test)}")



tree = DecisionTreeClassifier()

tree.fit(X_train, y_train, sample_weight=None, check_input=True)


y_pred = tree.predict(X_test, check_input=True)


print("\n")
for i, prediction in enumerate(y_pred):
    print(f"y_test = {y_test[i]}, y_pred = {prediction}")


ac = accuracy_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred, average="macro")

print(f"\n\nAccuracy score = {ac}, F1 score = {f1}")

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
