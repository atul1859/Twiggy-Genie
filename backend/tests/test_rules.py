import pytest

from agent import rules
from services.safety import violations

DISH = {"name": "Peanut Chaat", "diet": "veg", "jain": False, "allergens": []}


def test_allergen_in_name_is_caught_even_if_untagged():
    assert violations(DISH, "veg", ["peanuts"])


def test_unknown_data_fails_closed():
    assert violations({"name": "Curry", "diet": "unknown", "allergens": []}, "veg", [])
    assert violations({"name": "Curry", "diet": "veg", "allergens": None}, "veg", ["dairy"])


@pytest.mark.parametrize("diet,kind,ok", [("veg", "egg", False), ("eggetarian", "egg", True),
                                          ("eggetarian", "nonveg", False), ("jain", "veg", False)])
def test_diets(diet, kind, ok):
    dish = {"name": "Dish", "diet": kind, "jain": False, "allergens": []}
    assert (not violations(dish, diet, [])) is ok


def test_constraints_from_user_words():
    found = rules.stated_constraints(
        "order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian")
    assert found == {"diet": "veg", "allergens": ["peanut"], "max_total": 300, "max_eta_min": 30}
    assert rules.stated_constraints("allergic to cashew and soy")["allergens"] == ["soy", "tree_nut"]
    assert rules.stated_constraints("moongfali nahi, 250 ke andar") == {"allergens": ["peanut"], "max_total": 250}


@pytest.mark.parametrize("text,ok", [("Yes!", True), ("haan kar do", True), ("yes but make it two", False),
                                     ("no", False), ("don't place it", False), ("yes?? no", False)])
def test_confirmation_is_strict(text, ok):
    assert rules.is_yes(text) is ok
