import httpx
import pytest

from src import learning_assistant as assistant


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(assistant, "CHAT_MODEL", "")
    monkeypatch.setattr(assistant, "EMBED_MODEL", "")


@pytest.mark.parametrize(
    ("question", "source_ids", "letters"),
    [
        ("How do I sign I?", ["letter-i"], ["I"]),
        ("What is the difference between R and U?", ["letter-r", "letter-u"], ["R", "U"]),
        ("Why is Z missing?", ["moving-letters"], []),
        ("How can I put two Ls in HELLO?", ["spell-message"], []),
        ("Why does the camera miss my hand?", ["photo-framing"], []),
        ("What's the weather tomorrow?", [], []),
    ],
)
def test_lesson_retrieval(question, source_ids, letters):
    reply = assistant.answer_question(question)

    assert [source.id for source in reply.sources] == source_ids
    assert reply.practice_letters == letters
    assert reply.mode == ("guide" if source_ids else "uncovered")


@pytest.mark.parametrize("sentence_ids", [[0], [2, 99]])
def test_rejects_invented_evidence_ids(monkeypatch, sentence_ids):
    monkeypatch.setattr(assistant, "CHAT_MODEL", "test-model")
    draft = assistant.AnswerDraft(sentence_ids=sentence_ids)
    monkeypatch.setattr(
        assistant, "ollama_request", lambda *args, **kwargs: {"message": {"content": draft.model_dump_json()}}
    )

    reply = assistant.answer_question("How can I put two Ls in HELLO?")

    assert reply.mode == "guide"
    assert [source.id for source in reply.sources] == ["spell-message"]


def test_generated_answer_uses_only_the_selected_lesson_sentence(monkeypatch):
    monkeypatch.setattr(assistant, "CHAT_MODEL", "test-model")
    monkeypatch.setattr(
        assistant, "ollama_request",
        lambda *args, **kwargs: {"message": {"content": '{"sentence_ids":[3]}'}},
    )

    reply = assistant.answer_question("How can I put two Ls in HELLO?")

    assert reply.mode == "generated"
    assert reply.answer == (
        "For consecutive copies of a letter, such as the two Ls in HELLO, "
        "lower your hand between the two signs."
    )


def test_comparisons_keep_original_handshape_instructions(monkeypatch):
    def must_use_lesson_text(*args, **kwargs):
        pytest.fail("The model can alter finger positions")

    monkeypatch.setattr(assistant, "draft_answer", must_use_lesson_text)
    reply = assistant.answer_question("R vs U?")

    assert "Cross your middle finger" in reply.answer
    assert "touching side by side" in reply.answer


def test_guide_when_ollama_is_unreachable(monkeypatch):
    def unreachable(*args, **kwargs):
        raise httpx.ConnectError("Ollama stopped")

    monkeypatch.setattr(assistant, "CHAT_MODEL", "test-model")
    monkeypatch.setattr(assistant, "ollama_request", unreachable)

    reply = assistant.answer_question("Why does the camera miss my hand?")

    assert reply.mode == "guide"
    assert reply.sources[0].url == "#exercice"
