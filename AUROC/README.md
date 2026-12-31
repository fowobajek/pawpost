# Reproducing the portrait model

## Evaluate the submitted weights

The [notebook](../PawPost.ipynb) is the shortest path. It reads a frozen network, rebuilds the split, calibrates the comparisons, evaluates both photo collections and checks the gift arithmetic using CPU only. It also checks the fixed browser patterns. On Kaggle, attach the AI Fur Good data and enable internet so the notebook can retrieve the pinned model. The SHA-256 check runs before the first image is loaded. On a local machine the repository already contains this model. Start the notebook from the project root.

## Repeat the training study

This optional path starts from three public checkpoints. It uses only the labeled Pawpularity data for training and development. The second collection is reserved for testing. All intermediate images, embeddings, fitted heads and predictions stay in the ignored `private/` directory. Keep that folder and `data/` out of releases. Allow tens of GB of working space. The reported training used an Apple Silicon Mac with MPS. Training on another device or software version can change the selected epoch and metrics.

Download the authorized data from [AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) after accepting its rules. Use the extracted `petfinder-pawpularity-score` folder with `train.csv` and `train/` plus `petfinder-adoption-prediction` with `train/train.csv` and `train_images/` under `data/`. Alternatively set `PAW_DATA` and `PAW_LISTINGS` to those two directories. If you have the individual training archives, `python analysis/prepare.py path/to/pawpularity.zip` and `python analysis/prepare_listings.py path/to/adoption.zip` prepare these paths.

Run commands from the repository root in a fresh checkout. Use Python 3.12 and Node 20 or newer. The exact local Python package versions are in [requirements.txt](requirements.txt).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r AUROC/requirements.txt matplotlib
mkdir -p private/lift/weights
```

Place these public pretrained files under `private/lift/weights/`. Every loader verifies the expected digest before using the file. No model-hub Python code is imported.

| Model | Local filename | SHA-256 |
| --- | --- | --- |
| [Torchvision MobileNetV3 Small](https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth) | `mobilenet_v3_small-047dcff4.pth` | `047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f` |
| [Torchvision MobileNetV3 Large V2](https://download.pytorch.org/models/mobilenet_v3_large-5c1a4163.pth) | `mobilenet_v3_large-5c1a4163.pth` | `5c1a416349c4cf298f2a6a5e2600ed0ee55e604713578f5e74e6bc8bcaef7997` |
| [Meta DINOv2 Small](https://huggingface.co/facebook/dinov2-small/resolve/main/model.safetensors) | `dinov2-small.safetensors` | `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1` |

### Training, validation and selection

```sh
python -Bu AUROC/checks.py
python -Bu AUROC/data.py
python -Bu AUROC/features.py images-320 mobile-224 dino-224 dino-336
python -Bu AUROC/check_features.py
python -Bu AUROC/study.py head:mobile-224 head:dino-224 head:dino-336 teachers
python -Bu AUROC/study.py first export:first guided export:guided
python -Bu AUROC/study.py factor export:factor large export:large
python -Bu AUROC/freeze.py first guided factor large
```

The split uses connected components on the original 96-pixel grid. It checks exact tiles and 63-bit perceptual hashes including horizontal reflection. A distance of at most six creates a link. Hashing each component’s first image ID gives a deterministic split. This can miss different pictures of the same pet. The test aggregate for the previous prototype was already known. The current development loop only scores training and validation images until the lock.


The two DINOv2 resolutions provide out-of-fold soft targets. The selected model, `large-base06-q9`, has one 320-pixel pass, a conditional classification head and a mix of 8-bit and 16-bit filters. `q9` is the name of the mixed export. Selection ranks eligible exports on validation only under the size and distortion rules in [Plan.md](Plan.md). Model JSON and the static app contain a single fitted network. The browser has no teacher dependency.

The [aggregate selection log](Selection.json) is a projection of the original lock. It omits auxiliary fitted heads, other parameters and filesystem details. The frozen weights support exact deployment checks. The public training script omits the private prototype comparison and writes each new decision to `private/lift/Selection.json` and its candidate to `private/lift/locked/candidate.json`. It never replaces the released model. Repeating a search on an existing test set cannot provide a new independent estimate.

To verify both browser paths, run `node tests/model.test.cjs` from the repository root. To rebuild the offline file, run `python analysis/bundle.py`. The optional `python AUROC/simd.py` regenerates the embedded SIMD operators if you edit them. Then rebuild the file to refresh the script fingerprints.
