######################################################################
#                       MAIN TEMPORARILY                             #
######################################################################

import requests
import json
import re

# COLORS
bold = "\033[1m"
italic = "\033[3m"
underline = "\033[4m"
dim = "\033[2m"
reset = "\033[0m"

red = "\033[31m"
green = "\033[32m"
yellow = "\033[33m"
blue = "\033[34m"
cyan = "\033[36m"
magenta = "\033[35m"
white = "\033[37m"

# Class to that helps agent decide which mode to use given user_query
class Router:
    def __init__(self):
        with open(r"model_instructions/inquisitive_mode.txt", mode='r', encoding='utf-8') as inquisitive_mode:
            inquisition = inquisitive_mode.readlines()
            self.inquisition = ''.join(inquisition)

            # print("ROUTER.__INIT__: Printing inquisition instructions")
            # print(self.inquisition)
        
        with open(r"model_instructions/analysis_mode.txt", mode='r', encoding='utf-8') as analysis_mode:
            analysis = analysis_mode.readlines()
            self.analysis = ''.join(analysis)

        with open(r"model_instructions/translate_mode.txt", mode='r', encoding='utf-8') as translate_mode:
            translate = translate_mode.readlines()
            self.translate = ''.join(translate)

    def detect(self, user_query):
        if analysis_match := re.search(r"([가-힣]+)\s*(?:는|가|은|는)\s*(?:뭐|무엇)\s*(?:야|예요|인가요|지)", user_query):
            return {
                "mode": "analysis",
                "instructions": self.analysis,
                "match": str(analysis_match.group(1))
            }
        elif translate_match := re.search(r"(?<![a-zA-Z])([a-zA-Z]+)(?![a-zA-Z])", user_query, re.I):
            return {
                "mode": "translate",
                "instructions": self.translate,
                "match": str(translate_match.group(1))
            }
        
        return {
            "mode": "inquisition",
            "instructions": self.inquisition,
            "match": None,
        }
    
# Class that encapsulates agent
class LLMClient:
    def __init__(self):
        self.agent_model = "deepseek-v3.1:671b-cloud"

    # Runs the model
    def ask_ollama(self, prompt):
        url = "http://localhost:11434/api/generate"

        payload = {
            "model": self.agent_model,
            "prompt": prompt,
            "stream": False,
        }

        response = requests.post(url, json=payload)

        return response

class TextProcessor:
    # Cleans the response in case of erroroneous generation
    def response_cleanser(self, response):
        response = re.sub(r"```json\s*(.*?)\s*```", r"\1", response, flags=re.DOTALL)

        return response
    
    # Matches vocabulary words to agent response
    def recognize_vocab(self, text, vocab_list):
        # Import response text
        response_string = text

        for word in vocab_list:

            pattern = rf"[']?({word})[']?\s*([가-힣]+)"

            if re.search(pattern, response_string):
                response_string = re.sub(pattern, rf"{green}{bold}\1{reset}\2", response_string)
        
        return response_string
    
    # Matches translated words to agent response
    def recognize_translation(self, text, translation_list):
        # Import response text
        response_string = text

        for word in translation_list:

            pattern = rf"[']?({word})[']?\s*([가-힣]+)"

            if re.search(pattern, response_string):
                response_string = re.sub(pattern, rf"{magenta}{bold}\1{reset}\2", response_string)
        
        return response_string

# Performs all I/O functions (importing and exporting errors, vocab, and translation)
class RAG():
    def __init__(self, path=r"user_data/rag.json"):
        with open(path, mode='r', encoding='utf-8') as user_data:
            self.user_data = json.load(user_data)
        self.export_file_path = path
    # Exports errors to database
    def export_errors(self, inner):
        errors_to_export = inner["error_dict"]

        if len(errors_to_export) == 0:
            pass

        for error in errors_to_export:
            type = error["type"]

            if type in self.user_data["errors"]:
                self.user_data["errors"][type].append({
                    "incorrect": error["incorrect"],
                    "correct": error["correct"]
                })
            else:
                print("Unknown error type.")

        with open(self.export_file_path, mode="w", encoding="utf-8") as f:
            json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
        return
    
    # Imports vocab words from the database list of vocab
    def import_vocab(self):

        return [word["vocab"] for word in self.user_data["vocab"]]
    
    # Imports translation words from the database list of vocab
    def import_vocab(self):

        return [word["definition"] for word in self.user_data["translations"]]
    
    # Exports vocab to database
    def export_vocab(self, inner):
        if len(inner) == 0:
            pass

        print(f"{white}{bold}Vocabulary detected:{reset} {inner['vocabulary']} -> {inner['translation']}\n")

        self.user_data["vocab"].append({
            "vocab": inner["vocabulary"],
            "definition": inner["definition"],
            "translation": inner["translation"]
        })
        
        with open(self.export_file_path, mode="w", encoding="utf-8") as f:
            json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
        return
    
    # Exports translations to database
    def export_translation(self, inner):
        if len(inner) == 0:
            pass

        print(f"{white}{bold}Translation detected:{reset} {inner['english_word']} -> {inner['korean_word']}\n")

        self.user_data["translations"].append({
            "english_word": inner["english_word"],
            "definition": inner["korean_word"]
        })
        
        with open(self.export_file_path, mode="w", encoding="utf-8") as f:
            json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
        return

# Agent class will act as an orchestration of all other classes
class Agent:
    def __init__(self, user_query):
        self.router = Router()
        self.llm_client = LLMClient()
        self.text_processor = TextProcessor()
        self.rag = RAG()
        self.user_query = user_query

    # Set up router flow
    def determine_routing(self):
        return self.router.detect(user_query=self.user_query) # Returns type JSON with attributes `instructions` and `match`
    
    # Set up LLM flow
    def agent_response(self):
        router_response = self.determine_routing()

        prompt = router_response["instructions"] + self.user_query

        if router_response["match"] != None:
            prompt += router_response["match"]

        return self.llm_client.ask_ollama(prompt=prompt)
    
    # Set up text cleaning flow
    def clean_response(self, text): # MIGHT BE PROBLEMATIC!
        highlighted_text = self.text_processor.recognize_vocab(text, self.rag.user_data["vocab"]) # UNDER REVIEW (4/3)

        highlighted_text = self.text_processor.recognize_translation(text, self.rag.user_data["translations"]) # UNDER REVIEW (4/3)

        return highlighted_text


# class Agent():
#     def __init__(self, agent_name):
#         with open(r"user_data/rag.json", mode="r", encoding="utf-8") as f:
#             self.user_data = json.load(f)
#         self.export_file_path = r"user_data/rag.json"
#         self.agent_name = agent_name
#         self.agent_model = "deepseek-v3.1:671b-cloud" # deepseek-v3.1:671b-cloud
#         self.agent_prompt = ""
#         self.vocab_list = []
#         self.translation_list = []
    
#     # Runs the model
#     def ask_ollama(self):
#         url = "http://localhost:11434/api/generate"

#         payload = {
#             "model": self.agent_model,
#             "prompt": self.agent_prompt,
#             "stream": False,
#         }

#         response = requests.post(url, json=payload)

#         return response
    
#     # Cleans the response in case of erroroneous generation
#     def response_cleanser(self, response):
#         response = re.sub(r"```json\s*(.*?)\s*```", r"\1", response, flags=re.DOTALL)

#         return response
    
#     # Exports errors to database
#     def export_errors(self, inner):
#         errors_to_export = inner["error_dict"]

#         if len(errors_to_export) == 0:
#             pass

#         for error in errors_to_export:
#             type = error["type"]

#             if type in self.user_data["errors"]:
#                 self.user_data["errors"][type].append({
#                     "incorrect": error["incorrect"],
#                     "correct": error["correct"]
#                 })
#             else:
#                 print("Unknown error type.")

#         with open(self.export_file_path, mode="w", encoding="utf-8") as f:
#             json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
#         return
    
#     # Exports translations through RAG pipeline
#     def export_translation(self, inner):
#         if len(inner) == 0:
#             pass

#         print(f"{white}{bold}Translation detected:{reset} {inner['korean_word']}\n")

#         self.user_data["translations"].append({
#             "english_word": inner["english_word"],
#             "definition": inner["korean_word"]
#         })
        
#         with open(self.export_file_path, mode="w", encoding="utf-8") as f:
#             json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
#         return
        
#     # Exports vocab to database
#     def export_vocab(self, inner):
#         if len(inner) == 0:
#             pass

#         print(f"{white}{bold}Vocabulary detected:{reset} {inner['vocabulary']} -> {inner['translation']}\n")

#         self.user_data["vocab"].append({
#             "vocab": inner["vocabulary"],
#             "definition": inner["definition"],
#             "translation": inner["translation"]
#         })
        
#         with open(self.export_file_path, mode="w", encoding="utf-8") as f:
#             json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
#         return
    
#     # Imports vocab words from the database list of vocab
#     def compile_vocab(self):
#         with open(r"user_data/rag.json", mode="r", encoding="utf-8") as f:
#             self.user_data = json.load(f)
        
#         vocab_list = self.user_data["vocab"]

#         for word in vocab_list:
#             self.vocab_list.append(word["vocab"])

#         return self.vocab_list
    
#     # Matches vocabulary words to agent response
#     def recognize_vocab(self, inner):
#         # Compile new vocab every iteration
#         self.vocab_list = self.compile_vocab()

#         # Import response text
#         response_string = inner["text"]

#         for word in self.vocab_list:

#             pattern = rf"[']?({word})[']?\s*([가-힣]+)"

#             if re.search(pattern, response_string):
#                 response_string = re.sub(pattern, rf"{green}{bold}\1{reset}\2", response_string)
        
#         return response_string
    
#     # Exports translations through RAG pipeline
#     def export_translation(self, inner):
#         if len(inner) == 0:
#             pass

#         print(f"{white}{bold}Translation detected:{reset} {inner['korean_word']}\n")

#         self.user_data["translations"].append({
#             "english_word": inner["english_word"],
#             "definition": inner["korean_word"]
#         })
        
#         with open(self.export_file_path, mode="w", encoding="utf-8") as f:
#             json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
#         return
    
#     # Imports translated words from the database list of translations
#     def compile_translation(self):
#         with open(r"user_data/rag.json", mode="r", encoding="utf-8") as f:
#             self.user_data = json.load(f)
        
#         translation_list = self.user_data["translations"]

#         for word in translation_list:
#             self.translation_list.append(word["korean_word"])

#         return self.translation_list
    
#     # Matches translated words to agent response
#     def recognize_translation(self, inner):
#         # Compile new vocab every iteration
#         self.translation_list = self.compile_translation()

#         # Import response text
#         response_string = inner["text"]

#         for word in self.translation_list:

#             pattern = rf"[']?({word})[']?\s*([가-힣]+)"

#             if re.search(pattern, response_string):
#                 response_string = re.sub(pattern, rf"{magenta}{bold}\1{reset}\2", response_string)
        
#         return response_string

import sys

def main():
    agent_name = "박재형"
    agent = Agent(agent_name)

    # ======================================================================= #
    #                             MODEL FLOW                                  #
    # ======================================================================= #

    from animation.progress_spinner import run_with_spinner
    import random

    agent_action_words = ["생각중입니다", "코를 파고 있습니다", "문자를 쓰는중 입니다"]

    print(f"{green}{bold}[ {agent_name} ]{reset} 안녕하세요! 저는 {green}{bold}{agent_name}{reset}입니다. 한번 한국어로 대화를 할까요?\n")

    user_query = ""
    mode = ""

    while user_query != "stop" and user_query != "clear":
        user_query = input(f"{cyan}{bold}[ 당신 ]{reset} " )
        print("")

        agent = Agent(user_query)

        # Agent response
        agent_result = run_with_spinner(agent.agent_response, f"{green}{bold}[ {agent_name}은 {agent_action_words[random.randint(0, len(agent_action_words) - 1)]} ]{reset}", "", None)

        # print(f"Agent Response Base: {agent_response.json()}")

        agent_response = agent_result.json()["response"]

        # print(f"Agent Response: {agent_response}")
        cleaned_json = agent.text_processor.response_cleanser(agent_response)
        # print(f"MAIN: Response JSON has been cleaned")
        # print(cleaned_json)

        # print(agent_result) # Testing purpose: check output structure. UNCOMMENT IF JSON STRUCTURE IS BREAKING.
        data = json.loads(cleaned_json)
        # print(data)

        # print("MAIN: Data has loaded.")
        
        modified_text = agent.clean_response(data["text"])

        # Model ouput (response)
        print(f"{green}{bold}[ {agent_name} ]{reset} {modified_text}\n")

        if agent.determine_routing()["mode"] == "analysis":
            agent.rag.export_vocab(data) # Push new vocab to database
        
        elif agent.determine_routing()["mode"] == "translate":
            agent.rag.export_translation(data)

        elif agent.determine_routing()["mode"] == "inquisition":
            # Model output (proficiency)
            print(f"• {green}✏️ Proficiency{reset}: {data['request_proficiency']}")

            # Model output (error)
            if len(data["error_dict"]) == 0:
                print(f"• {green}✅ No errors were detected!{reset}\n\n")
            else:
                print(f"• {yellow}⚠️ Errors: {data['request_errors']}{reset}\n\n")

            agent.rag.export_errors(data) # Push new errors to database