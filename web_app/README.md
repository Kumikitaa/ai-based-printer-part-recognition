## Overview

Kamero is a web-based AI application designed to assist service
engineers in identifying printer components from photographs.

The system uses a trained YOLO object detection model to locate
and identify printer parts, retrieves component information from
a database, and presents recognition results through an
interactive web interface.

### Features

- AI-based printer part recognition
- Printer model-specific detection
- Bounding box visualization
- Part descriptions and confidence scores
- Recognition retry using additional photographs
- Searchable printer parts catalogue
- Recognition history
- Export of recognition results in PNG, JSON, and CSV formats

### Supported Printer Models

- HP E877
- HP E786
- HP E731

## Setup

### Step 1. Clone the Repository

```bash
git clone https://github.com/Kumikitaa/ai-based-printer-part-recognition.git
cd ai-based-printer-part-recognition/web_app/backend
```

### Step 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

### Step 3. Install Dependencies

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

The application uses the following dependencies:

| Dependency | Purpose |
|------------|---------|
| FastAPI | Backend API development |
| Uvicorn | ASGI web server |
| SQLAlchemy | Database management |
| aiosqlite | Asynchronous SQLite operations |
| Ultralytics | YOLO model inference |
| Pillow | Image processing and validation |
| pandas | Dataset processing |
| openpyxl | Excel file processing |
| python-multipart | Image upload processing |

### Step 4. Verify the Model Weights

The trained YOLO detection model is included in the repository.

Ensure that the following file exists:

```text
ai-based-printer-part-recognition/models/best.pt
```

### Step 5. Configure the Database

The repository contains a pre-populated SQLite database:

```text
web_app/backend/database/PrinterPartCatalogue.db
```

Make sure the directory name in `database.py` matches the actual
database directory name.

The existing database contains printer models, printer parts,
and their compatibility information.

## 3. Running the Application

Make sure that the virtual environment is activated and the
current working directory is `web_app/backend`.

Start the FastAPI server:

```bash
python -m uvicorn app:app
```

Once the server has successfully started, open the following
address created by deafult in a web browser:

http://127.0.0.1:8000

The frontend is automatically served by the FastAPI backend.

To stop the server, press `Ctrl+C` in the terminal.

## How to Use

### Printer Part Recognition

1. Open the **Recognize** tab.
2. Select a supported printer model.
3. Upload a photograph using drag-and-drop, file selection,
   or the camera option on supported devices.
4. Click **Start recognition**.
5. Wait for the AI model to process the image.
6. Review the detected printer parts.

Recognition results include:

- Bounding boxes around detected components
- Part numbers
- Part descriptions
- Detection confidence scores
- Printer model compatibility

#### Image Requirements

| Parameter | Requirement |
|-----------|-------------|
| Supported formats | JPEG, PNG |
| Maximum file size | 10 MB |
| Maximum pixel count (backend) | 20 megapixels |

### Retry Recognition

Parts with a detection confidence below 60% are marked as
low-confidence predictions.

To improve the recognition result:

1. Select a low-confidence detection.
2. Click **Retry recognition**.
3. Upload another photograph of the same physical component.
4. Review the new detection results.
5. Select the matching component using the
   **This is the same physical part** button.

The original detection's displayed confidence is updated if
the associated prediction has a higher confidence score.

A recognition session supports up to four images, including
the original photograph.

### Parts Catalogue

Open the **Parts catalogue** tab to browse registered
printer components.

The catalogue allows users to:

- Search by part number or description.
- Filter components by printer model.
- View printer model compatibility.
- Navigate through catalogue results.

### Export Recognition Results

After completing recognition, click
**Download results (.zip)**.

The downloaded archive contains:

| File | Description |
|------|-------------|
| `annotated.png` | Image with bounding boxes and labels |
| `results.json` | Detailed recognition results and metadata |
| `results.csv` | Tabular recognition results |

### Recognition History

Open the **History** tab to view recent recognition sessions.

The application stores up to 20 recent recognition records
in the browser's local storage.

History is specific to the current browser and device.

To remove previously stored records, click **Clear history**.

## API Documentation

### Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Check catalogue database availability |
| GET | `/api/models` | Retrieve registered printer models |
| GET | `/api/recognition/models` | Retrieve supported recognition models |
| GET | `/api/catalogue/models` | Retrieve printer models and part counts |
| GET | `/api/catalogue/parts` | Retrieve and filter catalogue entries |
| POST | `/detect` | Perform printer part recognition |

## 6. Application Structure

```text
ai-based-printer-part-recognition/
├── models/
│   └── best.pt
└── web_app/
    ├── backend/
    │   ├── database/
    │   │   └── PrinterPartCatalogue.db
    │   ├── dataset/
    │   │   └── All_Printer_Components_Information.xlsx
    │   ├── app.py
    │   ├── catalogue_api.py
    │   ├── database.py
    │   ├── detection_api.py
    │   ├── import_dataset.py
    │   ├── requirements
    │   └── requirements.txt
    ├── frontend/
    │   ├── assets/
    │   │   ├── scripts/
    │   │   ├── static/
    │   │   └── styles/
    │   └── index.html
    └── README.md
```

## Troubleshooting

| Problem | Possible Solution |
|---------|-------------------|
| ModuleNotFoundError | Activate the virtual environment and reinstall dependencies. |
| Model weights not found | Verify that `models/best.pt` exists. |
| Catalogue database unavailable | Verify the database file location and directory capitalization. |
| Application module cannot be imported | Run the server from `web_app/backend`. |
| Unsupported image format | Upload a JPEG or PNG image. |
| No parts detected | Verify the selected printer model and upload a clearer photograph. |
| Recognition timeout | Retry with a clearer image or use GPU acceleration if available. |

## Current Limitations

- Recognition is limited to printer part classes included in
  the trained detection model and associated catalogue.
- Recognition accuracy depends on image quality, illumination,
  viewing angle, and component visibility.
- Recognition history is stored locally in the browser rather
  than in the backend database.
- The current recognition pipeline uses YOLO-based object
  detection without a separate classification model.
