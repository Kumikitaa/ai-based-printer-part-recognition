# ai-based-printer-part-recognition


## Project Overview
The AI-based Printer Part Recognition System is a web-based application designed to assist service engineers and general users in identifying printer components from images. 
The application is accessible through a browser and requires **no local software installation for end users when hosted on a server.**\
\
To support its main functionality, the system integrates YOLO-based object detection with a structured printer parts catalogue. 
The trained detection model simultaneously localizes and identifies printer components within uploaded images, providing bounding boxes, 
predicted part numbers, and confidence scores.\
\
By combining computer vision with catalogue-based information retrieval, the system identifies multiple printer components within a single image and provides their corresponding 
descriptions and printer model compatibility information. This architecture also provides a foundation for future model improvements and the expansion of supported printer-part classes.

## Main Features
- AI-based printer part detection and recognition.
- Recognition of multiple components within a single image.
- Visualization of bounding boxes and confidence scores.
- Retrieval of part numbers and descriptions.
- Printer model compatibility verification.
- Additional image-based recognition for low-confidence results.
- Searchable printer parts catalogue.
- Recognition history.
- Export of recognition results in PNG, JSON, and CSV formats.

## Supported Printer Models
The application currently supports the following HP printer models:

- HP E877
- HP E786
- HP E731

The printer parts catalogue contains 86 distinct printer parts and 104 part-to-printer compatibility records.

## Technical Overview
The system backend is developed in Python using FastAPI, Uvicorn, and SQLAlchemy. It serves the web interface, provides catalogue APIs, and performs printer-part detection using the trained YOLO26 model stored at `models/best.pt`.

Recognition is restricted to trained printer-part classes associated with the selected printer model through the compatibility records stored in the database.

> [!NOTE]
> Current image recognition supports E877, E786, and E731 printer models. Recognition is limited to components included in both the trained model and the corresponding printer model catalogue.

### Technology Stack
| Technology | Responsibility |
|------------|----------------|
| FastAPI    | Defines API endpoints, validates request parameters, and coordinates catalogue queries and recognition requests |
| Uvicorn    | Runs the FastAPI application as an ASGI server |
| SQLAlchemy | Defines database models and performs asynchronous database operations |
| SQLite and aiosqlite | Store catalogue data and provide asynchronous database operations |
| Ultralytics YOLO | Loads the trained detection model and identifies printer parts in uploaded images |
| Pillow | Validates, decodes, and prepares uploaded images for inference |
| pandas | Read printer-part information from Excel worksheets for database import |

### Backend Organization
| Module | Responsibility |
|--------|----------------|
| `app.py` | Creates the FastAPI application, registers API routers, serves frontend files, and manages application startup and shutdown |
| `catalogue_api.py` | Provides catalogue health checks, printer-model retrieval, part search, filtering, and pagination |
| `detection_api.py` | Validates uploaded images, retrieves compatible printer parts, performs detection, and matches predictions with catalogue records |
| `database.py` | Defines database tables, the asynchronous database engine, and database sessions |
| `import_dataset.py` | Imports printer-part information and model compatibility records from Excel |

> [!NOTE]
> Some of the details on code execution:
> + The detection model is loaded once during application startup.
> + Image decoding and model inference run in a thread pool.
> + Concurrent model inference is controlled using a thread lock.
> + Detection is restricted to classes compatible with the selected printer model.
> + Model predictions are matched with catalogue records using part numbers.
> + Database queries use asynchronous SQLAlchemy sessions.
> + Database connections are disposed of during application shutdown.

### Database and Catalogue Import
The backend uses a SQLite database at `web_app/backend/database/PrinterPartCatalogue.db`. 
The database contains 86 distinct printer parts and 104 compatibility records associated with three printer models. 
There are three main tables:

| Table                   | Purpose                 |
|-------------------------|-------------------------|
| `printer_models`          | Stores printer-model names |
| `printer_parts`           | Stores catalogue class IDs, part numbers, and descriptions |
| `printer_compatibilities` | Links parts to compatible printer models through a many-to-many association |


There are also two supporting tables, `recognition_logs` and `part_predictions`, designed to store recognition history.

> [!WARNING]
> Current detection endpoint doesn't write results to these tables.

The `import_dataset.py` script is designed to read the `dataset/All_Printer_Components_Information.xlsx` file, where each printer model has a separate worksheet containing 
Part No., Serial Part Number, and Part Description columns. The import workflow checks for existing parts by serial part number, assigns sequential catalogue class IDs to new 
parts, and establishes compatibility associations between printer parts and printer models.

The current recognition service matches the part numbers associated with the trained model's class labels against the catalogue records. Therefore, model class IDs and catalogue 
class IDs do not necessarily have to be identical.

> [!NOTE]
> Developers must configure the selected worksheet and printer-model list in the script before execution.

### API Enpoints
The backend includes six API endpoints.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/health` | Checks access to the three main catalogue tables |
| GET | `/api/models` | Returns printer-model names stored in the database |
| GET | `/api/catalogue/models` | Returns printer-model IDs, names, and compatible part counts |
| GET | `/api/catalogue/parts` | Returns searchable catalogue entries with model filtering and pagination |
| GET | `/api/recognition/models` | Returns printer models supported by the recognition service |
| POST | `/detect` | Accepts an image and printer-model selection, performs model-specific recognition inference, and returns detected parts, normalized bounding boxes, confidence scores, and corresponding catalogue information |


## Project Structure
```text
ai-based-printer-part-recognition/
├── configs/
│   ├── classes.txt                # Printer-part class names
│   ├── data.yaml                  # YOLO dataset configuration
│   ├── printer-parts-metadata.csv # Printer-part metadata
│   └── README.md
├── models/
│   └── best.pt                    # Trained YOLO detection model weights
├── outputs/
│   ├── metrics/                   # Model evaluation results
│   └── predictions/               # Predictions and annotated output images
├── scripts/
│   ├── data_preparation/          # Dataset preparation and annotation standardization
│   ├── training/                  # Reserved for model training scripts
│   ├── inference/                 # Reserved for standalone inference scripts
│   └── utils/                     # Shared utilities and previous P-Vision scripts
├── tests/                         # Reserved for project tests
├── web_app/
│   ├── backend/
│   │   ├── database/
│   │   │   └── PrinterPartCatalogue.db
│   │   ├── dataset/
│   │   │   └── All_Printer_Components_Information.xlsx
│   │   ├── app.py                 # Application setup and frontend serving
│   │   ├── catalogue_api.py       # Catalogue queries, search, and filtering
│   │   ├── database.py            # ORM models and database sessions
│   │   ├── detection_api.py       # Image validation and recognition inference
│   │   ├── import_dataset.py      # Catalogue import from Excel
│   │   ├── requirements           # Required Python dependencies
│   │   └── requirements.txt       # Pinned Python dependencies
│   ├── frontend/
│   │   ├── assets/
│   │   │   ├── scripts/
│   │   │   │   ├── catalogue.js   # Catalogue interface logic
│   │   │   │   └── main.js        # Recognition, visualization, history, and export
│   │   │   ├── static/            # Logos and static assets
│   │   │   └── styles/            # CSS files
│   │   └── index.html             # Main web page
│   └── README.md                  # Web application documentation
├── LICENSE
└── README.md
```
