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
        ("Where is the letter I in ASL?", ["letter-i"], ["I"]),
        ("What is the difference between R and U?", ["compare-r-u", "letter-r", "letter-u"], ["R", "U"]),
        ("P vs K?", ["compare-k-p", "letter-p", "letter-k"], ["P", "K"]),
        ("U gets mistaken for V", ["compare-u-v", "letter-u", "letter-v"], ["U", "V"]),
        ("How do I trace J?", ["motion-j"], []),
        ("How do I sign Z?", ["motion-z"], []),
        ("Why is Z missing?", ["moving-letters"], []),
        ("How can I put two Ls in HELLO?", ["spell-message"], []),
        ("How do I fingerspell BOOK?", ["drill-book"], []),
        ("Can I upload a HEIC photo?", ["practice-photo-file"], []),
        ("Can I fingerspell with my left hand?", ["basics-dominant-hand"], []),
        ("Why does the camera miss my hand?", ["photo-framing"], []),
        ("Why can't the camera detect my hand?", ["photo-framing"], []),
        ("How can I remove the wrong letter I added in Spell?", ["spell-correct-message"], []),
        ("The webcam in Spell only added the first letter.", ["spell-ready-next"], []),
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

    assert "cross your middle finger" in reply.answer
    assert "touching side by side" in reply.answer


def test_expanded_corpus_has_unique_cards_and_direct_routes():
    index = assistant.lesson_index()

    assert len(index.lessons) == len({lesson.id for lesson in index.lessons}) == 63
    assert len(index.comparisons) == 8
    assert len(index.word_drills) == 10
    assert set(index.motion_lessons) == {"J", "Z"}
    for pair, lesson_id in index.comparisons.items():
        first, second = sorted(pair)
        assert index.search(f"{first} vs {second}?") == [lesson_id]
    for word, lesson_id in index.word_drills.items():
        reply = assistant.answer_question(f"Spell {word}")
        assert [source.id for source in reply.sources] == [lesson_id]
        assert ", ".join(word) in reply.answer
        assert reply.sources[0].url == "#spell"


def test_background_embeddings_cover_every_corpus_entry(monkeypatch):
    index = assistant.LessonIndex()
    received = []

    def embed_batch(texts, timeout):
        received.extend(texts)
        return assistant.np.ones((len(texts), 2))

    monkeypatch.setattr(assistant, "EMBED_MODEL", "test-model")
    monkeypatch.setattr(assistant, "embed", embed_batch)
    index.warm_embeddings()

    assert tuple(received) == index.search_texts
    assert index.embedding_index.shape == (63, 2)


def test_guide_when_ollama_is_unreachable(monkeypatch):
    def unreachable(*args, **kwargs):
        raise httpx.ConnectError("Ollama stopped")

    monkeypatch.setattr(assistant, "CHAT_MODEL", "test-model")
    monkeypatch.setattr(assistant, "ollama_request", unreachable)

    reply = assistant.answer_question("Why does the camera miss my hand?")

    assert reply.mode == "guide"
    assert reply.sources[0].url == "#exercice"
