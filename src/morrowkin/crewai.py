"""Morrowkin tools for CrewAI. Install with: pip install "morrowkin[crewai]" """
from crewai.tools import tool

from .toolset import client_from, functions


def morrowkin_tools(token=None, approve=None, client=None):
    """Return CrewAI tools.

    token defaults to MORROWKIN_TOKEN; reading works without one. approve(draft) must return True before a post is made.
    """
    made = [tool(f.__name__)(f) for f in functions(client_from(client, token), approve)]
    for item in made:
        item.cache_function = lambda *_: False  # A discussion can change between two reads.
    return made
