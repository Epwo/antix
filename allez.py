import requests
import time

TIMEOUT = 5
WIKI_API = "https://fr.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
forbidden_words = [
    "homme",
    "femme",
    "personne",
    "individu",
    "être humain",
    "mort",
    "naissance",
    "décès",
    "né",
    "née",
    "vivant",
    "biographie",
    "rue",
    "région",
]

from dico import is_in_lexique


def is_title_is_composed_of_lexique(title: str) -> bool:
    words = title.replace("-", " ").replace("_", " ").replace("'", " ").split()
    return all(is_in_lexique(word) for word in words)


def get_random_non_person():
    while True:
        print("-- new try --")
        # 1. Get random Wikipedia page
        try:
            r = requests.get(
                WIKI_API,
                params={
                    "action": "query",
                    "list": "random",
                    "rnnamespace": 0,
                    "rnlimit": 1,
                    "format": "json",
                },
                headers={"User-Agent": "AntixBot/1.0 (https://example.com)"},
            )
            r.raise_for_status()
            r = r.json()
        except Exception as e:
            if hasattr(e, "response") and e.response.status_code == 429:
                print(f"Rate limit exceeded, waiting {TIMEOUT} seconds...")
                time.sleep(TIMEOUT)
                continue
            print(f"Error fetching random page: {e}")

        page = r["query"]["random"][0]
        pageid = page["id"]
        title = page["title"]

        try:
            # 2. Get Wikidata ID
            r2 = requests.get(
                WIKI_API,
                params={
                    "action": "query",
                    "prop": "pageprops",
                    "pageids": pageid,
                    "format": "json",
                },
                headers={"User-Agent": "AntixBot/1.0 (https://example.com)"},
            ).json()
        except Exception as e:
            if hasattr(e, "response") and e.response.status_code == 429:
                print(f"Rate limit exceeded, waiting {TIMEOUT} seconds...")
                time.sleep(TIMEOUT)
                continue
            print(f"Error fetching pageprops for {title} ({pageid}): {e}")

        pages = r2["query"]["pages"]
        wikidata_id = None
        for p in pages.values():
            if "pageprops" in p and "wikibase_item" in p["pageprops"]:
                wikidata_id = p["pageprops"]["wikibase_item"]

        if not wikidata_id:
            # No Wikidata link → assume not a person
            return {"title": title, "wikidata": None}

        # 3. Query Wikidata to check "instance of"
        try:
            r3_resp = requests.get(
                WIKIDATA_API,
                params={
                    "action": "wbgetentities",
                    "ids": wikidata_id,
                    "format": "json",
                },
                headers={"User-Agent": "AntixBot/1.0 (https://example.com)"},  # always include this
                timeout=10,
            )
            r3_resp.raise_for_status()

            if "application/json" not in r3_resp.headers.get("Content-Type", ""):
                print(f"Invalid response from Wikidata for {wikidata_id}: {r3_resp.text[:200]}")
                continue  # skip and try another page

            r3 = r3_resp.json()
        except Exception as e:
            if hasattr(e, "response") and e.response.status_code == 429:
                print(f"Rate limit exceeded, waiting {TIMEOUT} seconds...")
                time.sleep(TIMEOUT)
                continue

            print(f"Error fetching Wikidata entity for {wikidata_id}: {e}")
            

        entity = r3["entities"][wikidata_id]
        claims = entity.get("claims", {})

        is_human = False
        if "P31" in claims:  # P31 = instance of
            for claim in claims["P31"]:
                try:
                    val = claim["mainsnak"]["datavalue"]["value"]["id"]
                    if val == "Q5":  # Q5 = Human
                        is_human = True
                        break
                except KeyError:
                    continue

        if not is_human:
            print(f"Found non-person: {title} ({wikidata_id})")
            if is_title_is_composed_of_lexique(title):
                print(f"Title is composed of lexique words: {title}")
                if not any(
                    forbidden_word in title.lower()
                    for forbidden_word in forbidden_words
                ):
                    return {
                        "title": title,
                        "wikidata": wikidata_id,
                        "summary": entity.get("descriptions", {})
                        .get("fr", {})
                        .get("value", ""),
                    }


# Demo
page = get_random_non_person()
print("Random non-person page:", page)
