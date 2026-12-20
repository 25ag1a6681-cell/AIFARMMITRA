export const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export function validateImageFile(file, language = "en") {
  const isTelugu = language === "te";
  if (!file || !IMAGE_TYPES.has(file.type)) {
    return isTelugu
      ? "JPEG, PNG లేదా WebP చిత్రాన్ని ఎంచుకోండి."
      : "Choose a JPEG, PNG, or WebP image.";
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return isTelugu
      ? "చిత్రం 10 MiB లేదా అంతకంటే చిన్నదిగా ఉండాలి."
      : "The image must be 10 MiB or smaller.";
  }
  return null;
}

export async function uploadLeafImage(file, language = "en") {
  const problem = validateImageFile(file, language);
  if (problem) throw new Error(problem);
  const body = new FormData();
  body.append("file", file);
  let response;
  try {
    response = await fetch("/api/predict", { method: "POST", body });
  } catch {
    throw new Error(language === "te"
      ? "సేవను చేరుకోలేకపోయాము. ఇంటర్నెట్ లేదా సర్వర్ స్థితిని తనిఖీ చేయండి."
      : "Could not reach the service. Check your connection or server.");
  }
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(language === "te"
      ? "సేవ నుండి సరైన ప్రతిస్పందన రాలేదు. మళ్లీ ప్రయత్నించండి."
      : "The service returned an invalid response. Please try again.");
  }
  if (!response.ok) {
    if (language === "te" && response.status === 413) {
      throw new Error("చిత్రం 10 MiB కంటే పెద్దదిగా ఉంది.");
    }
    if (language === "te" && response.status === 400) {
      throw new Error("చెల్లుబాటు అయ్యే JPEG, PNG లేదా WebP చిత్రాన్ని ఎంచుకోండి.");
    }
    throw new Error(payload.detail || (language === "te"
      ? "చిత్రాన్ని పరీక్షించలేకపోయాము. మళ్లీ ప్రయత్నించండి."
      : "The image could not be checked."));
  }
  return payload;
}

export async function getHealth() {
  let response;
  try {
    response = await fetch("/api/health");
  } catch {
    throw new Error("Could not reach the service.");
  }
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error("The service returned an invalid health response.");
  }
  if (!response.ok) {
    throw new Error(payload.detail || "Could not check model availability.");
  }
  return payload;
}

export async function getTreatments(disease) {
  const response = await fetch(`/api/treatments?disease=${encodeURIComponent(disease)}`);
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error("The service returned an invalid response.");
  }
  if (!response.ok) throw new Error(payload.detail || "Could not load treatment information.");
  return payload;
}
