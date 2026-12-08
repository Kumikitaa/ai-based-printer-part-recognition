# Libraries not needing installation
import os, glob, re, json, math, shutil, random
from pathlib import Path
from itertools import combinations

# Libraries needing installation
import matplotlib.pyplot as plt
import yaml
from tqdm.auto import tqdm


# Template for matching recording IDs in filenames
RECORDING_SUFFIX = re.compile(
    r"-(?P<recording_id>[0-9]{4})-"                   # Recording ID (e.g., -0001- or -0012-)
    r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$",  # Part number (e.g., -5PN62-67001- or -W9075-67001-)
    re.IGNORECASE,
)


class DatasetGenerator: 
    def __init__(self, conf):
        self.conf = conf
        self.new_annotations = self.get_new_annotations()


    # RETRIEVE NEW ANNOTATIONS FROM THE ANNOTATIONS DIRECTORY
    # !!! SAVES FILENAMES WITHOUT EXTENSIONS !!!
    def get_new_annotations(self) -> dict:
        """
        Retrieves new annotations from the specified annotations directory and organizes them into a dictionary.
        
        Returns:
            dict: Dictionary where the keys are part folder names and the values are dictionaries containing recording IDs as keys and lists of frame filenames (without extensions) as values.
        """
        source_dir = Path(self.conf["shared"]["annotations_dir"])
        annotated_frames = {}

        for part_folder in tqdm(sorted(source_dir.iterdir()), desc="Retrieving new annotations", unit="folder"):
            images_dir = part_folder / "images"
            if not images_dir.is_dir():
                continue

            recordings = {}

            for image in images_dir.iterdir():
                if not image.is_file():
                    continue

                # Extract the recording ID from the image filename using the RECORDING_SUFFIX regex pattern
                stem = image.stem
                match = RECORDING_SUFFIX.search(stem)  # Search for the recording ID in the image filename
                if match is None:
                    raise ValueError(f"Cannot identify the recording ID in {image}")

                recording_id = match["recording_id"]
                recordings.setdefault(recording_id, []).append(image.stem)  # Save the image filename (without extension) in the recordings dictionary under the corresponding recording ID

            # Save the recordings dictionary for the current part folder in the annotated_frames dictionary if there are any recordings found
            if recordings:
                annotated_frames[part_folder.name] = dict(recordings)

        return annotated_frames


    # FIND THE BEST SUITED CASE FOR DATASET SPLITS
    def pick_test_val_ids(self, part_frames) -> tuple[list[str], list[str]]:
        """
        Determines the best suited case for dataset splits based on the number of recordings and specified ratios.

        Parameters:
            part_frames (dict): Dictionary containing the frames for a specific part. The keys are recording IDs, and the values are lists of frame filenames (without extensions).
        
        Returns:
            val_ids, test_ids (tuple): Tuple containing two lists: val_ids (recording IDs for the validation set) and test_ids (recording IDs for the test set).
        """
        ratios = self.conf['generation']["split"]
        train_ratio, test_ratio, val_ratio = ratios["train"], ratios["test"], ratios["val"]

        video_ids = sorted(part_frames)
        n = len(video_ids)

        # Calculate the number of recordings for each split based on the specified ratios
        # It ensures that there is at least one recording in the training set and at least one recording in the holdout set (test + validation)
        n_train = max(1, min(round(n * train_ratio), n - 2))
        n_holdout = n - n_train  # Number of recordings for test and validation sets combined

        # If the test and validation ratios are equal, split the holdout recordings evenly between them
        if test_ratio == val_ratio:
            n_val = n_holdout // 2
        # In other case, calculate the number of recordings for the validation set based on the specified ratios, ensuring that there is at least one recording in the validation set and at least one recording in the test set
        else:
            val_share = val_ratio / (test_ratio + val_ratio)
            n_val = max(1, min(round(n_holdout * val_share), n_holdout - 1))

        counts = {video_id: len(images) for video_id, images in part_frames.items()}  # Count the number of frames for each recording ID
        id_numbers = {video_id: int(video_id) for video_id in video_ids}  # Convert recording IDs to integers for comparison

        # Calculate the total number of frames and the target number of frames for each split based on the specified ratios
        total = sum(counts.values())
        target_train = total * train_ratio
        target_test = total * test_ratio
        target_val = total * val_ratio

        best_score = float("inf")  # Best score for the current split
        best_split = None          # Best split for the current split

        # Iterate through all combinations of holdout recordings (test + validation) and evaluate the score based on the number of frames in each split
        for group in combinations(video_ids, n_holdout):
            # If any two recordings in the holdout group are consecutive (i.e., their recording IDs differ by less than 2), skip this combination to avoid having consecutive recordings in the holdout set
            if any(id_numbers[b] - id_numbers[a] < 2 for a, b in zip(group, group[1:])):
                continue

            holdout_frames = sum(counts[i] for i in group)    # Total number of frames in the holdout recordings (test + validation)
            train_frames = total - holdout_frames             # Number of frames in the training set based on the holdout recordings
            train_error = (train_frames - target_train) ** 2  # Squared error for the training set based on the target number of frames

            # If the training error is greater than or equal to the best score found so far, skip this combination to avoid unnecessary calculations
            if train_error >= best_score:
                continue

            # Iterate through all combinations of validation recordings within the holdout group and evaluate the score based on the number of frames in each split
            for val_ids in combinations(group, n_val):
                val_frames = sum(counts[i] for i in val_ids)
                test_frames = holdout_frames - val_frames

                # Calculate the score for the current split based on the squared errors for the training, test, and validation sets
                score = (train_error + (test_frames - target_test) ** 2 + (val_frames - target_val) ** 2)

                # If the score for the current split is better than the best score found so far, update the best score and best split
                if score < best_score:
                    best_score = score
                    best_split = group, val_ids, val_frames, test_frames

        # If no valid split is found that satisfies the recording constraints (i.e., no combination of holdout recordings avoids consecutive recordings), raise a ValueError indicating that no split satisfies the recording constraints
        if best_split is None:
            raise ValueError("No split satisfies the recording constraints.")

        # Distribute the recordings in the best split into validation and test sets based on the best combination found
        group, val_ids, val_frames, test_frames = best_split
        val_set = set(val_ids)
        test_ids = [i for i in group if i not in val_set]
        val_ids = list(val_ids)

        # If the test and validation ratios are equal and the number of frames in the validation set is greater than the number of frames in the test set, swap the validation and test sets to ensure that the validation set has fewer frames than the test set
        # I place validation set higher than test set because we want to have more frames in the test set for better evaluation of the model's performance
        if test_ratio == val_ratio and val_frames > test_frames:
            val_ids, test_ids = test_ids, val_ids

        return val_ids, test_ids


    # SPLIT DATASET INTO TRAIN, TEST, AND VALIDATION SETS
    def split_dataset(self) -> dict:
        """
        Splits the dataset into training, testing, and validation sets based on the specified ratios and recording constraints.

        Returns:
            dict: Dictionary where the keys are part names and the values are tuples containing three lists
        """
        splits = {}

        for part_id, frames in self.new_annotations.items():
            video_ids = sorted(frames)
            n = len(video_ids)

            # Find the best suited case for dataset splits based on the number of recordings
            # Terminate if there are no recordings for the current part
            if n == 0:
                raise ValueError(f"Part {part_id} has no frames!")

            # If there is only one recording, assign it to the training set and leave the test and validation sets empty
            if n == 1:
                splits[part_id] = (video_ids, [], [])
                continue

            # If there are four or more recordings, use the pick_test_val_ids method to determine the best split for test and validation sets
            if n >= 4:
                val_ids, test_ids = self.pick_test_val_ids(frames)

            # If there are two or three recordings, assign one recording to the test set and leave the validation set empty
            else:
                target = 0.30 * sum(len(images) for images in frames.values())
                holdout_id = min(video_ids, key=lambda i: abs(len(frames[i]) - target))
                test_ids = [holdout_id]
                val_ids = []

            # Create the training set by excluding the recordings assigned to the test and validation sets
            held_out = set(test_ids) | set(val_ids)
            train_ids = [i for i in video_ids if i not in held_out]
            splits[part_id] = (train_ids, test_ids, val_ids)

        return splits


    # PLOT DATASET DISTRIBUTION
    def visualize_frame_balance(self, splits) -> None:
        """
        Visualizes the distribution of frames across train, test, and validation splits for each part.
        
        Parameters:
            splits (dict): Dictionary containing the dataset splits for each part. The keys are part names, and the values are tuples of (train_ids, test_ids, val_ids).
        """

        def plot_balance(part_name, frames, split_ids) -> None:
            train_ids, test_ids, val_ids = split_ids
            groups = [train_ids, test_ids, val_ids]
            counts = [sum(len(frames[i]) for i in ids) for ids in groups]
            total = sum(counts)

            labels = []
            for ids, count in zip(groups, counts):
                percentage = 100 * count / total if total else 0
                unit = "recording" if len(ids) == 1 else "recordings"
                label = f"{len(ids)} {unit} - {count} frames ({percentage:.1f}%)"

                if ids:
                    recording_ids = " ".join(ids)
                    label += f"\n{recording_ids}"

                labels.append(label)

            fig, ax = plt.subplots(figsize=(12, 2.5))

            bars = ax.barh(["Train", "Test", "Val"], counts, height=0.5)

            ax.set_title(f"{part_name} ({total} frames in total)")
            ax.bar_label(bars, labels=labels, padding=2)
            ax.set_xlim(0, max(max(counts), 1) * 2)
            ax.invert_yaxis()
            ax.set_xlabel("Number of frames")

            plt.show()
            plt.close(fig)

        if splits is None:
            splits = self.split_dataset()

        for part_name, split_ids in sorted(splits.items(), key=lambda item: int(item[0].rsplit("_", 1)[1])):
            plot_balance(part_name, self.new_annotations[part_name], split_ids)


    # COPY DATASET SPLITS INTO OUTPUT DIRECTORY AND CREATE data.yaml
    def create_dataset(self, splits) -> dict:
        """
        Copies the generated dataset splits into the output directory,
        creating the necessary folders and a data.yaml configuration file.

        Parameters:
            splits (dict): Dictionary containing the dataset splits for each part. The keys are part names, and the values are tuples of (train_ids, test_ids, val_ids).
        
        Returns:
            dict: Dictionary containing the counts of copied files for each split (train, test, val).
        """
        source_dir = Path(self.conf['shared']['annotations_dir'])
        dataset_dir = Path(self.conf['generation']['output_dir'])

        # split_dataset() returns (train_ids, test_ids, val_ids) in this order
        split_names = ("train", "test", "val")
        counts = dict.fromkeys(split_names, 0)

        # Terminate if the splits are not provided, and generate them
        if splits is None:
            splits = self.split_dataset()

        # Calculate total frames for tqdm progress bar
        total_frames = sum(
            len(self.new_annotations[part_name][recording_id])
            for part_name, split_ids in splits.items()  # Iterate through Parts and Recording splits
            for recording_ids in split_ids              # Iterate through Recording ID lists for each split
            for recording_id in recording_ids           # Iterate through each Recording ID
        )

        # Start copying files
        # It creates 2 folders: images and labels, each containing train, test, and val subfolders
        with tqdm(total=(total_frames * 2), desc="Copying dataset", unit="file") as progress:
            # Iterate through each part and its corresponding split IDs
            for part_name, split_ids in splits.items():
                part_frames = self.new_annotations[part_name]      # Frames for the current part
                source_images = source_dir / part_name / "images"  # Path to images
                source_labels = source_dir / part_name / "labels"  # Path to labels

                # Iterate through each split (train, test, val) and their corresponding recording IDs
                for split_name, recording_ids in zip(split_names, split_ids, strict=True):
                    # Terminate if there are no recording IDs for the current split
                    if not recording_ids:
                        continue

                    dest_images = dataset_dir / "images" / split_name
                    dest_labels = dataset_dir / "labels" / split_name

                    dest_images.mkdir(parents=True, exist_ok=True)
                    dest_labels.mkdir(parents=True, exist_ok=True)

                    for recording_id in recording_ids:
                        for stem in part_frames[recording_id]:
                            shutil.copy2(source_images / f"{stem}.jpg", dest_images  / f"{stem}.jpg")
                            shutil.copy2(source_labels / f"{stem}.txt", dest_labels  / f"{stem}.txt")
                            counts[split_name] += 2
                            progress.update(2)

        # Create data.yaml configuration file
        names = yaml.safe_load(Path(self.conf['shared']['class_names_path']).read_text(encoding="utf-8"))
        data_to_add = {
            'path': str(dataset_dir.resolve()),
            'train': "images/train",
            'test': "images/test",
            'val': "images/val",
            'nc': len(names),
            'names': names
        }
        with open(dataset_dir / "data.yaml", 'w') as file:
            yaml.dump(data_to_add, file, sort_keys=False, allow_unicode=True)

        # Merge the new dataset with the trained classes dataset if specified
        trained_classes_dataset = self.conf['generation']['trained_classes_dataset']
        
        # Terminate if the trained classes dataset directory does not exist
        if trained_classes_dataset:
            trained_classes_dataset = Path(trained_classes_dataset)
            if not trained_classes_dataset.is_dir():
                raise ValueError(f"Trained classes dataset directory does not exist: {trained_classes_dataset}")

        # Calculate total trained frames for tqdm progress bar
        total_trained_frames = sum(
            len(list((Path(trained_classes_dataset) / "images" / split_name).glob("*.jpg")))
            for split_name in split_names
        )

        # Start copying files
        # It copies images and labels from trained dataset into newly generated dataset
        with tqdm(total=(total_trained_frames * 2), desc="Merging trained classes dataset", unit="file") as progress:
            for split_name in split_names:
                source_images = trained_classes_dataset / "images" / split_name
                source_labels = trained_classes_dataset / "labels" / split_name

                dest_images = dataset_dir / "images" / split_name
                dest_labels = dataset_dir / "labels" / split_name

                for image_file in source_images.iterdir():
                    if image_file.suffix.lower() == ".jpg":
                        stem = image_file.stem
                        shutil.copy2(image_file, dest_images / f"{stem}.jpg")
                        shutil.copy2(source_labels / f"{stem}.txt", dest_labels / f"{stem}.txt")
                        counts[split_name] += 2
                        progress.update(2)

        return counts


    # FULL PIPELINE
    def generate_dataset(self) -> None:
        splits = self.split_dataset()
        self.visualize_frame_balance(splits=splits)
        self.create_dataset(splits=splits)


if __name__ == "__main__":
    CONF_DIR = "/path/to/your/config.yaml"  # Replace with path to your configuration file

    with open(CONF_DIR, 'r') as file:
        config = yaml.safe_load(file)

    DG = DatasetGenerator(conf=config)
    DG.generate_dataset()