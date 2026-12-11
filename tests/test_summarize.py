from sermons.summarize import details_from_output, split_tags


def test_title_is_trimmed_and_anchor_read():
    text = "Title: How to Defend Yourself Against Spiritual Attacks\nAnchor: Ephesians 6:10-18\nMain: Prayer"
    out = details_from_output(text, "How to Defend Yourself Against Spiritual Attacks (Ephesians 6)")
    assert out == {"title": "How to Defend Yourself Against Spiritual Attacks", "anchor": "Ephesians 6:10-18"}


def test_topical_sermon():
    assert details_from_output("Title: Rest\nAnchor: topical\n", "Rest") == {"topical": True}


def test_a_rewritten_title_is_refused():
    # The model may remove words, never add or change them.
    assert "title" not in details_from_output("Title: Finding True Rest in God", "The Formula for Rest")


def test_an_anchor_that_is_not_a_reference_is_dropped():
    assert details_from_output("Anchor: the armour of God", "Any") == {}


def test_summary_is_split_before_the_title_line():
    summary, tags = split_tags("A summary.\n\nTitle: Rest\nAnchor: topical\nMain: Prayer")
    assert summary == "A summary." and tags.lstrip().startswith("Title:")


def test_a_more_exact_anchor_wins_over_a_whole_chapter():
    from sermons.build import narrows

    assert narrows("Ephesians 6:10-20", "Ephesians 6")
    assert narrows("Romans 8:28", "Romans")
    assert narrows("Matthew 5:3-12", "Matthew 5-7")
    assert not narrows("Ephesians 5:1-2", "Ephesians 6")  # another chapter
    assert not narrows("Ephesians 6:10-20", "Ephesians 6:10-18")  # already has verses
    assert not narrows("Ephesians 6", "Ephesians 6")  # no more exact
    assert not narrows("Mark 4:1-34", "Ephesians 6")  # another book
    assert not narrows("", "Ephesians 6")
