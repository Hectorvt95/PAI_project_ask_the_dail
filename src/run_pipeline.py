from src.ingestion import ingestion
from src.storage import storage
from src.preprocessing import preprocessing
from src.preprocessing import processing
from src.services import ai_component


def main ():
    #** ACQUIRE DATASETS **# -  Fetch from API and save the response as a JSON
    ## - Questions
    ingestion.execute_ingestion_questions()
    # - Bills
    ingestion.execute_ingestion_bills()
    # - Debates
    ingestion.execute_ingestion_debates()
    # - Members
    ingestion.execute_ingestion_members()
    # - Votes
    ingestion.execute_ingestion_votes()


    # Store raw records in MongoDB
    # - Questions
    storage.storage_raw_questions()
    # - Bills
    storage.storage_raw_bills()
    # - Debates (the XML step fills missing speech text, so it runs after the raw sections are in MongoDB)
    storage.storage_raw_debates()
    ingestion.execute_ingestion_debates_xml()
    # - Members
    storage.storage_raw_members()
    # - Votes
    storage.storage_raw_votes()


    # Retrieve and process records
    # - Questions
    cleaned_questions_df = preprocessing.process_questions() #retreived and processing of cleaning the questions from mongoDB
    # - Debates
    preprocessing.process_debates()


    # Store processed records
    # - Questions
    preprocessing.store_processed_questions(cleaned_questions_df)
    # - Debates
    preprocessing.store_processed_debates()
    # - Bills
    preprocessing.store_processed_bills()
    # - Members
    preprocessing.store_processed_members()
    # - Votes
    preprocessing.store_processed_votes()


    # Merge Tables
    # - Question
    processing.storage_questions_unified_collection()
    # - Debates
    processing.storage_debates_unified_collection()
    # - Bills
    processing.storage_bills_unified_collection()



    #run the AI feature - Embeddings and index
    ai_component.prepare_vector_search()



    #evaluate it and save results





if __name__ == "__main__":
    main()