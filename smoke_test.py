import json
import os

from crawler import fetch_posts


def main():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sites.json")
    with open(path, "r", encoding="utf-8") as f:
        sites = json.load(f)

    for post in fetch_posts(sites[0]):
        print(post["id"], post["date"], post["title"])


if __name__ == "__main__":
    main()
