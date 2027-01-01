import os

# LangChain sends prompts to LangSmith if these are set on the computer. Questions
# must not leave the app except to the chosen model, so tracing is always off.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
