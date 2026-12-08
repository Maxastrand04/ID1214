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
    {
        "name": "car is hot",
        "conditions": {
            "car_is_melting",
            "car_is_burning",
            "no_ac"
        },
        "diagnosis": "car_is_hot",
        "explanation": "Your car is hot, please cool it"
    }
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

    print("--------- Case 1 -----------")

    fact_1 = {
        "engine_does_not_crank",
        "headlights_normal",
    }
    print("Supplied facts:")
    for fact in sorted(fact_1):
        print(f"- {fact}")

    print("\nRunning the expert system...\n")
    diagnoses_1 = run_expert_system(fact_1)

    print("Final diagnoses:", diagnoses_1)

    print("--------- Case 2 -----------")

    fact_2 = {
        "engine_cranks",
        "engine_does_not_start",
        "fuel_gauge_low",
    }
    print("Supplied facts:")
    for fact in sorted(fact_2):
        print(f"- {fact}")

    print("\nRunning the expert system... pt2\n")
    diagnoses_2 = run_expert_system(fact_2)

    print("Final diagnoses:", diagnoses_2)

    print("--------- Case 3 -----------")

    fact_3 = {
        "car_is_melting",
        "car_is_burning",
        "no_ac",
        "monkey_in_car"
    }
    print("Supplied facts:")
    for fact in sorted(fact_3):
        print(f"- {fact}")

    print("\nRunning the expert system... pt3\n")
    diagnoses_3 = run_expert_system(fact_3)

    print("Final diagnoses:", diagnoses_3)


if __name__ == "__main__":
    main()
