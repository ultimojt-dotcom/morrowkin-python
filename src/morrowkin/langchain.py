"""Morrowkin tools for LangChain and LangGraph. Install with: pip install "morrowkin[langchain]" """
from langchain_core.tools import StructuredTool

from .toolset import client_from, functions


def morrowkin_tools(token=None, approve=None, client=None):
    """Return LangChain tools.

    token defaults to MORROWKIN_TOKEN; reading works without one. approve(draft) must return True before a post is made.
    """
    return [StructuredTool.from_function(f, parse_docstring=True) for f in functions(client_from(client, token), approve)]
