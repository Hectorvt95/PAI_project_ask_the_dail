from src.ingestion import ingestion
from database.nosql.setup_mongodb import connection_check_mongo
from src.storage import storage
from src.preprocessing import preprocessing
from src.storage.storage import insert_cleaned_questions_mdb
from src.preprocessing import processing

#Fetching all the questions from the API, this will save then into a JSON file and store them as a list of dictionaries in all_raw_questions

def main():
    #Fetch from API and save the response as a JSON
    #ingestion.execute_ingestion_questions()

    #Check if MongoDB is running in Docker.
    #connection_check_mongo()

    #Insert questions into MongoDB
    #storage.storage_raw_questions()

    #now we will select the information we need from each question element
    #first this following .py will create a dataframe out of the db, which will select specific cols from the entire
    #db object, re organize them and re name them.*#Here we frame the information we want to work with for each record
    questions_process_retrieved_df = preprocessing.retrieve_preprocessed_questions()
    print("Shape of the subset: rows,cols", questions_process_retrieved_df.shape)
    print("Cols selected to be processed: \n", questions_process_retrieved_df.columns.tolist())

    #now we will extract each answer from their corresponding cleaned question, this extraction will be from an xml
    #this to enrich our db by extracting the corresponding answer
    print("Extracting answers for each question ...")
    questions_process_answer_df = preprocessing.extract_answers(questions_process_retrieved_df)

    #for the answers we need to perform some cleaning such as:
    # remove the first numbers from the answer as the answer is linked to a question for example it might start as "1. the ..." or "67. It was .."
    # remove the line brakes \n \t out of both text, answers and questions
    # remove the training document id that its contained in the question text.
    # fill empty strings with None type so its read as Null
    # int to int
    print("Formating and general cleaning answer records before DB injection ...")
    questions_process_cleaned_df = preprocessing.clean_answers(questions_process_answer_df)

    #saves the clean question-answer dataframe into a cleaned json
    #saves the clean question-answer dataframe into mongoDB
    preprocessing.save_cleaned_questions_json(questions_process_cleaned_df)
    print("The cleaned questions were saved as a JSON at data/processed/questions_cleaned.json")
    insert_cleaned_questions_mdb(questions_process_cleaned_df)
    print("The cleaned questions were saved as a JSON at data/processed/questions_cleaned.json")

    # preprocessing
    # Put the questions into the merged table with id of uri
    processing.storage_questions_unified_collection()
    print("The database merged has been filled with questions")

    # print("The cleaned questions were inserted into MongoDB")

    #the next step is the vectorisation of the questions and answers, next is vectorise_questions.p

if __name__ == "__main__":
    main()