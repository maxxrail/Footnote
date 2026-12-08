"""The post-check's sentence rules (ADR 0011): which sentences go back for repair."""

from __future__ import annotations

from analyst.agent.coverage import SEARCH_TALK, claim_problems


def test_uncovered_claims_use_the_judges_coverage_rules() -> None:
    text = (
        "## Revenue drivers\n\n"
        "Bank of America says Global Markets had a strong 2025.\n\n"
        "The 10-K lists three drivers [^1]:\n"
        "- higher trading revenue\n"
        "- tighter spreads on loans\n\n"
        "Fees rose on deal volume. Lending was flat [^2].\n\n"
        "In short:"
    )
    p = claim_problems(text)
    # the heading, the list under a cited lead-in, the sentence its line's marker covers
    # and a short connector are not flagged; the uncited opening claim is
    assert p.uncovered == ["Bank of America says Global Markets had a strong 2025."]
    assert p.search_talk == []


def test_search_talk_is_flagged_even_with_a_marker() -> None:
    for s in [
        "The excerpt I retrieved cuts off before the second element [^1].",
        "The excerpts I retrieved don't include the Azure growth rate.",
        "The excerpt retrieved shows only the first element in full:",
        "I did not see the rest of the MG&A explanation.",
        "The data I pulled doesn't give a separate figure.",
        "The passages do not describe how it is calculated [^2].",
        "The search excerpts did not include the segment revenue.",
    ]:
        assert SEARCH_TALK.search(s), s
        assert claim_problems(s).search_talk == [s]


def test_plain_statements_about_the_filings_are_not_search_talk() -> None:
    ok = [
        "The 10-K's risk factors describe export controls [^1].",
        "Revenue from the search business grew [^1].",  # "search" as a product
        "Segment revenue is not in the filings.",
        "Tesla isn't covered by these filings.",
        "The company's results were cut by weaker demand [^1].",
        # the filings' own words, not the search (review finding)
        "Export controls cut off sales of H20 chips to China [^1].",
        "The 10-K says we could not access the commercial paper market [^1].",
        "The text of the 10-K was truncated in the EDGAR filing [^1].",
        # the plain absence statement the repair message asks for
        "The segment split is not in the filings I retrieved.",
    ]
    for s in ok:
        p = claim_problems(s)
        assert p.search_talk == [] and p.uncovered == [], s


def test_search_talk_phrasings_from_stored_runs_stay_flagged() -> None:
    """Real phrasings from the 2026-12 eval runs, kept flagged after "cut off" and
    "truncated" were narrowed to sentences about the excerpts."""
    for s in [
        "The Jan 2026 excerpt is cut off mid-sentence.",
        "The excerpt cuts off after the economic-conditions item, so the list may continue.",
        "The retrieved excerpts were truncated, so the full text may contain further items.",
        "The excerpts cut off before the second and third elements, so I can't state them.",
        "It begins a sentence about AI agents, but the text I have cuts off there [^1].",
        "The 2026 filing's wording was cut off in the excerpt I retrieved.",
    ]:
        assert claim_problems(s).search_talk == [s], s
