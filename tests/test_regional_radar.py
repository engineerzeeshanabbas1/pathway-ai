from types import SimpleNamespace
from views.regional_radar import _category, _in_region


def test_region_filter_keeps_global_opportunities_visible_in_selected_regions():
    global_item = SimpleNamespace(host_countries=["Global"])
    uk_item = SimpleNamespace(host_countries=["United Kingdom"])
    assert _in_region(global_item, "Asia")
    assert _in_region(global_item, "Africa")
    assert _in_region(uk_item, "Europe")
    assert not _in_region(uk_item, "Asia")


def test_competitions_are_listed_in_hackathons_tab_but_keep_original_category_label():
    item = SimpleNamespace(category="Competition", title="NASA Space Apps Challenge", description="Global competition")
    assert _category(item) == "Hackathons"
    assert item.category == "Competition"
