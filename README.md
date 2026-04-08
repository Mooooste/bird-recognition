# Bird Recognition

AI-powered bird species identification using deep learning. Upload a photo and get instant species classification with confidence scores and bird facts.

## Features

- **Pre-trained bird classifier** — Uses HuggingFace `chriamue/bird-species-classifier` (450+ species), with EfficientNet-B0 fallback
- **Drag & drop upload** — Drop an image or click to browse
- **Top-10 predictions** — Ranked with confidence bars
- **Bird info cards** — Family, habitat, diet, and fun facts for recognized species
- **Fast inference** — Runs locally, no API keys needed

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5006** in your browser.

## Tech Stack

- **Backend:** Python, Flask
- **Model:** HuggingFace Transformers (bird-species-classifier / EfficientNet-B0)
- **Frontend:** HTML/CSS/JavaScript (vanilla)

## License

MIT
