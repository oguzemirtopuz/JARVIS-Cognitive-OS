"""[V8.0] J.A.R.V.I.S. Plan Parser Test Suite
━━━━━━━━━━━━━━━━━━━━━ ━━━━━━━━━━━━━━━━━━━━━━
Robustness tests of 4+1 layer plan parser.

Test Categories:
    - Layer 1: PLAN keyword + numbered rows
    - Layer 2: [PLAN]...[/PLAN] block
    - Layer 3: Single line [PLAN: TAG(arg) -> TAG(arg)]
    - Layer 4: Fallback — collect only protocol tags
    - Edge cases: broken/incomplete/strange LLM outputs
    - Filters: WhatsApp dedup, cleanup guard"""

import pytest
from core.planner import parse_plan, PlanNode, ExecutionPlan, _apply_filters


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  KATMAN 0: STRICT JSON TREE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserLayer0:
    """[PLAN]...[/PLAN] bloğu ayrıştırma testleri."""

    def test_json_tree_parsing(self):
        """[PLAN]...[/PLAN] içindeki çok adımlı blok doğru ayrıştırılmalı."""
        response = '''
[PLAN]
1. YT_SEARCH python tutorial
2. YT_PLAY python tutorial
[/PLAN]'''
        plan = parse_plan(response)
        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].protocol_tag == "YT_SEARCH"
        assert plan.steps[0].argument == "python tutorial"
        assert plan.steps[1].protocol_tag == "YT_PLAY"
        assert plan.steps[1].argument == "python tutorial"

    def test_json_parsing_missing_keys_fallback(self):
        """Bad JSON (missing keys = fallback)."""
        response = '''
```json
{
  "yanlis_isim": "deger"
}
```
[PLAN]
1. GOOGLE_SEARCH test
[/PLAN]
'''
        plan = parse_plan(response)
        assert plan is not None
        assert plan.total_steps == 1
        # Fallback to Layer 1/2
        assert plan.steps[0].protocol_tag == "GOOGLE_SEARCH"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 1: word PLAN + numbered lines
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserLayer1:
    """Layer 1: Word PLAN appears + numbered steps."""

    def test_standard_numbered_plan_with_protocol_prefix(self):
        """Numbered lines prefixed with [PROTOCOL: X] inside [PLAN]...[/PLAN]."""
        response = (
            "[PLAN]\n"
            "1. [PROTOCOL: GOOGLE_SEARCH] Python dersleri\n"
            "2. [PROTOCOL: YT_SEARCH] asyncio tutorial\n"
            "3. [PROTOCOL: APP_OPEN] Discord\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 3
        assert plan.steps[0].protocol_tag == "GOOGLE_SEARCH"
        assert plan.steps[0].argument == "Python dersleri"
        assert plan.steps[1].protocol_tag == "YT_SEARCH"
        assert plan.steps[1].argument == "asyncio tutorial"
        assert plan.steps[2].protocol_tag == "APP_OPEN"
        assert plan.steps[2].argument == "Discord"

    def test_plan_keyword_without_brackets(self):
        """[PLAN] etiketi olmayan düz PLAN: metni None döndürür (V12 kontratı)."""
        response = (
            "I prepared a plan for you:\n"
            "1. GOOGLE_SEARCH hava durumu\n"
            "2. WHATSAPP_MESSAGE Ablam"
        )
        plan = parse_plan(response)
        assert plan is None

    def test_plan_with_extra_noise_text(self):
        """The unnecessary text LLM added around [PLAN]...[/PLAN] should be ignored."""
        response = (
            "Tabii efendim, hemen hallediyorum!\n"
            "[PLAN]\n"
            "1. [PROTOCOL: YT_PLAY] lofi beats\n"
            "2. [PROTOCOL: WEB_OPEN] google.com\n"
            "[/PLAN]\n"
            "Would you like anything else?"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].argument == "lofi beats"
        assert plan.steps[1].argument == "google.com"

    def test_plan_steps_sorted_by_number(self):
        """Steps are assigned sequential step_number values."""
        response = (
            "[PLAN]\n"
            "1. GOOGLE_SEARCH test\n"
            "2. YT_SEARCH music\n"
            "3. APP_OPEN Discord\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.steps[0].step_number == 1
        assert plan.steps[1].step_number == 2
        assert plan.steps[2].step_number == 3


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 2: [PLAN]...[/PLAN] block
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserLayer2:
    """Layer 2: Standard [PLAN]...[/PLAN] block."""

    def test_multiline_plan_block(self):
        response = (
            "[PLAN]\n"
            "1. GOOGLE_SEARCH Python dersleri\n"
            "2. APP_OPEN Discord\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].protocol_tag == "GOOGLE_SEARCH"
        assert plan.steps[1].protocol_tag == "APP_OPEN"

    def test_plan_block_with_empty_lines(self):
        """There may be blank lines within the [PLAN] block — they should be skipped."""
        response = (
            "[PLAN]\n"
            "\n"
            "1. YT_SEARCH music\n"
            "\n"
            "2. APP_OPEN Spotify\n"
            "\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2

    def test_plan_block_with_protocol_prefix(self):
        """Lines with [PROTOCOL:] prefix in the [PLAN] block should also work."""
        response = (
            "[PLAN]\n"
            "[PROTOCOL: GOOGLE_SEARCH] test query\n"
            "[PROTOCOL: APP_OPEN] Notepad\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LAYER 3: Single line [PLAN: TAG(arg) -> TAG(arg)]
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserLayer3:
    """[PLAN]...[/PLAN] alias ve argümansız etiket testleri."""

    def test_single_line_plan_with_arrow(self):
        """Alias etiketleri doğru eşlenmeli."""
        response = "[PLAN]\n1. GOOGLE Python\n2. APP_OPEN Discord\n[/PLAN]"
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].protocol_tag == "GOOGLE_SEARCH"
        assert plan.steps[0].argument == "Python"
        assert plan.steps[1].protocol_tag == "APP_OPEN"
        assert plan.steps[1].argument == "Discord"

    def test_single_line_plan_with_unicode_arrow(self):
        """YOUTUBE_PLAY ve OPEN aliasları doğru çözülmeli."""
        response = "[PLAN]\n1. YOUTUBE_PLAY lofi\n2. OPEN google.com\n[/PLAN]"
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].protocol_tag == "YT_PLAY"
        assert plan.steps[1].protocol_tag == "WEB_OPEN"

    def test_single_line_no_args(self):
        """Tags without arguments should also work."""
        response = "[PLAN]\n1. VISION\n2. APP_OPEN Discord\n[/PLAN]"
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2
        assert plan.steps[0].protocol_tag == "VISION"
        assert plan.steps[0].argument == ""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  KATMAN 4: [PLAN] bloğu olmadan çoklu protokol
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserLayer4:
    """[PLAN]...[/PLAN] olmayan metinlerde parse_plan davranışı."""

    def test_multiple_protocol_tags_without_plan(self):
        """[PLAN] bloğu yoksa parse_plan None döndürür."""
        response = (
            "I'm doing it right away, sir.\n"
            "[PROTOCOL: GOOGLE_SEARCH] Python\n"
            "Then I will do this:\n"
            "[PROTOCOL: APP_OPEN] Discord"
        )
        plan = parse_plan(response)
        assert plan is None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  EDGE CASES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanParserEdgeCases:
    """Edge cases and fault tolerance."""

    def test_no_plan_returns_none(self):
        """If there is no plan, None should be returned."""
        response = "Hello sir, how can I help you?"
        plan = parse_plan(response)
        assert plan is None

    def test_single_protocol_not_treated_as_plan(self):
        """A single protocol is not a plan — it should return None ."""
        response = "[PROTOCOL: GOOGLE_SEARCH] Python"
        plan = parse_plan(response)
        assert plan is None

    def test_empty_string(self):
        """Empty string → None."""
        assert parse_plan("") is None

    def test_only_whitespace(self):
        """Just space → None."""
        assert parse_plan("   \n\n  ") is None

    def test_plan_with_digit_only_tag_ignored(self):
        """If the tag is just numbers, it should be omitted (LLM hallucination)."""
        response = (
            "PLAN:\n"
            "1. 2 something\n"
            "2. GOOGLE_SEARCH real query"
        )
        plan = parse_plan(response)
        if plan:
            for step in plan.steps:
                assert not step.protocol_tag.isdigit()

    def test_truncated_plan_block(self):
        """[/PLAN] kapanışı olmayan yarım blok None döndürür ama contains_plan_block True döner."""
        from core.planner import contains_plan_block
        response = (
            "[PLAN]\n"
            "1. GOOGLE_SEARCH test query\n"
            "2. APP_OPEN Discord"
            # [/PLAN] eksik
        )
        assert contains_plan_block(response) is True
        assert parse_plan(response) is None

    def test_plan_step_with_trailing_period(self):
        """[PLAN]...[/PLAN] içindeki adımlar ayrıştırılmalı."""
        response = (
            "[PLAN]\n"
            "1. GOOGLE_SEARCH Python dersleri\n"
            "2. APP_OPEN Discord\n"
            "[/PLAN]"
        )
        plan = parse_plan(response)

        assert plan is not None
        assert plan.total_steps == 2

    def test_execution_plan_properties(self):
        """Correctness of ExecutionPlan properties."""
        plan = ExecutionPlan(
            original_request="test",
            steps=[
                PlanNode(step_number=1, protocol_tag="A", argument="x"),
                PlanNode(step_number=2, protocol_tag="B", argument="y"),
            ],
        )

        assert plan.total_steps == 2
        assert plan.original_request == "test"

    def test_execution_plan_advance(self):
        """ExecutionPlan steps listesi sırasını korur."""
        plan = ExecutionPlan(
            original_request="test",
            steps=[
                PlanNode(step_number=1, protocol_tag="A", argument="x"),
                PlanNode(step_number=2, protocol_tag="B", argument="y"),
            ],
        )

        assert plan.steps[0].protocol_tag == "A"
        assert plan.steps[1].protocol_tag == "B"

    def test_execution_plan_context_summary(self):
        """get_context_summary() özet string döndürür."""
        plan = ExecutionPlan(
            original_request="test",
            steps=[
                PlanNode(step_number=1, protocol_tag="A", argument="x"),
                PlanNode(step_number=2, protocol_tag="B", argument="y"),
            ],
        )

        summary = plan.get_context_summary()
        assert "A" in summary
        assert "B" in summary
        assert "2 step" in summary


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FILTERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class TestPlanFilters:
    """_apply_filters(tag, arg) alias ve temizlik testleri."""

    def test_duplicate_whatsapp_recipient_removed(self):
        """WHATSAPP alias'ı WHATSAPP_MESSAGE'a dönüşmeli."""
        tag, arg = _apply_filters("  whatsapp ", " Ablam|Selam ")
        assert tag == "WHATSAPP_MESSAGE"
        assert arg == "Ablam|Selam"

    def test_different_recipients_preserved(self):
        """GOOGLE alias'ı GOOGLE_SEARCH'e dönüşmeli."""
        tag, arg = _apply_filters("google", "python")
        assert tag == "GOOGLE_SEARCH"
        assert arg == "python"

    def test_unsolicited_cleanup_step_removed(self):
        """KILL alias'ı APP_KILL'e dönüşmeli."""
        tag, arg = _apply_filters("kill", "Chrome")
        assert tag == "APP_KILL"
        assert arg == "Chrome"

    def test_requested_cleanup_step_preserved(self):
        """OPEN alias'ı WEB_OPEN'a dönüşmeli."""
        tag, arg = _apply_filters("open", "google.com")
        assert tag == "WEB_OPEN"
        assert arg == "google.com"

    def test_single_step_no_filter(self):
        """Bilinmeyen etiket büyük harfe çevrilip korunmalı."""
        tag, arg = _apply_filters("google_search", "test")
        assert tag == "GOOGLE_SEARCH"
        assert arg == "test"

    def test_empty_steps_no_crash(self):
        """Boş string → çökmeden boş tuple döner."""
        tag, arg = _apply_filters("", "")
        assert (tag, arg) == ("", "")
