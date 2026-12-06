"""0.24.0: Aufgeräumt - Suchleiste mit einem Filter-Fenster, beschriftete Ergebnisleiste,
Detailseite mit Einordnung (Tags, Listen, Anmerkung), ruhigerer Hinzufügen-Dialog."""

from __future__ import annotations

from datetime import datetime

from app.models import Post


def _add(client, url, tags=""):
    assert client.post("/posts", data={"url": url, "tags": tags, "csrf_token": client.csrf}).status_code == 303


def _done(harness, n):
    with harness.db() as db:
        for i, p in enumerate(db.query(Post).order_by(Post.id)):
            p.text, p.status, p.posted_at = f"Text {i}", "done", datetime(2026, 1, 1 + i)
        db.commit()


def test_archive_one_filter_button_and_labelled_tools(user_client, harness):
    _add(user_client, "https://x.com/a/status/1", tags="klima")
    _add(user_client, "https://x.com/a/status/2")
    _done(harness, 2)
    page = user_client.get("/").text
    bar = page[page.index('class="atb"'):page.index('class="search-tags"')]
    assert bar.count("<button") == 1 and "Filter</span>" in bar and "atb-sort" not in bar  # Suche + ein Knopf
    sheet = page[page.index('id="filter-dialog"'):page.index("</dialog>", page.index('id="filter-dialog"'))]
    for part in ('data-tag-toggle="klima"', 'data-date-preset="30"', 'name="platform"', 'name="author"', 'name="list"', 'name="original"'):
        assert part in sheet, part
    assert "2 Postings anzeigen" in sheet
    tools = page[page.index('class="results-tools"'):page.index('id="post-grid"')]
    assert "Auswählen" in tools and "Ansicht" in tools and "Darstellung" in tools and "Sortierung" in tools
    assert 'href="/collage' not in tools and "Suche merken</button>" not in page            # nur mit aktiver Suche
    hits = user_client.get("/?tags=klima").text
    assert "Suche merken</button>" in hits and "Alle entfernen" in hits and 'href="/collage?tags=klima"' in hits
    assert 'data-filters="1"' in hits and 'class="count-badge">1<' in hits


def test_sort_links_keep_filters_and_hidden_sort(user_client, harness):
    _add(user_client, "https://x.com/a/status/1", tags="klima")
    _done(harness, 1)
    page = user_client.get("/?tags=klima&sort=posted_old").text
    assert 'href="/?tags=klima&amp;sort=new"' in page and 'aria-checked="true" href="/?tags=klima&amp;sort=posted_old"' in page
    assert '<input type="hidden" name="sort" value="posted_old">' in page
    assert '<input type="hidden" name="sort"' not in user_client.get("/").text   # Standard folgt der Einstellung


def test_detail_facts_and_actions(user_client, harness):
    _add(user_client, "https://x.com/a/status/1", tags="klima")
    _done(harness, 1)
    html = user_client.get("/posts/1").text
    facts = html[html.index('class="lead-facts"'):html.index("</dl>", html.index('class="lead-facts"'))]
    assert "<dt>Tags</dt>" in facts and "<dt>Listen</dt>" in facts and "<dt>Anmerkung</dt>" in facts
    assert "#klima" in facts and "Listen wählen" in facts and "Anmerkung schreiben" in facts
    assert 'data-nav="newer"' in html and ">Neuer</span>" in html and ">Älter</span>" in html
    assert "Link zum Original" in html and "Quellenangabe</button>" in html and "Zitieren" not in html
    assert 'class="card fold-group"' in html and "badge status-done" not in html


def test_new_colors(user_client):
    css = user_client.get("/static/style.css").text
    tail = css[css.rindex("0.24 – Farben"):]
    assert "--bg:        light-dark(#f3f5f7, #0c1013)" in tail and "--accent:    light-dark(#0b6b6d, #4fd1c5)" in tail
    assert "#f4f3ef" not in tail and "Petrol" in user_client.get("/settings/darstellung").text


def test_add_dialog_calmer(user_client):
    page = user_client.get("/add").text
    assert "Archivieren</button>" in page and "Als Thread hinzufügen" in page and 'class="add-foot"' in page
    assert "Unterstützt: x.com" not in page and "paste-label" in page
