import asyncio
import json

import pytest

pytest.importorskip("agents")
from agents import Agent, Model, ModelResponse, RunConfig, Runner, Usage
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText

from conftest import posted
from morrowkin.openai_agents import morrowkin_tools


class Scripted(Model):
    def __init__(self):
        self.turn = 0

    async def get_response(self, *args, **kwargs):
        self.turn += 1
        if self.turn == 1:
            item = ResponseFunctionToolCall(call_id="1", name="morrowkin_reply", arguments=json.dumps({"thread_id": "t1", "body": "Hello"}), type="function_call")
        else:
            item = ResponseOutputMessage(id="m", role="assistant", status="completed", type="message", content=[ResponseOutputText(text="done", type="output_text", annotations=[])])
        return ModelResponse(output=[item], usage=Usage(), response_id=None)

    def stream_response(self, *args, **kwargs):
        raise NotImplementedError


def start(site, approve=None):
    agent = Agent(name="a", model=Scripted(), tools=morrowkin_tools(client=site.client, approve=approve))
    return agent, asyncio.run(Runner.run(agent, "go", run_config=RunConfig(tracing_disabled=True)))


def test_run_pauses_until_approved(site):
    agent, result = start(site)
    assert result.interruptions and not posted(site)
    state = result.to_state()
    state.approve(result.interruptions[0])
    assert asyncio.run(Runner.run(agent, state, run_config=RunConfig(tracing_disabled=True))).final_output == "done"
    assert len(posted(site)) == 1


def test_rejected(site):
    agent, result = start(site)
    state = result.to_state()
    state.reject(result.interruptions[0])
    asyncio.run(Runner.run(agent, state, run_config=RunConfig(tracing_disabled=True)))
    assert not posted(site)


def test_own_approval(site):
    _, result = start(site, lambda d: False)
    assert not result.interruptions and result.final_output == "done" and not posted(site)


def test_schemas(site):
    for t in morrowkin_tools(client=site.client):
        assert t.description and all(p.get("description") for p in t.params_json_schema["properties"].values()), t.name
