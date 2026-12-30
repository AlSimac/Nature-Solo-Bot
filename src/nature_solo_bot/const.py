"""Constants shared across the Nature Solo Bot codebase."""

__all__ = [
    "NATURE",
    "BAMBOO_GROVE",
    "PLANT",
    "MEAT",
    "BAMBOO",
    "FOOD_VALUES",
    "NATURE_FOOD_VALUES",
    "BAMBOO_GROVE_FOOD_VALUES",
    "FOOD_DISCARD_PRIORITIES",
]
NATURE = "nature"
# Modules
FLIGHT = "flight"
BAMBOO_GROVE = "bamboo_grove"
# Mini-modules
ELEPHANT_GRAVEYARD = "elephant_graveyard"
SPRING = "spring"
# Food types
PLANT = "plant_food"
MEAT = "meat_food"
# SPRING
EGG = "egg"
# BAMBOO_GROVE
BAMBOO = "bamboo_food"
# Food values
FOOD_VALUES = [1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4]
NATURE_FOOD_VALUES = FOOD_VALUES
# BAMBOO_GROVE
BAMBOO_GROVE_FOOD_VALUES = [2, 2, 2, 3, 3, 3, 4, 4]
# BAMBOO_GROVE
FOOD_DISCARD_PRIORITIES = {
    True: (PLANT, MEAT, BAMBOO),
    False: (BAMBOO, PLANT, MEAT),
}
