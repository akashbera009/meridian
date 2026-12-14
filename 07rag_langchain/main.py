from dotenv import load_dotenv
load_dotenv()


from importlib import metadata


def main():
    # llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    # response = llm.invoke("What is the capital of France?")
    # print(f"Response: {response.content}")

    print(f"Langchain version: {metadata.version('langchain')}")
    print(f"Langchain-core version: {metadata.version('langchain-core')}")
    print(f"Lnaggraph version: {metadata.version('langgraph')}")
    print(f"Langchain-groq version: {metadata.version('langchain-groq')}")
    print(f"Langchain-openai version: {metadata.version('langchain-openai')}")

if __name__ == "__main__":
    main()