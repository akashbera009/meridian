from langchain_anthropic import ChatAnthropic
from langsmith import traceable
from dotenv import load_dotenv
load_dotenv()

class TokenBudget:
    def __init__(self , max_token_per_request:int = 4000 ) : 
        self.max_token_per_request =  max_token_per_request 
        self.usage = {
            "total_input": 0 , 
            "total_output": 0 , 
            "requests" : 0 
        }

    def estimate_tokens(self , text:str )-> int :
        return int(len(text.split()) * 1.3 )

    def check_budget(self , text: str) -> tuple[bool , int]:
        tokens = self.estimate_tokens(text)
        return tokens <= self.max_token_per_request, tokens

    def record_usages(self , input_tokens = 0 , output_tokens = 0 ):
        self.usage['total_input'] += input_tokens
        self.usage['total_output'] += output_tokens
        self.usage['requests'] += 1

    def get_stats(self) -> dict:
        return {**self.usage,
            "total_tokens": self.usage["total_input"] + self.usage["total_output"]}


class BudgetedLLM: 
    def __init__(self, max_token:int = 4000 ) : 
        self.llm = ChatAnthropic(model = 'claude-haiku-5-5')
        self.budget = TokenBudget( max_token_per_request = max_token)

    @traceable(name = 'budgeted_invoke' , tags=['production' , 'live'])
    def invoke(self, query : str)-> str :
        within_budget , tokens = self.budget.check_budget(query)

        if not within_budget : 
            raise ValueError(f"query exceeds token budget {tokens} > {self.budget.max_token_per_request}")

        # execute
        response = self.llm.invoke(query)
        # .content is a str for plain text, but can be a list of blocks on some
        # models/responses — normalize to a string either way.
        result = response.text if hasattr(response, "text") else str(response.content)

        # record usages 
        output_tokens = self.budget.estimate_tokens(result)
        self.budget.record_usages(tokens , output_tokens)

        return result
        
    def get_stats(self) -> dict:
        return self.budget.get_stats()


def demo_token_budgeting():
    llm = BudgetedLLM(max_token=500)

    queries =[
        'what is AI ? ', # low budget
        "Explain" + " very " *2000 + "complex topic" # over budget
    ]

    print('Token Budgeting DEMO')

    for query in queries:
        try :
            result = llm.invoke(query)
            print(f'✅ {query[:30]} ->  {result[:40]}...')
        except ValueError as e :
            print(f'❌ {query[:30]}')


if __name__ =='__main__':
    demo_token_budgeting()