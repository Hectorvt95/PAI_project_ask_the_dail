ASK THE DAIL

PREREQUISITES
- Python 3.13 (or a compatible Python version)
- Docker Desktop with Docker Compose
- Internet access

1. CREATE A PYTHON ENVIRONMENT

Windows PowerShell:
    py -3.13 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt

macOS / Linux:
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt

2. START THE MONGODB CONTAINER

From the project root:
    docker compose -f database/nosql/compose.yaml up -d

The compose file starts MongoDB Atlas Local 8.3 as the container ask_the_dail and maps it to 127.0.0.1:27018. Check that it is running:
    docker compose -f database/nosql/compose.yaml ps

To follow startup logs:
    docker logs -f ask_the_dail

Wait until MongoDB is ready before running the pipeline. The database and configuration are kept in Docker volumes

3. RUN THE DATA PIPELINE

With the virtual environment active and MongoDB running:
    python -m src.run_pipeline

The pipeline acquires questions, bills, debates, members and votes from the Oireachtas API, writes raw JSON under data/raw, loads raw records into MongoDB, processes and saves cleaned data under data/processed, and merges searchable questions and debate chunks into the unified ask_the_dail collection. It then creates document embeddings and the ask_the_dail_vector_index used by semantic search.

The intended data scope starts on 18 December 2024 (the beginning of the 34th Dáil) and runs to the current date. Some bills carried over from the 33rd Dáil may also be included where they continued in the 34th. Ingestion behavior is implemented per source, so check the corresponding ingestion module if changing or verifying the date scope.

4. OPEN THE SEARCH WINDOW

After the pipeline has completed and the vector index is ready, run from the project root:
    python -m src.ui.window

Enter a natural-language query in the search box and select Search (or press Enter). The window displays the most relevant records found in MongoDB. Search results are retrieved from the indexed application data; they are not generated answers.


PROJECT LAYOUT
    database/nosql/compose.yaml   MongoDB Atlas Local container definition
    src/ingestion/               Oireachtas API and XML acquisition
    src/storage/                 MongoDB read/write operations
    src/preprocessing/           cleaning, chunking and unified collections
    src/services/                embeddings and semantic search
    src/ui/                      Tkinter client window
    data/raw/                    acquired JSON source data
    data/processed/              cleaned and transformed JSON data
    results/                     evaluation outputs and figures
