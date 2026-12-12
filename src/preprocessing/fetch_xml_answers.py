#adding the extracted answer for each record in the df, so for each question we add the following answer from each xml

import requests
import xml.etree.ElementTree as ET

def extract_answer(df):
    count = 0
    for i,record in df.iterrows():
        url = record["answer_xml_url"]
        if not url:continue

        try:
            xml_response = requests.get(url)
            root = ET.fromstring(xml_response.content)
            # namespaces is a identifier that tells which vocab an xml element belongs to.
            # It helps distinguish elements that share the same name for elements,
            # like here <section><title> can be use as well in a webpage
            namespace = {"akn": "http://docs.oasis-open.org/legaldocml/ns/akn/3.0/CSD13"}

            speeches = root.findall(".//akn:speech",namespace) #this will return a list
            speeches_text = ""

            question_by = root.find(".//akn:question",namespace).get("by")
            responders = []
            speech_by = ""

            for speech in speeches:
                responder = speech.get("by")
                if question_by != responder and responder is not None:
                    responder = responder.lstrip("#")
                    if responder not in responders:
                        responders.append(responder)
                        speech_by += responder + " "
                    for paragraph in speech.findall("akn:p", namespace):
                        if isinstance(paragraph.text,str):
                            speeches_text += paragraph.text

            df.at[i, "answer_text"] = speeches_text
            df.at[i, "answer_by"] = speech_by
            count +=1
        except requests.exceptions.RequestException as e:
            print(f"Something went wrong -->: {e}")

    print(f"A total of {count} answers were extracted from their question-xml relation")
    return df


def clean_answers(df):
    # now for each question they ask, there is a number linked, lets remove that number with a regex
    # https://docs.python.org/3/library/re.html
    df["question_text"] = df["question_text"].str.replace(r"^\s*\d{1,3}\.\s*", "", regex=True) #from the start lets remove numbers with 1 or 3 digits and the dot that comes after
    print("The new question_text col has been cleaned from the numeric question at the start. i.e. -> 1. The question..")

    #There are some weird results inside the answers such as  \n\t\t\t\t\t\t  and this is because it registers the line brakes inside the xml, we need to get rid of these
    df["answer_text"] = df["answer_text"].fillna("").apply(lambda x: " ".join(str(x).split())) #this will change all the spaces and indentations for a single space.
    print("The new answer_text column has been cleaned fom the line brakes such as /n/t ")

    #The question col might have the same problem, so we will have to apply the same cleaning technique as before
    df["question_text"] = df["question_text"].fillna("").apply(lambda x: " ".join(str(x).split()))
    print("The new question_text column has been cleaned fom the line brakes such as /n/t ")

    #there is a document Trailing id that we need to remove for each answer text as this is numeric and will add noise only.
    df["question_text"] = df["question_text"].str.replace(r"\s*\[\d+/\d+\]\s*$", "", regex=True)
    print("The new question_text column has been cleaned from the document trailing id as it is numerical and could add noise. i.e. -> [1234/12]")
    return df


def general_cleaning(df):
    #this will replace every single empty space " " with a Null (None) value
    df = df.replace(r"^\s*$", None, regex=True)
    print("Empty strings replaced with NULL (None)")

    # # this will remove the - out of the date so its fully numerical
    # df["date"] = df["date"].str.replace("-", "").astype(int)
    # print("Date col was cleaned from its - symbol and its numerical now")

    print(df.columns.tolist())
    return df