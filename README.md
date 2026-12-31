# PawPost · A postcard for the next rescue

PawPost helps families turn pet photos into a free postcard for a foster carer. The browser proposes a single clear portrait when one stands out. Families can choose another picture or switch suggestions off. The optional digital stamp and matching wallpaper demonstrate a shelter gift. Both shelters are fictional and **no money changes hands**.

This research prototype is for [PetFinder.my – AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good). It uses the two historical training datasets made available with the competition.

## Model release

[Download the frozen browser model](AUROC/models/PawPost.json) · [Attribution and licenses](NOTICE.md)

| File | SHA-256 |
| --- | --- |
| `PawPost.json` | `24a1ae0ecf17d375345bf6baeb05a3591579f6aa3bb1ce4234567e8db7f30dc3` |

The JSON contains one fine-tuned, mixed-precision MobileNetV3-Large network, nine calibration pairs and the decision thresholds. It takes 320 × 320 RGB samples of the complete frame. It suggests a photo when its score reaches 0.50 and leads the runner-up by at least 0.15. The score concerns a single, near-front pet portrait with a visible eye and no marked blur. It cannot tell which pet will be adopted or whether someone will give.

The competition photos, metadata, per-photo outputs and development checkpoints are excluded. Obtain the data from [Kaggle](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) under its rules.
