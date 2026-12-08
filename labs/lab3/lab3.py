# Lab 3: Rule-Based Automotive Expert System

# Each rule contains:
# - a name
# - a set of required facts
# - a diagnosis
# - an explanation

RULES = [
    {
        "name": "Flat battery",
        "conditions": {
            "engine_does_not_crank",
            "headlights_dim",
        },
        "diagnosis": "flat_battery",
        "explanation": "The battery may be discharged.",
    },
    {
        "name": "Starter motor problem",
        "conditions": {
            "engine_does_not_crank",
            "headlights_normal",
        },
        "diagnosis": "starter_motor_problem",
        "explanation": "The starter motor or its circuit may be faulty.",
    },
    {
        "name": "Low fuel",
        "conditions": {
            "engine_cranks",
            "engine_does_not_start",
            "fuel_gauge_low",
        },
        "diagnosis": "low_fuel",
        "explanation": "The fuel level may be too low.",
    },
    # TODO (Task 3): Add at least one new diagnostic rule here.
    # Include a descriptive name, at least two required facts in "conditions",
    # a unique "diagnosis" identifier, and an "explanation".
]


def run_expert_system(facts):
    """Apply rules to the supplied facts and return diagnoses."""

    diagnoses = []

    for rule in RULES:
        if rule["conditions"].issubset(facts):
            diagnosis = rule["diagnosis"]

            if diagnosis not in diagnoses:
                diagnoses.append(diagnosis)

                print(f"Rule fired: {rule['name']}")
                print(f"Diagnosis: {diagnosis}")
                print(f"Explanation: {rule['explanation']}")
                print()

    if not diagnoses:
        print("No diagnosis could be made from the supplied facts.")

    return diagnoses


def main():
    # Initial test case (Task 1)
    facts = {
        "engine_does_not_crank",
        "headlights_dim",
    }

    # TODO (Tasks 2-4): Test Case A (starter motor problem), Test Case B (low fuel),
    # your new rule from Task 3, and any multi-rule or incomplete-facts cases for Task 4.

    print("Supplied facts:")
    for fact in sorted(facts):
        print(f"- {fact}")

    print("\nRunning the expert system...\n")
    diagnoses = run_expert_system(facts)

    print("Final diagnoses:", diagnoses)


if __name__ == "__main__":
    main()
