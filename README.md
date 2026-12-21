# AI FARM MITRA

Telugu-first paddy leaf screening for farmers, with a deliberately cautious
prediction workflow and a database for evidence-backed treatment guidance.

> **Important:** This project is a screening aid, not a diagnosis. The local
> workspace has an initial three-class checkpoint, but the API currently
> abstains because it cannot safely reject unsupported classes. The checkpoint
> has not been independently or agronomically validated. No verified
> treatment records are included. Always consult a local agricultural officer
> or qualified plant pathologist before acting.

The health endpoint separates technical inference readiness from user-facing
prediction availability. `classification_ready` means the loaded model passed
a finite-output inference smoke check. `class_coverage_complete` separately
reports whether all nine canonical classes are present. A supported-class
subset is not inherently disallowed, but `prediction_ready` also requires a
validated rejection mechanism for unsupported inputs. The current checkpoint
has no such mechanism, so expect `classification_ready=true`,
`rejection_ready=false`, and `prediction_ready=false`.

## Features

- Mobile-friendly React interface in Telugu, with an English option.
- Image upload and Android/mobile camera capture.
- FastAPI endpoints for health, image prediction, saved prediction results,
  and treatment lookup.
- Scratch-built PyTorch CNN architecture (no pretrained weights).
- Initial trained checkpoint for Rice Blast, Brown Spot, and Bacterial Leaf
  Blight; the API lists its class coverage and currently abstains rather than
  assign labels while unsupported classes are absent.
- Input checks and conservative abstention when the model, image quality, or
  calibrated validation threshold is inadequate.
- Telugu text-to-speech and browser speech-recognition navigation when the
  browser supports Telugu.
- SQLAlchemy persistence with SQLite for development and PostgreSQL through
  `DATABASE_URL` for production.
- Separate data preparation, training, validation, and evaluation scripts.

## Architecture

```text
frontend/                 React + Vite mobile-first web application
backend/app/              FastAPI routes, image checks, inference, persistence
ml/                       Dataset preparation and scratch-CNN scripts
data/                     Local database (ignored by Git)
datasets/                 Local source archives, raw images, and splits (ignored)
models/best.pt             Initial three-class checkpoint (versioned)
reports/evaluation.json    Held-out evaluation report (versioned)
```

The browser sends an image to `POST /api/predict`. The API validates the
decoded image, checks image quality, and runs a checkpoint only when a trained
checkpoint is present. It saves the response without retaining the uploaded
image. A missing checkpoint always produces an uncertain result; the API does
not invent a diagnosis.

## Technologies

- Python 3.10+, FastAPI, SQLAlchemy, Pillow, OpenCV, PyTorch
- SQLite development database; PostgreSQL-compatible SQLAlchemy URL
- React, Vite, JavaScript, CSS
- Pytest and Python's `unittest`-style test discovery
- Node.js 20.19+ and npm (verified locally with Node.js 24.21.0)

## Setup

Activate the existing environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

The first command selects CPU-only PyTorch. For CUDA training, install the
PyTorch build appropriate for the installed CUDA runtime instead. Install the
frontend dependencies from its directory:

```powershell
cd frontend
npm install
cd ..
```

Copy `.env.example` to `.env` and adjust values if required. The defaults use
SQLite and look for `models/best.pt`. Do not put credentials in source control.
For PostgreSQL, set `DATABASE_URL` to a SQLAlchemy URL, for example
`postgresql+psycopg://user:password@localhost:5432/ai_farm_mitra`.

## Run the application

In one terminal, from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn --env-file .env backend.app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`).
The frontend proxies `/api` calls to the backend at `http://localhost:8000`.
FastAPI's interactive API documentation is at `http://localhost:8000/docs`.

## Dataset preparation

The source archives and extracted source files are preserved under
`datasets/source_archives`. The initial training subset uses only the
publisher's direct-label folders from Rice Leaf Disease Image Samples v2
(Mendeley DOI `10.17632/fwcj7stb8r.2`, declared CC BY 4.0): Bacterial Leaf
Blight 1,326, Brown Spot 1,200, and Rice Blast 960 (3,486 unique, readable
images total). Images are 300×300 RGB or RGBA. No images were downloaded for
this training run. The source does not claim expert label verification and
provides no plant/field IDs; its publisher labels and cited research are not
independent agronomic validation.

RiceLeafDisease-BD5 remains separate under `datasets/candidates/` and is
excluded because its publisher's 2,545-image count conflicts with 3,150 files
in the archive; the discrepancy is unresolved. The initial model therefore
does not support Healthy Paddy, Sheath Blight, Nutrient Deficiency, Insect
Damage, Water or Environmental Stress, or Unknown or Other. `Unknown or Other`
is not a catch-all category. See `datasets/SOURCES.md` for source evidence,
licenses, class mappings, count discrepancies, and limitations.

The prepared split contains 2,324 train, 581 validation, and 581 test images:

| Class | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Bacterial Leaf Blight | 884 | 221 | 221 | 1,326 |
| Brown Spot | 800 | 200 | 200 | 1,200 |
| Rice Blast | 640 | 160 | 160 | 960 |

The 19 groups are derived from original filename series and kept intact across
splits; SHA-256 duplicates were checked, with no cross-split hash or
filename-series overlap. This is not plant/field metadata, so biological
leakage between separate filename series cannot be ruled out. The achieved
split is 66.7/16.7/16.7 rather than exactly 70/15/15 because groups cannot be
split without leakage.

For future data, create class-named folders under `datasets/raw/`:

```text
datasets/raw/
  Bacterial Leaf Blight/
  Brown Spot/
  Healthy Paddy/
  Insect Damage/
  Nutrient Deficiency/
  Rice Blast/
  Sheath Blight/
  Unknown or Other/
  Water or Environmental Stress/
```

The preparation tool accepts a subset of at least two canonical classes and
requires every used class in train, validation, and test. It requires a
metadata CSV with `filename,group_id` columns, where `filename` is relative to
the source folder and `group_id` keeps related images in one split. For the
current subset, `datasets/metadata-initial-subset.csv` groups the source's
filename series; it does not assert plant/field identity. Do not treat
filename groups or image hashes as a substitute for verified plant/field IDs.
Exact duplicates and images assigned to conflicting labels are excluded.

```powershell
python -m ml.prepare_dataset --source datasets/raw --output datasets/split `
  --metadata datasets/metadata-initial-subset.csv
```

The preparation script does not fetch or assume a dataset. It creates
`train/`, `val/`, and `test/` folders only from the labeled files in the
source directory and refuses to overwrite a non-empty output directory.

## Model training and evaluation

The CNN in `backend/app/model.py` is initialized from scratch; no pretrained
model or weight download is used. Training, evaluation, and checkpoint loading
support a canonical class subset. For this run, training uses 15 epochs,
batch size 16, learning rate 0.0005, seed 42, and CPU (CUDA is unavailable):

```powershell
python -m ml.train --data datasets/split --epochs 15 --batch-size 16 `
  --learning-rate 0.0005 --output models/best.pt
python -m ml.validate --data datasets/split --checkpoint models/best.pt
python -m ml.evaluate --data datasets/split --checkpoint models/best.pt `
  --output reports/evaluation.json
```

Training automatically selects CPU or CUDA and saves the best validation
checkpoint to `models/best.pt`, including training history and configuration.
The validation script reports
loss, accuracy, precision, recall, F1, and a confusion matrix, then calculates
a conservative validation-only abstention threshold. The test-set evaluation
reports accuracy, macro/per-class precision, recall and F1, confusion matrix,
and per-class false-positive/false-negative counts. Results must be evaluated
on representative, independently sourced test data before any field use.
Small datasets, class imbalance, label errors, and unknown out-of-domain
images can invalidate metrics. A high softmax score alone is not proof of a
correct diagnosis. The current three-class checkpoint has no validated
out-of-domain detector; after real unsupported photos were confidently
misclassified, the API was changed to abstain for all images while the
checkpoint covers only a subset of the project classes. The offline metrics
below characterize the CNN on its held-out source split; they do not mean that
the current API emits class predictions or that field accuracy is established.

### Actual initial run

The best checkpoint was selected at epoch 14 of 15 using validation accuracy.
The checkpoint uses the canonical class order Rice Blast, Brown Spot,
Bacterial Leaf Blight, and stores the validation-calibrated abstention
threshold `0.3994`. At the selected epoch, training loss/accuracy were
0.3088/88.68%. Validation and held-out test results:

| Split | Samples | Loss | Accuracy | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|
| Validation | 581 | 0.1688 | 95.18% | 95.39% | 94.51% | 94.85% |
| Test | 581 | 0.1338 | 96.73% | 96.64% | 96.42% | 96.52% |

| Test class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Rice Blast | 160 | 94.90% | 93.13% | 94.01% |
| Brown Spot | 200 | 98.98% | 97.50% | 98.24% |
| Bacterial Leaf Blight | 221 | 96.04% | 98.64% | 97.32% |

Confusion matrix, rows=true class and columns=predicted class, in the order
Rice Blast, Brown Spot, Bacterial Leaf Blight:

```text
                         Rice Blast  Brown Spot  Bacterial Leaf Blight
Rice Blast                   149         2                9
Brown Spot                     5       195                0
Bacterial Leaf Blight          3         0              218
```

These are actual offline metrics on the held-out portion of this one source
dataset, not independent field-study results. Because the source lacks
plant/field IDs, the split only keeps filename-derived series together;
biological leakage cannot be ruled out. Treat the scores as an initial
internal benchmark, not expected real-world accuracy. Full metrics and
training history are in `reports/evaluation.json`. The small checkpoint and
evaluation report are included in this repository; raw datasets, source
archives, and other generated training logs are not.

## API

- `GET /api/health` — service, database, model and inference readiness,
  prediction availability, and supported versus unsupported classes.
- `POST /api/predict` — multipart image upload (`file` field); returns a
  prediction or an explicit uncertain result, supported-class coverage, and a
  saved `prediction_id`.
- `GET /api/predictions/{prediction_id}` — retrieve the saved result.
- `GET /api/treatments?disease=Rice%20Blast` — return expert-verified treatment
  entries, or the safe unavailable message.

Uploaded images are validated in memory and are not written to permanent
storage. The maximum upload size defaults to 10 MiB and can be changed with
`MAX_UPLOAD_BYTES`.

## Treatment records and farmer safety

The database schema stores disease, crop, product, active ingredient,
formulation/concentration, dosage, method, timing, precautions, pre-harvest
interval, official source, verification status, and verification date.
There are no seeded chemical recommendations. The API returns rows only when
`expert_verified=true`, the source field is nonblank, and a verification date
is present. It does not independently authenticate the source or verifier;
that curation must be performed by a qualified, trusted expert. No pesticide,
dosage, concentration, or mixing instruction is fabricated.

When no verified entry exists, the API and interface display:

> Verified treatment information is currently unavailable. Please consult
> your local agricultural officer or agricultural university.

Populate treatment rows only after a qualified local expert verifies the
current official label and crop applicability. Verification is not implied by
inserting a row; the `expert_verified` field defaults to false.

## Telugu voice

Text-to-speech uses browser `speechSynthesis` and selects a Telugu voice when
available. Speech recognition uses the browser Web Speech API with `te-IN`
when exposed. Both features depend on browser/device support and permissions;
unsupported recognition shows a manual-navigation fallback. Voice features
are not guaranteed across Android browsers.

## Tests

```powershell
python -m pytest
cd frontend
npm test
npm run build
```

Tests use an isolated SQLite database and synthetic in-memory images. They do
not assert model accuracy or substitute for a real dataset/model evaluation.

## Release status

The project is not deployed: no public website URL, hosting account, or
production database has been provisioned. The current API intentionally
abstains from disease predictions because no validated rice-leaf/out-of-scope
rejection mechanism exists. Do not present this build as a production
diagnostic service.

No Android APK has been generated. This workspace has no Android SDK,
Gradle, or ADB, and a mobile build also needs a deployed HTTPS API URL. The
page title and description are configured, but a canonical URL, absolute
sitemap, and Google Search Console verification require a real public domain
and account access. No deployment, indexing submission, or APK build is
claimed.

## Limitations and future work

- The initial model is not a nine-class model. It only has training labels for
  Bacterial Leaf Blight, Brown Spot, and Rice Blast. It has produced confident
  false labels for unsupported examples, and tested confidence, entropy, and
  feature-distance cutoffs did not reliably reject them. The model's inference
  smoke check can pass (`classification_ready=true`) while safe application
  predictions remain disabled (`rejection_ready=false`,
  `prediction_ready=false`). The API therefore returns an uncertain result
  rather than issuing a potentially false supported-class label. Offline CNN
  scores are not exposed as disease predictions.
- Image validation checks encoding, dimensions, aspect ratio, brightness, and
  blur; it is not a rice-leaf detector. The workspace has no curated,
  expert-labeled non-rice image set to validate such a detector, so passing
  image-quality checks does not prove that an upload is a rice leaf.
- The Mendeley source declares CC BY 4.0 and supplies direct class folders,
  but does not establish expert label review or plant/field provenance.
  Metrics are an initial internal benchmark, not independent agronomic
  validation.
- The test split is filename-series-disjoint, but plant/field separation is
  unverified. Results from one dataset/source may not generalize to field
  images or other devices and locations.
- BD5 remains excluded until its publisher/archive count discrepancy is
  resolved. The four initially missing classes remain unsupported, and
  Healthy Paddy and Sheath Blight are also unsupported in this initial model
  because their only staged images are from BD5.
- Image quality checks and confidence calibration do not establish that an
  uploaded image is a paddy leaf.
- The treatment database starts empty; no treatment is shown as verified.
- PostgreSQL support requires a configured server and credentials.
- Future work: obtain expert-labeled field data with usage rights, include
  plant/field metadata, calibrate against out-of-domain samples, conduct
  agronomist validation, and deploy with HTTPS, authentication, rate limiting,
  monitoring, and a managed PostgreSQL service.

## License and data governance

The initial model uses the Mendeley v2 images under the source-declared CC BY
4.0 terms; attribution and source evidence are in `datasets/SOURCES.md`.
Those terms do not independently establish rights in every underlying image.
The checkpoint and evaluation report are versioned for reproducibility.
Keep `.env`, `.venv`, local datasets, source archives, and database files out
of Git.

## Production deployment

The repository includes a Docker-based deployment configuration
(`Dockerfile`) and a Render Blueprint (`render.yaml`). The container:

- builds the Vite frontend;
- includes `models/best.pt`;
- runs Alembic migrations before Uvicorn starts;
- serves the frontend and `/api` routes from one HTTPS origin;
- uses `/api/health` as the health check.

Set these production environment variables:

| Variable | Required value |
|---|---|
| `DATABASE_URL` | A managed PostgreSQL URL; Render or another provider may supply it as `postgresql://...` and the application normalizes it to `psycopg`. |
| `MODEL_PATH` | `models/best.pt` |
| `MAX_UPLOAD_BYTES` | `10485760` or an approved lower limit |
| `FRONTEND_ORIGINS` | Exact public web and Android origins, comma-separated; do not use `*` |
| `LOG_LEVEL` | `INFO` |

Build and run the same-origin container locally:

```powershell
docker build -t ai-farm-mitra .
docker run --rm -p 10000:10000 `
  -e DATABASE_URL=sqlite:///./data/ai_farm_mitra.db `
  ai-farm-mitra
```

A public URL and provider account are still required for an actual deployment.
Render's free web tier spins down and does not preserve local files; use a
managed PostgreSQL database for durable prediction history. Free PostgreSQL
databases have retention limits and are not suitable as permanent production
storage.

## Android APK

The Android wrapper is in `frontend/android/`. It uses Capacitor 9,
application ID `com.aifarmmitra.app`, API 26 minimum, and the Android 37
target SDK. Camera/gallery file input remains in the existing mobile web UI.
The manifest contains the Internet permission required for an HTTPS backend.

For the web build and Android project:

```powershell
cd frontend
npm ci
npm run build
npx cap sync android
cd android
.\gradlew.bat assembleDebug
```

A verified debug APK is present at
`releases/AI-FARM-MITRA-debug.apk`. It is not a Google Play release APK and
is not signed with a release key. No APK should claim a deployed backend
connection until `VITE_API_BASE_URL` is set to the verified HTTPS API origin
before building.

The native wrapper currently has no local Android device or emulator attached.
The APK package metadata was verified, but launch and upload behavior on a
physical device remain to be tested. Install and launch a device build with:

```powershell
adb install -r releases\AI-FARM-MITRA-debug.apk
adb shell monkey -p com.aifarmmitra.app -c android.intent.category.LAUNCHER 1
```

A release keystore, key alias, keystore passwords, and Android SDK signing
configuration are user-controlled secrets and are not stored in this
repository.

## SEO and Search Console

Set `VITE_PUBLIC_SITE_URL=https://your-real-domain.example` before the
frontend build. The Vite build adds a canonical URL, Open Graph URL, sitemap,
and sitemap declaration to `robots.txt`. The public `robots.txt` excludes API,
documentation, and OpenAPI routes.

After the real HTTPS deployment exists:

1. Verify the public domain in Google Search Console.
2. Submit `https://your-real-domain.example/sitemap.xml`.
3. Request indexing for the `/` landing page.

Google does not guarantee immediate indexing. No domain or Search Console
verification is claimed until the public URL is actually reachable.
