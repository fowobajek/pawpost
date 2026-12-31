# PawPost · A postcard for the next rescue

[Open the app](https://fowobajek.github.io/pawpost/) · [Watch the 2:46 demo](https://youtu.be/ox3yakbNbzM) · [Run the Kaggle notebook](https://www.kaggle.com/code/fowobajek/pawpost-which-photo-deserves-the-star) · [Read the transcript](media/Transcript.md)

A family sends a free thank-you postcard to the person who fostered their pet. An optional simulated shelter gift adds a gold paw stamp and a phone wallpaper. Both shelters are fictional. **No money changes hands.** Built for [PetFinder.my – AI Fur Good](https://www.kaggle.com/competitions/petfinder-ai-fur-good).

[![The PawPost editor suggests Kaya’s second portrait and previews her thank-you postcard](media/PawPost.jpg)](https://fowobajek.github.io/pawpost/)

## A one-minute test

1. Open the [live editor](https://fowobajek.github.io/pawpost/). Try Milo and Pepper, or select all three [Kaya images](media/try/) in filename order. A star is the model’s suggestion. The check mark is your choice. Pepper’s top two pictures are too close to call.
2. Open **Why? → Compare cards**. Inspect focus, choose a photo, change the note or switch to Bahasa Melayu. Save a free PNG. To start without suggestions use the [manual editor](https://fowobajek.github.io/pawpost/#manual).
3. Try a simulated RM20 gift, decline it, retry and confirm. Replay the confirmation from **Gift log** and refund once. The processing fee remains in the estimate. No account or payment details are required.

The model, editing, export and gift simulation run on-device. The page has a policy blocking outbound app connections. The host serves static files and can receive ordinary web requests. The editor sends no selected photos or messages to a server. A shared invitation carries only a fictional cause. Review visible details in your image before sharing an exported card.

## What the model did

The [successful Kaggle run](https://www.kaggle.com/code/fowobajek/pawpost-which-photo-deserves-the-star?scriptVersionId=391163572) used the same exported network as the app. It verified the model hash and rebuilt the evaluation on both historical datasets. Only the single improved network is distributed.

| Evaluation | Result | Interpretation |
| --- | ---: | --- |
| 1,504 held-out photos | **0.931 AUROC** (95% interval 0.917–0.944) | Ranking for one pet with a near-front face, a visible eye and no marked blur. Logistic regression scored 0.594. |
| 500 triples from different profiles | **161 of 177** suggestions qualified | 91.0% versus 51.4% by random choice on those same sets. The app abstained on 323 triples. |
| 5,632 separate single-pet listings | **1,150 of 2,194** suggestions matched the recorded cover | 52.4% versus 33.3% by chance. The first upload could have been the cover by default. |
| 8 synthetic test patterns | **72 of 72** scores agreed within 0.00005 | [Check your device](https://fowobajek.github.io/pawpost/#check) without sharing any photos. |

The network predicts a framing criterion from pixels. It cannot measure a family’s favorite memory, an animal’s prospects or a donor’s willingness to give. The same test benchmark was used for earlier development, so an independent prospective study is still needed. The score cutoff alone accepted 35 of 97 blurred pictures. The manual check matters.

**Why one pass?** The best eligible validation AUROC was 0.9319 with a second mirrored view of the same network. One view scored 0.9302 at half the multiply-accumulates. Under our [selection rule](AUROC/Plan.md), the 0.0017 difference favored one pass. The model was then locked and evaluated. The [validation log](AUROC/Selection.json) records the candidates. The [training recipe](AUROC/README.md) explains the DINOv2 guidance, conditional head and mixed precision.

| Released model | Value |
| --- | --- |
| [PawPost.json](AUROC/models/PawPost.json) | MobileNetV3-Large, 2,974,167 parameters, 320 × 320 RGB, 3.19 MB gzip |
| SHA-256 | `24a1ae0ecf17d375345bf6baeb05a3591579f6aa3bb1ce4234567e8db7f30dc3` |
| Star decision | At least two pictures, top score ≥ 0.50 and lead ≥ 0.15. Otherwise keep the first picture. |

## Run the app and tests

From the repository root with Python 3.12 and Node 20 or later, run the following commands. The browser files need no package install. The first command builds a standalone HTML file you can open offline. The last starts the static site at [localhost](http://127.0.0.1:8000/).

```sh
python3 analysis/bundle.py
node tests/model.test.cjs
node tests/photos.test.cjs
node tests/gifts.test.cjs
python3 -m unittest discover -s tests
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Run [PawPost.ipynb](PawPost.ipynb) on Kaggle with the official [competition inputs](https://www.kaggle.com/competitions/petfinder-ai-fur-good/data) and internet enabled for a single pinned, hash-checked download. The notebook rebuilds the split, fits simple alternatives, evaluates the network, resamples related observations together and checks the budget. The [training guide](AUROC/README.md) also explains how to work locally. No competition photos, individual records, embeddings or per-photo predictions are included.

## Would a shelter benefit?

Ten RM20 gifts from 1,000 visitors would leave RM186.50 after assumed processing fees and RM141.50 after an additional RM45 reserve for support and hosting. Eight direct gifts with no new overhead would leave RM149.20. The same audience could therefore give more through a simpler appeal. The [funding assumptions](notes/Funding.md) and [proposed trial](notes/Pilot.md) explain what would change that decision.

Try the [monthly budget](https://fowobajek.github.io/pawpost/#budget) and the [settlement exercise](https://fowobajek.github.io/pawpost/#settlement). In the second, misroute RM1 while keeping the overall total unchanged. The individual shelter checks detect the mismatch. The separate [offline ledger](settlement/) tests fictional events only. A real gift program would need a verified partner, authorized payment processing, reconciliation and privacy review.

[Credits and third-party notices](NOTICE.md) · [MIT source license](LICENSE) · [English captions](media/PawPost-en.srt)
