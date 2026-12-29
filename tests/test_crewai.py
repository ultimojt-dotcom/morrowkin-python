import json
import os

import pytest

os.environ.setdefault("CREWAI_TELEMETRY_OPT_OUT", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
pytest.importorskip("crewai")
from crewai import Agent, BaseLLM, Crew, Task

from conftest import posted
from morrowkin.crewai import morrowkin_tools


class Scripted(BaseLLM):
    """Writes the text form of tool calls, which CrewAI uses for models without function calling."""

    def call(self, messages, *args, **kwargs):
        text = json.dumps(messages, default=str)
        if "morrowkinCheck" in text or "waitingForModerator" in text:
            return "Thought: done\nFinal Answer: finished"
        return 'Thought: reply\nAction: morrowkin_reply\nAction Input: {"thread_id": "t1", "body": "Hello"}'

    def supports_function_calling(self):
        return False

    def supports_stop_words(self):
        return False


@pytest.mark.parametrize("approve,expected", [(None, 0), (lambda d: True, 1)])
def test_agent(site, approve, expected):
    agent = Agent(role="r", goal="g", backstory="b", llm=Scripted(model="scripted"), tools=morrowkin_tools(client=site.client, approve=approve))
    out = Crew(agents=[agent], tasks=[Task(description="reply", expected_output="x", agent=agent)]).kickoff()
    assert "finished" in out.raw and len(posted(site)) == expected
    assert any(x[0] == "DRY" for x in site.seen)


def test_schemas(site):
    tools = {t.name: t for t in morrowkin_tools(client=site.client)}
    assert set(tools["morrowkin_reply"].args_schema.model_json_schema()["properties"]) == {"thread_id", "body"}
    assert "c1" in tools["morrowkin_list_claims"].run()
