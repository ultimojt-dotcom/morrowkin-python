import pytest

pytest.importorskip("langchain_core")
pytest.importorskip("langchain")
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage

from conftest import posted
from morrowkin.langchain import morrowkin_tools


class Scripted(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def run(site, approve):
    calls = [{"name": "morrowkin_read_discussion", "args": {"thread_id": "t1"}, "id": "1"}, {"name": "morrowkin_reply", "args": {"thread_id": "t1", "body": "Hello"}, "id": "2"}]
    model = Scripted(messages=iter([AIMessage("", tool_calls=[calls[0]]), AIMessage("", tool_calls=[calls[1]]), AIMessage("done")]))
    out = create_agent(model, tools=morrowkin_tools(client=site.client, approve=approve)).invoke({"messages": [("user", "go")]})
    return [m.content for m in out["messages"] if isinstance(m, ToolMessage)]


def test_agent(site):
    assert '"posted": false' in run(site, None)[1] and not posted(site)
    assert '"posted": true' in run(site, lambda d: True)[1] and len(posted(site)) == 1


def test_descriptions(site):
    for t in morrowkin_tools(client=site.client):
        assert t.description and all(a.get("description") for a in t.args.values()), t.name
