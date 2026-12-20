"""Supported category names and source-folder aliases."""

from backend.app.labels import CLASS_NAMES

ALIASES = {
    "healthy": "Healthy Paddy",
    "healthy paddy": "Healthy Paddy",
    "rice blast": "Rice Blast",
    "blast": "Rice Blast",
    "brown spot": "Brown Spot",
    "bacterial leaf blight": "Bacterial Leaf Blight",
    "bacterial blight": "Bacterial Leaf Blight",
    "sheath blight": "Sheath Blight",
    "nutrient deficiency": "Nutrient Deficiency",
    "insect damage": "Insect Damage",
    "water stress": "Water or Environmental Stress",
    "environmental stress": "Water or Environmental Stress",
    "water or environmental stress": "Water or Environmental Stress",
    "unknown or other": "Unknown or Other",
}


def map_class(folder_name: str) -> str | None:
    key = " ".join(folder_name.replace("_", " ").replace("-", " ").lower().split())
    return ALIASES.get(key)
