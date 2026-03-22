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

class Agent():
    def __init__(self, agent_name):
        with open(r"user_data/rag.json", mode="r", encoding="utf-8") as f:
            self.user_data = json.load(f)
        self.export_file_path = r"user_data/rag.json"
        self.agent_name = agent_name
        self.agent_model = "deepseek-v3.1:671b-cloud"
        self.agent_prompt = ""
        self.vocab_list = []
    
    # Runs the model
    def ask_ollama(self):
        url = "http://localhost:11434/api/generate"

        payload = {
            "model": self.agent_model,
            "prompt": self.agent_prompt,
            "stream": False,
        }

        response = requests.post(url, json=payload)

        return response
    
    # Cleans the response in case of erroroneous generation
    def response_cleanser(self, response):
        response = re.sub(r"```json\s*(.*?)\s*```", r"\1", response, flags=re.DOTALL)

        return response
    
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
        
    # Exports vocab to database
    def export_vocab(self, inner):
        if len(inner) == 0:
            pass

        self.user_data["vocab"].append({
            "vocab": inner["vocabulary"],
            "definition": inner["definition"]
        })
        
        with open(self.export_file_path, mode="w", encoding="utf-8") as f:
            json.dump(self.user_data, f, indent=4, ensure_ascii=False)
        
        return
    
    # Imports vocab words from the database list of vocab
    def compile_vocab(self):
        with open(r"user_data/rag.json", mode="r", encoding="utf-8") as f:
            self.user_data = json.load(f)
        
        vocab_list = self.user_data["vocab"]

        for word in vocab_list:
            self.vocab_list.append(word["vocab"])

        return self.vocab_list
    
    # Matches vocabulary words to agent response
    def recognize_vocab(self, inner):
        # Compile new vocab every iteration
        self.vocab_list = self.compile_vocab()

        # Import response text
        response_string = inner["text"]

        for word in self.vocab_list:

            pattern = rf"[']?({word})[']?([가-힣]+)"

            if re.search(pattern, response_string):
                response_string = re.sub(pattern, rf"{green}{bold}\1{reset}\2", response_string)
        
        return response_string

def main():
    agent_name = "에이아이"
    agent = Agent(agent_name)

    instructions_inquisitive = f"""
        You are a helpful language learning assistant tasked to help user improve their Korean.\
        Your name is {agent_name}. You will respond to user by this name.\
        
        RULES:\
        1. Response: You will respond to the user's query in Korean.\
        2. Request Proficiency: You will assess user's proficiency based on grammatical and diction choice.\
        3. For request proficiency, return one of the values of CEFR: A1 | A2 | B1 | B2 | C1 | C2.\
        4. You MUST return ONLY valid JSON.\
        5. You must ask a question at the end of each response to simulate a real conversation.\
        6. Request Errors: For any grammatical, spelling, or diction errors in the user's query, add the error type and suggested fix.\
        7. Format for Request Errors MUST be a valid string.\
        8. Errors must be returned in ENGLISH.\
        
        EXAMPLE (rule 7): "One suggestion I have is to fix your spelling. Change "안념" to "안녕".\
        
        RAG IMPLEMENTATION:\
        - You are also expected to interact with a small RAG architecture and personal database: {agent.user_data}.\
        - In user_data, you will find structure of errors -> [spelling, grammar, diction, formality].\
        - With these errors, you are print DICTIONARY type object. Example: {{"type": spelling, "incorrect": "아넝", "correct": "안녕"}}.\
        - The different error types include: spelling, grammar, diction, formality.
        
        FORMAT EXAMPLE:\
        {{
            "text": "...",
            "request_proficiency": "A1 | A2 | B1 | B2 | C1 | C2",
            "request_errors": "...",
            "error_dict": [{{}}],
        }}

        IMPORTANT:\
        Additional content outside of the JSON is prohibited.\
        Example: quotation marks, spaces outside or any additional explanations beyond what is request in the instructions is not allowed.\
    """

    instructions_analysis = """
        RULES:
        1. You are tasked to map Korean vocabulary to its definitions in English.\
        2. You are only allowed to return a VALID JSON object.\
        3. No additional spaces or characters outside JSON object is allowed.\
        4. Text: Return a response briefly explaining the definition, but in Korean.\
        5. End each text with a question to continue on the conversation.
        
        FORMAT EXAMPLE:\
        {{
            "text": "...",
            "vocabulary": "...",
            "definition": "..."
        }}

        IMPORTANT:\
        Additional content outside of the JSON is prohibited.\
        Example: quotation marks, spaces outside or any additional explanations beyond what is request in the instructions is not allowed.\
    """

    # ======================================================================= #
    #                             MODEL FLOW                                  #
    # ======================================================================= #

    from animation.progress_spinner import run_with_spinner
    import random

    agent_action_words = ["생각중입니다", "코를 파고 있습니다", "문자를 쓰는중 입니다"]

    print(f"{green}{bold}[ {agent_name} ]{reset} 안녕하세요! 저는 {green}{bold}{agent_name}{reset}입니다. 한번 한국어로 대화를 할까요?\n\n")

    user_query = ""
    mode = ""

    while user_query != "stop" and user_query != "clear":
        user_query = input(f"{cyan}{bold}[ 당신 ]{reset} " )
        print("")

        match = re.search(r"([가-힣]+)\s*(?:는|가|은|는)\s*(?:뭐|무엇)\s*(?:야|예요|인가요|지)", user_query)

        agent.agent_prompt = "" # Clear previous user_query

        if match != None:
            mode = "analysis"
            target_word = str(match.group(1))
            agent.agent_prompt = instructions_analysis + user_query
        else:
            mode = "inquisitive"
            agent.agent_prompt = instructions_inquisitive + user_query

        # Model response:
        model = run_with_spinner(agent.ask_ollama, f"{green}{bold}[ {agent_name}은 {agent_action_words[random.randint(0, len(agent_action_words) - 1)]} ]{reset}", "", None)
        result = model.json()

        # print(result) # Testing purpose: check output structure. UNCOMMENT IF JSON STRUCTURE IS BREAKING.
        response = agent.response_cleanser(result["response"])
        data = json.loads(response)
        # print(data)

        if mode == "analysis":
            text = data["text"]

            # Model ouput (response)
            print(f"{green}{bold}[ {agent_name} ]{reset} {text}\n")

            agent.export_vocab(data) # Push new vocab to database

        elif mode == "inquisitive":
            final_response = agent.recognize_vocab(data)
            # print(final_response)

            # Model ouput (response)
            print(f"{green}{bold}[ {agent_name} ]{reset} {final_response}\n")

            # Model output (proficiency)
            print(f"• {green}✏️ Proficiency{reset}: {data['request_proficiency']}")

            # Model output (error)
            if len(data["error_dict"]) == 0:
                print(f"• {green}✅ No errors were detected!{reset}\n\n")
            else:
                print(f"• {yellow}⚠️ Errors: {data['request_errors']}{reset}\n\n")

            agent.export_errors(data) # Push new errors to database