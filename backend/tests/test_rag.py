from app.services.rag import build_context, format_time, parse_citations
from app.services.vector_store import SearchHit


def make_hits() -> list[SearchHit]:
    return [
        SearchHit(chunk_id="vid_00040", text="first excerpt", start=2432.0, end=2491.0, score=0.77),
        SearchHit(chunk_id="vid_00037", text="second excerpt", start=2244.0, end=2309.0, score=0.76),
        SearchHit(chunk_id="vid_00059", text="third excerpt", start=3552.0, end=3616.0, score=0.75),
    ]


def test_format_time_minutes_and_hours():
    assert format_time(2432) == "40:32"
    assert format_time(3616) == "1:00:16"
    assert format_time(5) == "00:05"


def test_build_context_numbers_and_labels_each_excerpt():
    context = build_context(make_hits())
    assert context.startswith("[1] (40:32-41:31) first excerpt")
    assert "[2] (37:24-38:29) second excerpt" in context
    assert "[3] (59:12-1:00:16) third excerpt" in context


def test_build_context_with_no_hits_is_empty():
    assert build_context([]) == ""


def test_single_citation_maps_to_the_right_chunk():
    sources = parse_citations("AlphaFold was a breakthrough [2].", make_hits())
    assert len(sources) == 1
    assert sources[0].number == 2
    assert sources[0].chunk_id == "vid_00037"
    assert sources[0].start == 2244.0
    assert sources[0].end == 2309.0


def test_sources_are_ordered_by_first_citation_and_deduplicated():
    sources = parse_citations("A [2]. Then B [1]. And again A [2].", make_hits())
    assert [s.number for s in sources] == [2, 1]


def test_comma_and_adjacent_citations_are_both_understood():
    assert [s.number for s in parse_citations("Claim [1, 3].", make_hits())] == [1, 3]
    assert [s.number for s in parse_citations("Claim [1][2].", make_hits())] == [1, 2]


def test_out_of_range_citations_are_ignored():
    sources = parse_citations("Made up [0], [9], but real [1].", make_hits())
    assert [s.number for s in sources] == [1]


def test_answer_without_citations_has_no_sources():
    assert parse_citations("That is not covered in the video.", make_hits()) == []