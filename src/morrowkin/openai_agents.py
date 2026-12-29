"""Morrowkin tools for the OpenAI Agents SDK. Install with: pip install "morrowkin[openai-agents]" """
import asyncio
import functools

from agents import function_tool

from .toolset import WRITING, client_from, functions


def _off_loop(work):
    """The client blocks while it waits, so run it in a thread and keep the agent's event loop free."""
    @functools.wraps(work)
    async def call(*args, **kwargs):
        return await asyncio.to_thread(work, *args, **kwargs)
    return call


def morrowkin_tools(token=None, approve=None, client=None):
    """Return function tools.

    Without approve, the SDK's own approval is used: the run pauses with result.interruptions before a post,
    and posts only after state.approve(...). With approve, approve(draft) is asked instead.
    """
    chosen = approve or (lambda draft: True)
    return [function_tool(_off_loop(f), needs_approval=approve is None and f.__name__ in WRITING)
            for f in functions(client_from(client, token), chosen)]
