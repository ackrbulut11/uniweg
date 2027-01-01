import csv

from app.catalog import CONFIG_DIR, load_catalog


def test_every_university_with_sources_is_on_the_map():
    with (CONFIG_DIR.parent / "data" / "sources.csv").open(encoding="utf-8", newline="") as file:
        universities = {row["university"] for row in csv.DictReader(file)}
    catalog = load_catalog()
    assert universities <= set(catalog.university_cities)
    assert set(catalog.university_cities.values()) <= set(catalog.cities)


def test_coordinates_are_in_germany():
    for name, city in load_catalog().cities.items():
        assert 47.2 < city.lat < 55.1 and 5.8 < city.lon < 15.1, name
