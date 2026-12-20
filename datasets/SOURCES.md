# Dataset sources and license review

**Current status:** The initial training subset uses 3,486 unique, readable
images from Rice Leaf Disease Image Samples v2, with direct publisher labels
for Bacterial Leaf Blight (1,326), Brown Spot (1,200), and Rice Blast (960).
The source declares CC BY 4.0, but does not state expert label verification
or provide plant/field IDs. The 2,177 mapped BD5 images remain excluded because
its archive and publisher counts conflict. No additional data was downloaded
for this training run. Dataset counts below distinguish publisher-reported
from locally verified facts.

| Source reviewed | What the source says | License / access finding | Project decision |
|---|---|---|---|
| [Rice Leaf Diseases Dataset (Kaggle)](https://www.kaggle.com/datasets/vbookshelf/rice-leaf-diseases) | Dataset page describes 120 JPG images in three disease classes and cites Prajapati et al., *Detection and classification of rice plant diseases* (2017), DOI `10.3233/IDT-170301`. | Kaggle's dataset metadata reports the license name as `Unknown`; download requires a Kaggle account. | Not downloaded or used. Do not treat as legally cleared without explicit rights confirmation. |
| [Mendeley Data URL checked](https://data.mendeley.com/datasets/fwcj7stsbz/1) | The page returned “Dataset Not Found” when checked on 2026-12-20. | No dataset record or license could be verified at this URL. | Not downloaded or used. |
| [Paddy Doctor: Paddy Disease Classification (Kaggle competition)](https://www.kaggle.com/competitions/paddy-disease-classification) | The public page identifies the paddy-leaf disease task. Kaggle's official [competition data-list API](https://www.kaggle.com/api/v1/competitions/data/list/paddy-disease-classification) returned HTTP 401 without authentication. A similarly titled ACM proceedings record is [10.1145/3570991.3570994](https://doi.org/10.1145/3570991.3570994); that paper record does not establish rights for Kaggle files. | The actual competition rules, license, permitted reuse, file labels, and class counts could not be verified through public unauthenticated access. | Not approved. Do not download or use until the data owner reviews the competition's authenticated rules and source files. |
| [RiceLeafDisease-BD5 (Mendeley Data)](https://data.mendeley.com/datasets/sjkptpgv79/2) | The publisher says Version 2 has 2,545 field-collected images: Blast 339, Narrow Brown Spot 329, Sheath Blight 454, Tungro 500, Normal Leaf 923, with expert/extension-officer label review. The official archive [download endpoint](https://data.mendeley.com/public-files/datasets/sjkptpgv79/files/4f00535b-3d8e-47a0-b9ec-ad5ed263e6ab/file_downloaded) was downloaded to `datasets/source_archives/RiceLeafDisease-BD5.rar`; its SHA-256 matches the public file-list metadata (`ea5da4b300af32998d4d2c396f5033b3d82843f5e9629a15bfc1131f744c9d2b`). The archive actually contains 3,150 readable images: Blast 720, Narrow Brown Spot 476, Sheath Blight 626, Tungro 494, Normal Leaf 834. There are 3 exact duplicate image files in Sheath Blight. | The [Mendeley record](https://data.mendeley.com/datasets/sjkptpgv79/2) and [DataCite DOI metadata](https://api.datacite.org/dois/10.17632/sjkptpgv79.2) declare CC BY 4.0; see the [license terms](https://creativecommons.org/licenses/by/4.0/). This is publisher-provided evidence, not an independent rights audit. | Downloaded and locally audited, but **not approved for training** until the 2,545-vs-3,150 and per-class count discrepancies are explained. Direct mappings were deduplicated into `datasets/candidates/RiceLeafDisease-BD5`: Normal Leaf → Healthy Paddy (834), Blast → Rice Blast (720), Sheath Blight → Sheath Blight (623). Narrow Brown Spot and Tungro were not relabeled. No plant/field group metadata was provided. This source lacks direct labels for the other six project classes. |
| [Rice Leaf Disease Image Samples (Mendeley Data, Version 2)](https://data.mendeley.com/datasets/fwcj7stb8r/2) | Dataset attribution: Sethy, Prabira Kumar (2024), “Rice Leaf Disease Image Samples,” Mendeley Data, V2, DOI [10.17632/fwcj7stb8r.2](https://doi.org/10.17632/fwcj7stb8r.2). The Mendeley description and [DataCite DOI record](https://api.datacite.org/dois/10.17632/fwcj7stb8r.2) report 5,932 images and name Bacterial blight, Blast, Brown Spot, and Tungro. The record cites Sethy et al. (2020), [“Deep feature based rice leaf disease identification using support vector machine”](https://doi.org/10.1016/j.compag.2020.105527). The official [`Rice Leaf Disease Images.7z` download](https://data.mendeley.com/public-files/datasets/fwcj7stb8r/files/fd8717c4-0d65-4c80-a76c-3b61cb68e80d/file_downloaded) was 179,355,409 bytes; SHA-256 `b2d5fbef5a8ef6adefa04a83be7ee5150091f412d40162ecdf9fd2b1b5e24aaf`. Locally verified folders: Bacterialblight 1,584, Blast 1,440, Brownspot 1,600, Tungro 1,308 (total 5,932). All decoded with Pillow. Exact duplicate counts were 258, 480, and 400 in the first three folders respectively; no cross-class hash conflicts were found. Unique counts are 1,326, 960, 1,200, and 1,308. The first three folders contain 300×300 images; Tungro images range from 209×209 to 603×603. | Mendeley and [DataCite metadata](https://api.datacite.org/dois/10.17632/fwcj7stb8r.2) declare [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This permits reuse under its attribution and license conditions, but does not independently prove uploader rights in every image. | Downloaded on 2026-12-20, checksum-verified, extracted, and image-validated. The three direct-label unique classes (Bacterialblight → Bacterial Leaf Blight 1,326; Brownspot → Brown Spot 1,200; Blast → Rice Blast 960) are used for the initial experimental model. Tungro was not mapped. The source provides explicit publisher folder labels and cites peer-reviewed research, but does not state expert label review or provide plant/field IDs. Filename-series groups are used only to hold related named files together; this does not establish plant/field identity or independent label verification. |
| [Dhan-Shomadhan: A Dataset of Rice Leaf Disease Classification for Bangladeshi Local Rice (Mendeley Data)](https://data.mendeley.com/datasets/znsxdctwtt/1) | The record lists 1,106 pictures across field-background and white-background variants, with five labels: Brown Spot, “Leaf Scaled,” Rice Blast, Rice Tungro, and “Steath Blight.” It gives no per-class counts and makes no expert-verification claim. The two background variants also need grouping to prevent leakage. | The [DataCite DOI record](https://api.datacite.org/dois/10.17632/znsxdctwtt.1) declares CC BY 4.0; see the [license terms](https://creativecommons.org/licenses/by/4.0/). This is repository metadata, not independent proof of rights in every image. | Not approved. Brown Spot and Rice Blast are named directly; “Steath Blight” may be a typo for Sheath Blight, but must not be relabeled without confirmation. No expert-label evidence, per-class counts, or image-level provenance is published in the accessible record. Not downloaded. |
| [Rice Leaf Disease and Pest Dataset Overview (Mendeley Data)](https://data.mendeley.com/datasets/vwv3nry3wr/1) | The record reports 2,769 original field-condition images, expanded by augmentation to 19,128. Listed categories are Tungro, “Leaf Stripes” (possible nutrient issues or stress), Leaffolder, Healthy, general “Rice,” Leaf Blast, and general “Insect.” No per-class counts or expert-verification claim are stated. | The [DataCite DOI record](https://api.datacite.org/dois/10.17632/vwv3nry3wr.1) declares CC BY 4.0; see the [license terms](https://creativecommons.org/licenses/by/4.0/). This declaration does not independently establish rights to underlying images. | Not approved. Healthy and Leaf Blast are candidate label matches; Leaffolder/general Insect are only possible matches for Insect Damage, and “Leaf Stripes” is too ambiguous for Nutrient Deficiency or Water/Environmental Stress. The 19,128 augmented count must not be treated as independent examples. No expert-label evidence, per-class counts, or source-image provenance is stated. Not downloaded. |
| [A Rice Leaf Disease Image Dataset for Multi-Class Disease Classification (Mendeley Data)](https://data.mendeley.com/datasets/n8jpkpfz5p/1) | The record lists 6,758 images in ten classes: Bacterial Leaf Blight 785, Brown Spot 761, Rice Hispa 770, Leaf Blast 521, Leaf Scald 514, Tungro 556, Neck Blast 677, Narrow Brown Spot 767, Sheath Blight 608, Healthy 753. These counts sum to 6,712, **46 fewer than the stated total**. The accessible description does not claim expert label verification. | The [DataCite DOI record](https://api.datacite.org/dois/10.17632/n8jpkpfz5p.1) declares CC BY 4.0; see the [license terms](https://creativecommons.org/licenses/by/4.0/). Label provenance and the count discrepancy remain unresolved. | Not approved pending clarification and expert review. Healthy, Bacterial Leaf Blight, Brown Spot, and Sheath Blight are direct label matches. Leaf/Neck Blast and Rice Hispa require expert mapping approval. Nutrient Deficiency, Water or Environmental Stress, and Unknown or Other are absent. Not downloaded. |
| [RiceLeaf-06-2777 (Mendeley Data)](https://data.mendeley.com/datasets/4sdw6gstgs/1) | The record reports 2,777 JPEGs: BLB 831, Blight 505, Brown Spot 517, Healthy 267, Pest Damage 379, Tungro 278. It does not state that experts verified the labels; “Blight” is not defined precisely in the accessible description. | The [DataCite DOI record](https://api.datacite.org/dois/10.17632/4sdw6gstgs.1) declares CC BY 4.0; see the [license terms](https://creativecommons.org/licenses/by/4.0/). | Not approved as an expert-labeled source. BLB, Brown Spot, and Healthy are potential direct matches; Pest Damage needs expert confirmation before mapping to Insect Damage. Rice Blast, Sheath Blight, Nutrient Deficiency, Water or Environmental Stress, and Unknown or Other are not provided. Not downloaded. |
| [Paddy Leaf Disease Augmented Dataset (Zenodo)](https://zenodo.org/records/21651935) | The record describes 680 original images in ten disease categories and a 1.3 GB augmented archive; per-class counts are not given in the accessible description. It says images were collected from “publicly available” repositories and online sources. | Zenodo metadata declares CC BY 4.0, but no item-level source or rights trail for those third-party images was provided in the accessible record. A repository-level license alone does not establish rights to underlying third-party images. | Not treated as rights-cleared or expert-verified. Not downloaded or used. |

### Count and version discrepancy status

The BD5 Mendeley Version 2 page reports 2,545 images, while its downloaded
archive contains 3,150 image files (+605). Per-class archive counts versus
publisher counts are Blast 720 vs 339 (+381), Narrow Brown Spot 476 vs 329
(+147), Sheath Blight 626 vs 454 (+172; 623 unique after three duplicate
instances), Tungro 494 vs 500 (-6), and Normal Leaf 834 vs 923 (-89). The
included `README.pdf` also cites DOI `10.17632/sjkptpgv79.1`, while the
downloaded record is Version 2, DOI `10.17632/sjkptpgv79.2`. The README claims
manual agricultural review, but no archive manifest or version-change note
explains either the count differences or the README's older DOI. These
discrepancies cannot be reconciled from available evidence; all BD5-derived
files remain isolated under `datasets/candidates/RiceLeafDisease-BD5`.

The other previously reviewed Mendeley dataset `n8jpkpfz5p/1` also reports
6,758 images while its per-class counts sum to 6,712 (46 fewer); it was not
downloaded or used. By contrast, the newly audited `fwcj7stb8r/2` archive's
folder counts sum to the publisher's 5,932 total; that arithmetic match does
not establish expert label provenance.

## Additional missing-class source checks (2026-12-20)

No new image payload was downloaded during this continuation.

| Target | Public record checked | Findings | Decision |
|---|---|---|---|
| Nutrient Deficiency | [Zenodo 10.5281/zenodo.8388606](https://zenodo.org/records/8388606) | Zenodo/DataCite classify it as a 2023 journal article/review about rice zinc and nutrient management, not an image dataset. Its only file is a 447,373-byte PDF. The record declares CC BY 4.0, but that license covers the article and does not provide disease-labeled leaf images. | Not a usable training source; no images downloaded. |
| Insect Damage | [Zenodo 10.5281/zenodo.10398917](https://zenodo.org/records/10398917) | The Texas rice delphacid record describes pest research, but the file API lists only a 3,602-byte conference-paper PDF and no image data. [Zenodo 10.5281/zenodo.7320655](https://zenodo.org/records/7320655) concerns insect damage to Azolla, not rice leaves; it also contains only a PDF. | Neither record supplies labeled paddy-leaf damage images; no mapping or download. |
| Water or Environmental Stress | [Dryad 10.5061/dryad.2fq726m](https://doi.org/10.5061/dryad.2fq726m) | DataCite declares CC0. The record describes an XLSX with 780 canopy spectra and 72 additional spectra paired with water-potential/physiology measurements. It is not a set of RGB leaf images. [Zenodo 10.5281/zenodo.10398176](https://zenodo.org/records/10398176) is an infrared-thermography study, but its record contains only a 4,476-byte paper PDF, not the images. | The spectral measurements and paper are unsuitable for the existing RGB CNN image classes; no download. |
| Unknown or Other | No source with an explicit, expert-reviewed “unknown/other rice leaf” label was found in the records checked. | Unknown is an open-set/rejection problem, not a disease inferred from appearance. The existing predictor abstains when no checkpoint is available, uses a validation-calibrated confidence threshold, and rejects high-entropy outputs; this is not yet demonstrated as a calibrated out-of-domain detector. | Do not create a catch-all image folder. Keep the class untrained unless reviewed data is supplied; use cautious abstention and do not claim OOD coverage. |

Targeted exact-term searches of the Hugging Face Datasets API returned no
results for rice nutrient deficiency, rice insect damage, or rice water stress.
GitHub repository searches for these targets also returned no matching
repositories. These search results are discovery evidence only, not proof that
no such dataset exists.

For records declaring [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
the license permits sharing and adaptation, including commercial use, with
appropriate attribution, a license link, and an indication of changes. That
declaration does not independently prove that an uploader held rights to
every image, nor establish expert labeling. The BD5 and Rice Leaf Disease
Image Samples archives were downloaded through their official Mendeley pages
and audited locally. All 3,150 BD5 files and all 5,932 files in Rice Leaf
Disease Image Samples decoded successfully; exact duplicates were counted by
SHA-256. Other candidate payloads in the table were not downloaded.

These are source-page checks, not a legal opinion. Verify the current dataset
terms, image provenance, consent, attribution requirements, and suitability
for commercial or research use before use. Add the source, version/DOI,
license text or URL, access date, class definitions, and any restrictions
below when a dataset is cleared:

```text
Dataset:
Version / DOI:
Source URL:
License and permitted uses:
Attribution:
Access date:
Labels and limitations:
Reviewer / evidence:
```

## Exact dataset needed by this project

### Current initial-model dataset inventory

The initial training subset in `datasets/raw` contains 3,486 unique readable
images: Bacterial Leaf Blight 1,326, Brown Spot 1,200, and Rice Blast 960.
All images are 300×300; the source archive's first three folders decoded
successfully. SHA-256 deduplication found no duplicate or cross-class
conflict in the subset. The original source archive and extraction are
preserved. Tungro was not mapped to a project class.

The split contains train 2,324, validation 581, and test 581. Per-class split
counts are recorded in `README.md` and the generated evaluation report.
`datasets/metadata-initial-subset.csv` groups images by the source filename
series. The 19 filename-derived groups are disjoint across the splits, and
there are no exact image-hash duplicates across them. The original source
provides no plant/field IDs; plant-level leakage therefore cannot be ruled
out. The actual proportions are 66.7/16.7/16.7 because the groups are kept
whole.

The remaining 2,177 mapped BD5 files are in
`datasets/candidates/RiceLeafDisease-BD5` and are excluded from this model
until the publisher/archive discrepancy (2,545 reported vs 3,150 extracted)
is resolved. The source claims agricultural label review, but its class counts
and README DOI/version also conflict with the current publisher record.
Nutrient Deficiency, Insect Damage, Water or Environmental Stress, and
Unknown or Other have no verified training examples. Healthy Paddy and
Sheath Blight are also not in the initial model because their only staged
examples are from BD5.

No source provides a complete, independently expert-verified nine-class
dataset. The Mendeley v2 class folders are used only as publisher-labeled
experimental training data, not as expert-confirmed diagnoses. A later
nine-class model requires rights-cleared examples for every class, including
curated Unknown or Other data, and verified plant/field grouping metadata.

The final dataset must contain real, readable paddy-leaf images with
expert-checked labels for all nine model categories: Healthy Paddy, Rice
Blast, Brown Spot, Bacterial Leaf Blight, Sheath Blight, Nutrient Deficiency,
Insect Damage, Water or Environmental Stress, and Unknown or Other. The
`Unknown or Other` class must contain deliberately curated unfamiliar or
out-of-domain examples; it must not be used as a bucket for uncertain labels.

For future training, retain source/version/attribution, label definitions,
expert verification, and plant/field-level group IDs in the metadata file.
Each used category must have independent groups represented in train,
validation, and test. The splitter targets 70/15/15, but group sizes may force
different actual proportions. The current initial model uses filename-derived
source groups only; do not treat these as verified plant/field IDs.

Paddy Doctor remains a candidate only if its authenticated terms permit this
project's intended use and its official labels/counts are inspected. The
official competition data-list endpoint returned HTTP 401 without
authentication, so its rules, reuse permissions, labels, and counts remain
unverified. **User action required:** review and accept/read the competition
rules through the user's own authorized Kaggle account, then provide the
relevant rules/license text and official label/count metadata for review. Do
not share Kaggle credentials. Do not merge or relabel non-equivalent diseases
to force a match. If approved sources do not cover all categories, obtain
rights-cleared, expert-labeled field images for the missing categories before
training or reporting full nine-class metrics.

## Initial subset training and evaluation

The scratch CNN was trained for 15 epochs on CPU (PyTorch `2.14.1+cpu`),
batch size 16, learning rate 0.0005, seed 42. The best validation checkpoint
was selected at epoch 14. It is saved locally at `models/best.pt` and contains
only Rice Blast, Brown Spot, and Bacterial Leaf Blight. The confidence
abstention threshold is 0.3994. At the selected epoch, train loss/accuracy
were 0.3088/88.68%; the full 15-epoch history is in the evaluation report.

| Class | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| Bacterial Leaf Blight | 884 | 221 | 221 | 1,326 |
| Brown Spot | 800 | 200 | 200 | 1,200 |
| Rice Blast | 640 | 160 | 160 | 960 |
| **Total** | **2,324** | **581** | **581** | **3,486** |

| Split | Loss | Accuracy | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|
| Validation | 0.1688 | 95.18% | 95.39% | 94.51% | 94.85% |
| Held-out test | 0.1338 | 96.73% | 96.64% | 96.42% | 96.52% |

Test confusion matrix (rows=true, columns=predicted; order: Rice Blast,
Brown Spot, Bacterial Leaf Blight):

```text
[[149, 2, 9],
 [  5,195, 0],
 [  3, 0,218]]
```

Per-class test precision/recall/F1: Rice Blast 94.90%/93.13%/94.01%
(160 test images); Brown Spot 98.98%/97.50%/98.24% (200); Bacterial Leaf
Blight 96.04%/98.64%/97.32% (221). The complete report and per-epoch history
are in `reports/evaluation.json`.

The held-out groups do not overlap filename-series groups or exact SHA-256
image hashes, but the source provides no plant/field identifiers; biological
leakage cannot be ruled out. The source also does not claim expert label
verification. These same-source results are an initial engineering benchmark,
not independent field accuracy or agronomic validation.

An inference probe exposed a critical open-set failure before the safety
change: among 30 source-labeled examples per class, 29/30 Healthy Paddy, 30/30
Sheath Blight, and 30/30 Tungro images were returned as one of the three
supported diseases. Example API outputs were Healthy Paddy → Bacterial Leaf
Blight at 0.7363 confidence, Sheath Blight → Bacterial Leaf Blight at 0.9937,
and Tungro → Bacterial Leaf Blight at 0.9909. These are source-labeled probe examples, not independently verified ground
truth, but they demonstrate that the confidence/entropy threshold cannot
reject the unsupported classes.

A separate exploratory rejection check used the existing data only: 120
training, 160 validation, and 160 held-out examples per supported class,
plus 118 quality-valid Healthy Paddy and 120 Sheath Blight candidates. For
confidence, entropy, margin, diagonal Mahalanobis, and cosine-distance cutoffs
calibrated to accept 95% of validation examples, held-out supported acceptance
was 93.8–96.3%, while Healthy Paddy rejection was only 0–16.1% and Sheath
Blight rejection only 2.5–5.0%. The candidate labels are not independently
expert-verified; these results are exploratory, not a validated rejection
system. None of the tested cutoffs is adequate to enable safe partial-model
predictions.

The upload checks validate file encoding, dimensions, aspect ratio, brightness,
and blur, but do not identify rice leaves. The existing split contains only
three labeled rice-leaf disease classes and the candidate data contains
source-labeled rice-leaf categories; there is no curated, expert-labeled
non-rice negative set to validate an input-domain detector. Thus a valid image
upload is not evidence that the image depicts a rice leaf, and no reliable
rejection mechanism can be marked ready from the present data.

The backend now separates technical inference readiness from prediction
availability. On checkpoint load, it runs a finite-output tensor smoke check;
`classification_ready=true` means this model forward pass succeeded and does
not claim full class coverage. `class_coverage_complete` reports whether all
canonical classes are present. A subset may be used if a validated rejection
mechanism exists; `prediction_ready` depends on that mechanism, not on all nine
classes. The checkpoint has no such mechanism, so `rejection_ready=false` and
`prediction_ready=false`. Real-image requests still pass through the normal
decoder, quality checks, preprocessing, and model forward pass, but return an
uncertain result with no predicted class or confidence. This behavior does not
alter `models/best.pt`.

Direct inference on one held-out test image from each supported class passed
quality checks and produced finite `(1, 3)` logits. The top outputs matched
their source folder labels: Rice Blast 0.9901, Brown Spot 0.9951, and
Bacterial Leaf Blight 0.9471 confidence. These are sample outputs, not
independent performance estimates. API uploads of those three images and two source-labeled unsupported images
returned HTTP 200 with
`status=uncertain`, `predicted_class=null`, and `confidence=null`; the browser
upload of a real Healthy Paddy candidate also displayed the uncertain result.
After inference, the live health endpoint reported `model_ready=true`,
`classification_ready=true`, `class_coverage_complete=false`,
`rejection_ready=false`, `prediction_ready=false`, and `database_ready=true`.

Image validation rejects malformed images with HTTP 400 and oversized uploads
with HTTP 413. Local loopback API upload timings for the three held-out
supported-class photos ranged from 58.3 to 71.1 ms; these are not production
latency. A 300×300 photo decoded to RGB and the existing preprocessor produced
a finite float32 tensor of shape 3×224×224. Do not interpret these integration
checks or the held-out test-set metrics as real-world accuracy.

The 19 groups make the achieved split proportions 66.7/16.7/16.7 rather than
exactly 70/15/15. CUDA was unavailable; training used the AMD Ryzen 5 7535U
CPU on a 16 GB Windows host. No data beyond the already downloaded archives
was fetched for this continuation.
