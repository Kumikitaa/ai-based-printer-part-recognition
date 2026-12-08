## Dataset configuration files

### `printer-parts-metadata.csv`
The file lists the printer parts that will be added to the dataset. 
The `Serial Part Number` column is required because `standardize_annotations.py` uses it to identify each part and map it to `class.txt`. 
The optional `Part No.` and `Part Description` columns make the list easier to review, so the developers decide for themselves whether to include them or not.

### How `printer-parts-metadata.csv` looks like
| Part No. | Serial Part Number | Part Description                           |
|----------|--------------------|--------------------------------------------|
| 1        | 5PN62-67001        | SVC_HP LaserJet Fuser 220V Kit             |
| 2        | W9075-67001        | SVC_HP LaserJet CYM Managed Imaging Drum   |
| 3        | W9074-67001        | SVC_HP LaserJet Black Managed Imaging Drum |
| ...      | ...                | ...                                        |

### `class.txt`
The file maps each zero-based YOLO class ID to a printer-part serial number. 

`standardize_annotations.py` creates this mapping from the trained model’s existing classes and the serial numbers listed in `printer-parts-metadata.csv`. 
Existing parts keep their class IDs, while each new part receives the next available ID, starting one above the highest existing ID. 

`generate_dataset.py` uses the same mapping to create `names` in `data.yaml`. 
For example, a YOLO annotation whose first value is `0` refers to part `5PN77-67001` in the mapping below. 

For more details regarding remapping, please review [scripts/data_prepartions](https://github.com/Kumikitaa/ai-based-printer-part-recognition/tree/main/scripts/data_preparation) project folder.

> [!IMPORTANT]
> The script uses this mapping to convert class IDs from Label Studio exports into the IDs used for training. If you don't use Label Studio as your primary annotation tool, you might consider different approach.

### How `class.txt` looks like
```
0: 5PN77-67001
1: W9078-67001
2: W9077-67001
3: 6SB85-67001
...
```

### `data.yaml`
`generate_dataset.py` creates `data.yaml` for Ultralytics YOLO training. 
The `path` field sets the dataset root, and `train`, `val`, and `test` identify the image directories relative to that root. 
The `nc` field gives the total number of classes, and `names` lists the serial number assigned to each class ID.

The example shows the first four entries in an 86-class configuration. The complete file includes IDs `0` through `85`.

### How `data.yaml` looks like
```
path: /workspace/shared/Dataset_Versions/Dataset_v2
train: images/train
test: images/test
val: images/val
nc: 86
names:
  0: 5PN77-67001
  1: W9078-67001
  2: W9077-67001
  3: 6SB85-67001
  ...
```
