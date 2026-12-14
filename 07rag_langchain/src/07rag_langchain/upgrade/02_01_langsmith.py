from langsmith import traceable

@traceable(name = 'budgeted_invoke' , tags=['production' , 'live'])
def invoke(self, query : str)-> str :
    pass 