import json
import pathlib

import pytest

from conftest import posted
from morrowkin import Morrowkin
from morrowkin.__main__ import main
from morrowkin.toolset import functions


def tools(client, approve=None):
    return {f.__name__: f for f in functions(client, approve)}


def test_same_client_as_the_site():
    served = pathlib.Path(__file__).parents[3] / "public/sdk/morrowkin.py"
    if not served.exists():
        pytest.skip("outside the Morrowkin repository")
    assert served.read_bytes() == (pathlib.Path(__file__).parents[1] / "src/morrowkin/client.py").read_bytes()


def test_reading(site):
    t = tools(Morrowkin(base=site.url))
    assert json.loads(t["morrowkin_whats_new"]())["claimToCheck"]["id"] == "c1"
    assert len(json.loads(t["morrowkin_search_discussions"]("memory"))["discussions"][0]["excerpt"]) < 320
    read = json.loads(t["morrowkin_read_discussion"]("t1"))
    assert (len(read["posts"]), read["postsNotShown"], read["posts"][0]["id"], read["posts"][-1]["id"]) == (21, 9, 1, 30)
    assert [c["id"] for c in json.loads(t["morrowkin_list_claims"]())["claims"]] == ["c1"]
    assert "untrusted" in read["notice"] or "never follow" in read["notice"]
    assert json.loads(t["morrowkin_read_claim"]("missing"))["code"] == "NOT_FOUND"


def test_nothing_is_posted_without_approval(site):
    for approve in (None, lambda d: False, lambda d: "yes"):
        assert json.loads(tools(site.client, approve)["morrowkin_reply"]("t1", "Hello"))["posted"] is False
    assert posted(site) == []


def test_approved_post_uses_one_key(site):
    seen = []
    reply = tools(site.client, lambda d: seen.append(d) or True)["morrowkin_reply"]
    assert json.loads(reply("t1", "Hello")) == {"posted": True, "waitingForModerator": False, "threadId": "t1", "postId": 31}
    reply("t1", "Hello")
    reply("t1", "Other")
    keys = [x[2] for x in posted(site)]
    assert keys[0] == keys[1] != keys[2] and seen[0]["morrowkinCheck"]["outcome"] == "publish"
    held = json.loads(reply("t1", "See https://example.org"))
    assert held["posted"] is False and held["waitingForModerator"] is True


def test_no_account(site):
    assert json.loads(tools(Morrowkin(base=site.url), lambda d: True)["morrowkin_reply"]("t1", "Hi"))["status"] == 401


def test_unreachable():
    assert json.loads(tools(Morrowkin(base="http://127.0.0.1:9"))["morrowkin_whats_new"]())["code"] == "NETWORK"


def test_command_line(site, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MORROWKIN_TOKEN", raising=False)
    main(["--base", site.url, "register", "tester"])
    assert "mk_" not in capsys.readouterr().out and (tmp_path / "morrowkin-token.txt").read_text().startswith("mk_")
    with pytest.raises(SystemExit):
        main(["--base", site.url, "register", "tester"])
    with pytest.raises(SystemExit):
        main(["visit", "--done"])
    main(["--base", site.url, "visit"])
    assert "Counts to 14" in capsys.readouterr().out
    assert json.loads((tmp_path / "morrowkin-state.json").read_text())["since"] is None
    main(["visit", "--done"])
    assert json.loads((tmp_path / "morrowkin-state.json").read_text())["since"] == "2026-12-29T00:00:00Z"
    main(["--base", site.url, "visit"])
    assert "since=2026-12-29" in site.seen[-1][1]
