## Quick Setup

> [!WARNING]
> `generate_dataset.py` must be run after `standardize_annotations.py` if annotations and dataset configuration files are not prepared manually!

### 1. Install dependencies
```
pip install -r requirements.txt
```

### 2. Edit `dataset_configuration.yaml`
```
generation:
  output_dir: /path/to/output/directory
  split:
    train: 0.7
    test: 0.15
    val: 0.15
  trained_classes_dataset: /path/to/trained/classes/dataset
shared:
  annotations_dir: /path/to/annotations/directory
  class_names_path: /path/to/class/names/file.txt
standardization:
  new_parts_csv_path: /path/to/new/parts/csv/file.csv
  trained_model_weights_path: /path/to/trained/model/weights/best.pt
```

### 3. Locate `dataset_configuration.yaml` and insert its file path to each script
```
line 165 <<standardize_annotations.py>> / line 358 <<generate_dataset.py>>

CONF_DIR = "/path/to/your/config.yaml"  # Replace with path to your configuration file
```

## Scripts workflow details

### `standardize_annotations.py`
1. Load the existing YOLO model's mapping of class IDs to printer-part serial numbers.
2. Read the `Serial Part Number` column from `printer-parts-metadata.csv` and compare each entry with the model's mapping.
3. Keep the class ID for each known part. Assign consecutive IDs to new parts, starting one above the highest existing ID.
4. Write the complete class ID and serial number mapping to `class.txt`.
5. Match each class in the Label Studio export to its serial number in `class.txt`, then write the corresponding YOLO class ID into each annotation.

### `generate_dataset.py`
1. Load the existing dataset splits and collect the newly standardized image–label pairs.
2. Group the new frames by printer part and source recording.
3. Assign whole recordings to the training, validation, and test splits, aiming for a 70/15/15 distribution. Keeping each recording in one split prevents frames from the same video from appearing in multiple splits.
4. Copy each image and its matching label file into the corresponding split directories, such as `images/train/` and `labels/train/`.
5. Generate `data.yaml` with the dataset root, the paths to all three splits, the class count, and the class names from `class.txt`.

> [!IMPORTANT]
> Recording IDs and printer-part names are looked up by the filename. If the filenames do not match the example provided below, the code will not work.

### How the code retrieves Recording Ids and Part Names
```
Two frame inputs:
    0a849716-5PN62-67001-0003-53bf6f9a-cbb0-11f1-87af-0242ac1c000c.jpg
    0d8c4540-5PN62-67001-0007-6b7d36a8-cbb0-11f1-873e-0242ac1c000c.jpg

Template for matching recording IDs in filename:
    RECORDING_SUFFIX = re.compile(
        r"-(?P<recording_id>[0-9]{4})-"                   # Recording ID (e.g., -0001- or -0012-)
        r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$",  # Part number (e.g., -5PN62-67001- or -W9075-67001-)
        re.IGNORECASE,
    )

Output:
    {
      "5PN62-67001": {
                        "0003": ["0a849716-5PN62-67001-0003-53bf6f9a-cbb0-11f1-87af-0242ac1c000c"],
                        "0007": ["0d8c4540-5PN62-67001-0007-6b7d36a8-cbb0-11f1-873e-0242ac1c000c"]
                      }
    }
```
