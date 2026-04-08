"""Bird Recognition — AI-powered bird species classifier with web interface."""

import os
import uuid
import json
import time
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload

UPLOAD_DIR = Path("static/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# ── Model Loading (lazy) ─────────────────────────────────────────

_classifier = None
_model_name = "google/efficientnet-b0"  # Fallback; upgraded below if available


def get_classifier():
    """Lazy-load the image classification pipeline."""
    global _classifier, _model_name
    if _classifier is not None:
        return _classifier

    try:
        from transformers import pipeline
        # Try bird-specific model first
        try:
            _classifier = pipeline("image-classification",
                                   model="chriamue/bird-species-classifier",
                                   top_k=10)
            _model_name = "chriamue/bird-species-classifier"
            print(f"Loaded bird-specific model: {_model_name}")
        except Exception:
            # Fallback to general image classifier (ImageNet — includes ~60 bird species)
            _classifier = pipeline("image-classification",
                                   model="google/efficientnet-b0",
                                   top_k=10)
            _model_name = "google/efficientnet-b0"
            print(f"Loaded general model: {_model_name}")
    except ImportError:
        print("ERROR: transformers not installed. Run: pip install transformers torch torchvision Pillow")
        _classifier = None

    return _classifier


# ── Bird Info Database ────────────────────────────────────────────

BIRD_INFO = {
    "robin": {"family": "Turdidae", "habitat": "Gardens, forests", "diet": "Insects, berries", "fun_fact": "Robins can see magnetic fields to navigate during migration."},
    "eagle": {"family": "Accipitridae", "habitat": "Mountains, forests", "diet": "Fish, small mammals", "fun_fact": "Bald eagles can spot a rabbit from over 3 miles away."},
    "sparrow": {"family": "Passeridae", "habitat": "Urban areas, fields", "diet": "Seeds, insects", "fun_fact": "House sparrows can swim underwater to escape predators."},
    "hummingbird": {"family": "Trochilidae", "habitat": "Americas, gardens", "diet": "Nectar, insects", "fun_fact": "Hummingbirds are the only birds that can fly backwards."},
    "owl": {"family": "Strigidae", "habitat": "Forests, deserts", "diet": "Rodents, insects", "fun_fact": "Owls can rotate their heads up to 270 degrees."},
    "penguin": {"family": "Spheniscidae", "habitat": "Antarctic, coasts", "diet": "Fish, krill", "fun_fact": "Emperor penguins can hold their breath for over 20 minutes."},
    "flamingo": {"family": "Phoenicopteridae", "habitat": "Lakes, lagoons", "diet": "Algae, shrimp", "fun_fact": "Flamingos are born white and turn pink from their diet."},
    "parrot": {"family": "Psittacidae", "habitat": "Tropical forests", "diet": "Seeds, fruits, nuts", "fun_fact": "Some parrots can live over 80 years."},
    "woodpecker": {"family": "Picidae", "habitat": "Forests", "diet": "Insects, sap", "fun_fact": "Woodpeckers peck up to 20 times per second without brain injury."},
    "cardinal": {"family": "Cardinalidae", "habitat": "Woodlands, gardens", "diet": "Seeds, insects", "fun_fact": "Only male cardinals are bright red; females are tan with red tinges."},
    "blue jay": {"family": "Corvidae", "habitat": "Forests, suburbs", "diet": "Nuts, seeds, insects", "fun_fact": "Blue jays can mimic the calls of hawks to scare other birds."},
    "crow": {"family": "Corvidae", "habitat": "Everywhere", "diet": "Omnivore", "fun_fact": "Crows can recognize and remember individual human faces."},
    "hawk": {"family": "Accipitridae", "habitat": "Open fields, forests", "diet": "Rodents, birds", "fun_fact": "Hawks have vision 8 times sharper than humans."},
    "pelican": {"family": "Pelecanidae", "habitat": "Coasts, lakes", "diet": "Fish", "fun_fact": "A pelican's pouch can hold up to 3 gallons of water."},
    "swan": {"family": "Anatidae", "habitat": "Lakes, rivers", "diet": "Aquatic plants", "fun_fact": "Swans mate for life and can live over 20 years."},
    "peacock": {"family": "Phasianidae", "habitat": "Forests, gardens", "diet": "Insects, plants, seeds", "fun_fact": "A peacock's tail feathers can span over 5 feet."},
    "duck": {"family": "Anatidae", "habitat": "Ponds, rivers", "diet": "Plants, insects, fish", "fun_fact": "Ducks have waterproof feathers — even when diving, the down stays dry."},
    "chicken": {"family": "Phasianidae", "habitat": "Farms, worldwide", "diet": "Seeds, insects", "fun_fact": "Chickens can remember over 100 different faces of their species."},
}


def get_bird_info(label: str) -> dict:
    """Try to match a prediction label to our bird info database."""
    label_lower = label.lower()
    for key, info in BIRD_INFO.items():
        if key in label_lower or label_lower in key:
            return {"common_name": key.title(), **info}
    return {}


# ── Routes ────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", model_name=_model_name)


@app.route("/api/classify", methods=["POST"])
def classify():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        return jsonify({"error": f"Unsupported format: {ext}"}), 400

    # Save uploaded file
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = UPLOAD_DIR / filename
    file.save(filepath)

    # Classify
    classifier = get_classifier()
    if classifier is None:
        return jsonify({"error": "Model not loaded. Install: pip install transformers torch torchvision Pillow"}), 500

    start = time.time()
    try:
        from PIL import Image
        img = Image.open(filepath).convert("RGB")
        results = classifier(img)
        elapsed = round(time.time() - start, 2)
    except Exception as e:
        return jsonify({"error": f"Classification failed: {str(e)}"}), 500

    # Process results
    predictions = []
    for r in results:
        label = r["label"].replace("_", " ")
        score = round(r["score"] * 100, 2)
        info = get_bird_info(label)
        predictions.append({
            "label": label,
            "score": score,
            **info,
        })

    top = predictions[0] if predictions else {}

    return jsonify({
        "predictions": predictions,
        "top_prediction": top,
        "image_url": f"/static/uploads/{filename}",
        "model": _model_name,
        "inference_time": elapsed,
    })


@app.route("/api/history")
def history():
    """List recently uploaded images."""
    files = sorted(UPLOAD_DIR.glob("*"), key=lambda f: f.stat().st_mtime, reverse=True)
    return jsonify([{"filename": f.name, "url": f"/static/uploads/{f.name}"} for f in files[:20]])


if __name__ == "__main__":
    print("\n  Bird Recognition")
    print("  http://localhost:5006")
    print("  Loading model on first request...\n")
    app.run(host="0.0.0.0", port=5006, debug=True)
