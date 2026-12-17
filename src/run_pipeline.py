from src.ingestion import ingestion
from src.storage import storage
from src.preprocessing import preprocessing
from src.preprocessing import processing
from src.services import ai_component
from src.services import search_service
from src.analysis import evaluate_search


def main ():
    #** ACQUIRE DATASETS **# -  Fetch from API and save the response as a JSON
    print("ACQUIRING DATASETS STARTED ****************** --------------------")
    # ## - Questions
    # ingestion.execute_ingestion_questions()
    # # - Bills
    # ingestion.execute_ingestion_bills()
    # # - Debates
    # ingestion.execute_ingestion_debates()
    # # - Members
    # ingestion.execute_ingestion_members()
    # # - Votes
    # ingestion.execute_ingestion_votes()
    print("ACQUIRING DATASETS ENDED ****************** --------------------\n\n")
    #
    # #** STORE RAW RECORDS IN MONGO DB *##
    print("STORING RAW RECORDS IN MONGO STARTED ****************** --------------------")
    # # - Questions
    storage.storage_raw_questions()
    # # - Bills
    # storage.storage_raw_bills()
    # # - Debates (the XML step fills missing speech text, so it runs after the raw sections are in MongoDB)
    # storage.storage_raw_debates()
    # ingestion.execute_ingestion_debates_xml()
    # # - Members
    # storage.storage_raw_members()
    # # - Votes
    # storage.storage_raw_votes()
    print("STORING RAW RECORDS IN MONGO ENDED ****************** --------------------\n\n")
    #
    #
    # #** RETRIEVE AND PROCESS RECORDS **#
    print("RETRIEVE AND PROCESS RECORDS STARTED ****************** --------------------")
    # # - Questions
    cleaned_questions_df = preprocessing.process_questions() #retreived and processing of cleaning the questions from mongoDB
    # # - Debates
    # preprocessing.process_debates()
    print("RETRIEVE AND PROCESS RECORDS ENDED ****************** --------------------\n\n")
    #
    #
    # #** STORE PROCESSED RECORDS *##
    print("STORE PROCESSED RECORDS STARTED ****************** --------------------")
    # # - Questions
    preprocessing.store_processed_questions(cleaned_questions_df)
    # # - Debates
    # preprocessing.store_processed_debates()
    # # - Bills
    # preprocessing.store_processed_bills()
    # # - Members
    # preprocessing.store_processed_members()
    # # - Votes
    # preprocessing.store_processed_votes()
    print("RETRIEVE AND PROCESS RECORDS ENDED ****************** --------------------\n\n")
    #
    # #** MERGE TABLES **#
    print("MERGING TABLES STARTED ****************** --------------------")
    # # - Question
    processing.storage_questions_unified_collection()
    # # - Debates
    # processing.storage_debates_unified_collection()
    # # - Bills
    # processing.storage_bills_unified_collection()
    print("RETRIEVE AND PROCESS RECORDS ENDED ****************** --------------------\n\n")

    #run the AI model - Embeddings and index
    print("PREPARING THE EMBEDDINGS IN MONGO STARTED ****************** --------------------")
    ai_component.prepare_vector_search()
    ai_component.create_vector_index()
    print("MODEL IS READY ****************** --------------------\n\n")

    #evaluate it and save results
    #evaluate_search()

if __name__ == "__main__":
    main()

