# Libraries not needing installation
import os, json
from pathlib import Path

# Libraries needing installation
import pandas as pd
import yaml
from ultralytics import YOLO
from tqdm.auto import tqdm


class AnnotationStandardizer():
    def __init__(self, conf):
        self.conf = conf
        self.trained_model_classes = self.get_trained_model_class_ids()
        self.class_names = self.trained_model_classes | self.locate_new_printer_parts()
        self.annotated_part_folders = sorted([folder for folder in Path(self.conf['shared']['annotations_dir']).iterdir() if folder.is_dir() and (folder / "notes.json").is_file()])


    def get_trained_model_class_ids(self) -> dict:
        """
        Retrieves the class IDs and their corresponding serial numbers from the trained YOLO model.

        Returns:
            dict: Dictionary where the keys are class IDs (int) and the values are serial numbers (str).
        """
        model = YOLO(self.conf['standardization']["trained_model_weights_path"])
        return {class_id: serial_number for class_id, serial_number in sorted(model.names.items())}


    def locate_new_printer_parts(self) -> dict:
        """
        Locates new printer parts from the specified CSV file and assigns them new class IDs.

        Returns:
            dict: Dictionary where the keys are new class IDs (int) and the values are serial numbers (str) for the new printer parts.
        """
        new_parts = pd.read_csv(self.conf['standardization']["new_parts_csv_path"])
        new_serials = new_parts['Serial Part Number']

        known_serials = set(self.trained_model_classes.values())
        next_class_id = max(self.trained_model_classes) + 1
        new_classes = {}

        for serial in new_serials:
            if not serial or serial in known_serials:
                continue

            new_classes[next_class_id] = serial
            known_serials.add(serial)
            next_class_id += 1
        return new_classes


    def update_class_txt(self) -> None:
        """
        Updates the class.txt file with the current mapping of class IDs to serial numbers. If the file already exists and is up to date, it won't be modified.
        """
        content_to_write = ""

        # Retrieve the current mapping of class IDs to serial numbers
        for class_id, class_name in self.class_names.items():
            content_to_write += f"{class_id}: {class_name}\n"

        # Check if the class.txt file already exists and is up to date
        class_txt = Path(self.conf['shared']["class_names_path"])
        if class_txt.is_file() and class_txt.read_text(encoding="utf-8") == content_to_write:
            print("\tclass.txt is already up to date!")
            return

        # Write the updated mapping to class.txt
        with open(self.conf['shared']["class_names_path"], "w") as file:
            file.write(content_to_write)
            print(f"{len(self.class_names)} printer-parts were mapped inside <<{file.name}>>")


    def update_notes_json(self) -> None:
        """
        Updates the notes.json files in each annotated part folder to ensure that the class IDs correspond to the current mapping of class IDs to serial numbers. If a notes.json file is already up to date, it won't be modified.

        Raises:
            ValueError: If a serial number in the notes.json file is not found in the current mapping of class IDs to serial numbers.
            FileNotFoundError: If a notes.json file is not found in an annotated part folder.
        """

        def update_class_id(notes_categories: dict) -> dict:
            if notes_categories['name'] in self.class_names.values():
              # Remap LabelStudio's class ID based on the current mapping of class IDs to serial numbers
              class_id = list(filter(lambda key: self.class_names[key] == notes_categories['name'], self.class_names))[0]
              return {'id': class_id, 'name': notes_categories['name']}
            else:
              raise ValueError(f"Unknown serial number: {notes_categories['name']}")

        # Iterate through each annotated part folder and update the notes.json file
        for annotated_folder in tqdm(self.annotated_part_folders, desc="Remapping notes.json", unit="file"):
            notes_path = annotated_folder / "notes.json"

            # Check if notes.json file exists in the annotated part folder
            if not notes_path.is_file():
               raise FileNotFoundError(f"notes.json file not found in {annotated_folder}. Please ensure that the folder contains a notes.json file.")

            # Read created notes.json file by LabelStudio
            with notes_path.open(encoding="utf-8") as file:
                data = json.load(file)

            categories = data['categories']
            if all(self.class_names.get(category["id"]) == category["name"] for category in categories):
                print(f"\t{annotated_folder.name}/notes.json is already up to date!")
                continue

            if not categories:
                tqdm.write(f"{annotated_folder.name}: skipped (empty categories)")
                continue

            # Remap LabelStudio's class IDs based on the current mapping of class IDs to serial numbers
            data['categories'] = [update_class_id(category) for category in data['categories']]

            # Write the updated notes.json file
            with open(annotated_folder / "notes.json", "w") as file:
                file.write(json.dumps(data, indent=3))


    def update_label_folders(self) -> None:
        """
        Updates the txt files in each annotated part folder to ensure that the class IDs correspond to the current mapping of class IDs to serial numbers. If a txt file is already up to date, it won't be modified.
        """
        for annotated_folder in tqdm(self.annotated_part_folders, desc="Iterating though label folders", unit="folder"):
            labels = [entry for entry in (annotated_folder / "labels").iterdir() if entry.is_file() and entry.name.endswith(".txt")]

            for label in tqdm(labels, desc=f"Remapping label.txt for {annotated_folder.name}", unit="file"):
                # Retrieve actual class IDs from notes.json
                with open(annotated_folder / "notes.json", "r") as file:
                    data = json.load(file)
                    classes = {str(index): str(label['id']) for index, label in enumerate(data['categories'])}

                # Remap txt file's class IDs based on the current mapping of class IDs to serial numbers
                data_to_update = ""
                is_up_to_date = False
                with open(label, "r") as file:
                    for current_mapping in file:
                        old_class_id, coordinates = current_mapping.split(maxsplit=1)
                        if old_class_id not in classes.keys():
                            is_up_to_date = True
                            break

                    new_mapping = f"{classes[old_class_id]} {coordinates}"
                    data_to_update += new_mapping

                if is_up_to_date:
                    print(f"\t{annotated_folder.name}/labels is already up to date!")
                    break

                # Update the txt file with the new mapping
                with open(label, "w") as file:
                    file.write(data_to_update)


    def standardize_annotations(self):
      self.update_class_txt()
      self.update_notes_json()
      self.update_label_folders()


if __name__ == "__main__":
  CONF_DIR = "/path/to/your/config.yaml"  # Replace with path to your configuration file

  with open(CONF_DIR, 'r') as file:
      config = yaml.safe_load(file)

  standardizer = AnnotationStandardizer(conf=config)
  standardizer.standardize_annotations()