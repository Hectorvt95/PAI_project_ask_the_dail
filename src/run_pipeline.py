from src.ingestion import ingestion
from src.storage import storage
from src.preprocessing import preprocessing

def main ():
    #** ACQUIRE DATASETS **# -  Fetch from API and save the response as a JSON
    ## - Questions
    ingestion.execute_ingestion_questions()
    # - Bills
    # - Debates

    # Store raw records in MongoDB
    ## - Questions
    storage.storage_raw_questions()
    # - Bills
    # - Debates

    # Retrieve and process records
    ## - Questions
    cleaned_questions_df = preprocessing.process_questions()

    # Store processed records
    ## - Questions
    preprocessing.store_processed_questions(cleaned_questions_df)

    #run the AI feature



    #evaluate it and save results





if __name__ == "__main__":
    main()