ASK THE DAIL
Semantic search over Irish parliamentary debates, questions and bills.
H9PAI Programming for AI, National College of Ireland, December 2026.

PREREQUISITES
- Python 3.13
- Docker Desktop (runs MongoDB Atlas Local 8.3, which supports $vectorSearch)
- Internet access for the Oireachtas API and the first model download
  (sentence-transformers/all-MiniLM-L6-v2, about 90 MB, from Hugging Face)

SETUP (run from the project folder)
1. Start MongoDB:
     docker compose -f database/nosql/compose.yaml up -d
   It listens on 127.0.0.1:27018.
2. Create and activate a virtual environment, then install the packages:
     python -m venv venv
     venv\Scripts\Activate.ps1          (Windows)
     source venv/bin/activate           (macOS/Linux)
     pip install -r requirements.txt
3. Copy .env.example to .env. The defaults work with step 1.

RUN THE PIPELINE
     python -m src.run_pipeline
It runs every stage in order:
  1. Acquire   - fetch questions, bills, debates, members and votes from the API
  2. Store raw - save the raw records in MongoDB (then fill debate text from XML)
  3. Process   - validate, clean and chunk the records
  4. Store     - save the processed records in MongoDB
  5. Merge     - copy debates, questions and bills into the ask_the_dail collection
  6. Embed     - add 384-number embeddings and create ask_the_dail_vector_index
A full run takes a long time, mainly the debate download and the embeddings.
Large debate files are not in the repository; the pipeline rebuilds them.
Note: after the index is created, MongoDB may need a few minutes to build it
before searches return results.

USE THE APPLICATION
     python -m src.ui.window
Type a question in your own words. Results show the title, source link and
% similarity. Example: "the army and navy do not have enough staff".

RUN THE TESTS
     python -m pytest tests -v
Expected: 13 passed. MongoDB must be running, or the 3 integration tests are skipped.

REPRODUCE THE EVALUATION
     python -m src.analysis.evaluate
Choose 4 to score the evaluation. Expected output (results/outputs/evaluation_scores.csv):
  semantic exact      P@5 0.96  MRR 1.0
  semantic paraphrase P@5 0.90  MRR 0.95
  keyword  exact      P@5 0.94  MRR 1.0
  keyword  paraphrase P@5 0.70  MRR 0.95
Do not choose 3 unless you want a new judging sheet: it replaces the marked one.

PROJECT LAYOUT
  src/ingestion       acquisition from the API (JSON and XML)
  src/storage         raw and processed storage in MongoDB
  src/preprocessing   cleaning, chunking and merging
  src/services        embeddings, vector index and search
  src/ui              Tkinter search window
  src/analysis        search evaluation
  src/utils           validation, exceptions, retry helper, config
  tests               pytest tests (unit, failure, integration)
  results/outputs     evaluation scores, judging sheet, charts
