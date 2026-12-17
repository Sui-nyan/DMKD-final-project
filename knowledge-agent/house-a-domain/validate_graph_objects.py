"""Regression coverage for showroom object matching, scoped navigation and facts."""
from domain import load_all, resolve, decisions
from rag import candidates, converse
from navigation import navigate


def verify():
    data = load_all()
    canonical = resolve(data, decisions(None))
    for obj in data["objects"]:
        house, oid = obj["houseId"], obj["id"]
        for term in (obj["label"], oid):
            matches = candidates(term + "在哪裡？", house, None, None, data, canonical, True)
            assert oid in {item["id"] for item in matches}, term
            assert all(item["houseId"] == house for item in matches)
        route = navigate(data, oid, house, None, canonical, oid, force=True)
        assert route["status"] == "scene_navigation", oid
        assert all(r["houseId"] == house and r["evidenceObservationIds"] for r in route["routes"])
    def ask(question, **kwargs):
        return converse(question, "HOUSE-B", "B-SC04", use_llm=False, use_react=True, **kwargs)
    question = "沙發在哪裡？尺寸多大？"
    options = ask(question)
    assert options["status"] == "clarify"
    answer = ask(question, conversation_id=options["conversationId"], object_id="B-S01-F01")
    assert answer["routes"][0]["sceneId"] == "B-SC01"
    assert {c["kind"] for c in answer["citations"]} == {"claim", "observation"}
    assert ask("不存在的飛碟在哪裡？")["status"] == "not_found"
    print("Verified objects:", len(data["objects"]))


if __name__ == "__main__":
    verify()
