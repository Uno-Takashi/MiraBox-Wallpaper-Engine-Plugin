"""The current wallpaper per monitor, from config.json's selected wallpapers (contracts/wallpaper-engine.md)."""

from wallpaper_controls.domain.current import CurrentWallpapers, parse_config


def config(selected, section="Account"):
    return {
        "WsiAccount": {"general": {}},  # the first section has no selection (seen on the user's PC)
        section: {"general": {"wallpaperconfig": {"selectedwallpapers": selected}}},
    }


def test_the_section_with_a_selection_is_used_not_the_first():
    current = parse_config(
        config({"Monitor0": {"file": "C:/Items/123/scene.pkg"}, "Monitor1": {"file": "C:\\Items\\9\\project.json"}})
    )
    assert current == CurrentWallpapers({0: "c:/items/123", 1: "c:/items/9"})
    assert current.monitors() == (0, 1)
    assert current.folder(1) == "c:/items/9" and current.folder(5) is None


def test_unknown_entries_make_that_monitor_unknown():
    current = parse_config(
        config(
            {
                "Monitor0": {"file": "C:/Items/1/scene.pkg", "playlist": {"name": "evening"}},
                "Monitor1": "C:/Items/2/scene.pkg",
                "Monitor2": {"file": ""},
                "Monitor3": {"file": 5},
                "Monitor99": {"file": "C:/Items/3/scene.pkg"},
                "Monitor16": {"file": "C:/Items/3/scene.pkg"},
                "Display0": {"file": "C:/Items/3/scene.pkg"},
            }
        )
    )
    assert current.folders == {0: None, 1: None, 2: None, 3: None}


def test_nothing_to_read():
    assert parse_config(None) is None
    assert parse_config([]) is None
    assert parse_config({"a": 1, "b": {"general": {"wallpaperconfig": {}}}}) is None
    assert parse_config(config("not an object")) is None


def test_shows():
    current = CurrentWallpapers({0: "c:/items/1", 1: "c:/items/1", 2: None})
    assert current.shows("c:/items/1", 0) and current.shows("c:/items/1", 1) and not current.shows("c:/items/1", 2)
    assert not current.shows("c:/items/1", None)  # monitor 2 is unknown: "all" cannot be claimed
    both = CurrentWallpapers({0: "c:/items/1", 1: "c:/items/1"})
    assert both.shows("c:/items/1", None) and not both.shows("c:/items/2", None)
    assert not CurrentWallpapers({}).shows("c:/items/1", None)
