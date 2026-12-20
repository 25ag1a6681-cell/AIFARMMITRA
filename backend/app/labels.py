"""Stable model category identifiers and Telugu display labels."""

CLASS_NAMES = (
    "Healthy Paddy",
    "Rice Blast",
    "Brown Spot",
    "Bacterial Leaf Blight",
    "Sheath Blight",
    "Nutrient Deficiency",
    "Insect Damage",
    "Water or Environmental Stress",
    "Unknown or Other",
)

TELUGU_LABELS = {
    "Healthy Paddy": "ఆరోగ్యకరమైన వరి",
    "Rice Blast": "వరి అగ్గి తెగులు",
    "Brown Spot": "గోధుమ మచ్చ తెగులు",
    "Bacterial Leaf Blight": "బాక్టీరియా ఆకు ఎండు తెగులు",
    "Sheath Blight": "పొట్టాకు ఎండు తెగులు",
    "Nutrient Deficiency": "పోషకాల లోపం",
    "Insect Damage": "కీటకాల నష్టం",
    "Water or Environmental Stress": "నీరు లేదా వాతావరణ ఒత్తిడి",
    "Unknown or Other": "తెలియని సమస్య లేదా ఇతర",
}

UNCERTAIN_TE = (
    "ఈ చిత్రంతో సమస్యను నమ్మకంగా గుర్తించలేకపోయాము. "
    "దయచేసి స్పష్టమైన వరి ఆకు చిత్రాన్ని పంపండి లేదా స్థానిక వ్యవసాయ అధికారిని సంప్రదించండి."
)
UNCERTAIN_EN = (
    "We could not identify the issue reliably from this image. "
    "Please try a clear paddy-leaf photo or consult a local agricultural officer."
)
TREATMENT_UNAVAILABLE = (
    "Verified treatment information is currently unavailable. "
    "Please consult your local agricultural officer or agricultural university."
)
