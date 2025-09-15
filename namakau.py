# --- Wikipedia fetching functions --- #

def fetch_revision_content(title, revid):
    config = load_config()
    params = {
        "action": "query",
        "prop": "revisions",
        "titles": title,
        "rvstartid": revid,
        "rvprop": "content",
        "format": "json"
    }
    url = config["wikipedia_api"] + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "WikipediaBot/1.0"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read())
            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                revs = page.get("revisions", [])
                if revs:
                    return revs[0].get("*", revs[0].get("content", ""))
            return ""
    except Exception as e:
        log_event("error", f"Revision fetch failed: {str(e)}")
        return ""

def fetch_wikipedia_changes(last_timestamp):
    config = load_config()
    params = {
        "action": "query",
        "list": "recentchanges",
        "rcprop": "title|ids|sizes|flags|timestamp|user|comment",
        "rclimit": "50",
        "rcdir": "newer",
        "rcshow": "!minor", # ignore minor edits
        "format": "json",
        "rcnamespace": 0 # only main namespace (articles)
    }
    if last_timestamp:
        params["rcstart"] = last_timestamp
    url = config["wikipedia_api"] + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "WikipediaBot/1.0"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read())
            revisions = []
            for rc in data.get("query", {}).get("recentchanges", []):
                if any(cat.lower() in rc["title"].lower() for cat in config["categories"]):
                    oldid = rc.get("old_revid")
                    revid = rc.get("revid")
                    page_url = f"https://en.wikipedia.org/wiki/{rc['title'].replace(' ', '_')}"
                    old_content = fetch_revision_content(rc["title"], oldid) if oldid else ""
                    new_content = fetch_revision_content(rc["title"], revid)
                    revisions.append({
                        "title": rc["title"],
                        "old": old_content,
                        "new": new_content,
                        "url": page_url,
                        "timestamp": rc["timestamp"]
                    })
            log_event("fetch", f"Fetched {len(revisions)} revisions")
            return revisions
    except Exception as e:
        log_event("error", f"Fetch failed: {str(e)}")
        return []

def filter_minor_edits(revisions):
    filtered = [rev for rev in revisions if rev["old"].strip() != rev["new"].strip()]
    log_event("filter", f"Filtered to {len(filtered)} major edits")
    return filtered

def get_textual_diff(old_content, new_content):
    return list(unified_diff(old_content.splitlines(), new_content.splitlines(), lineterm=""))

def summarize_diff(diff):
    changes = [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]
    if not changes:
        return ""
    summary = "Update: " + " ".join(changes)
    return summary[:280]

def post_to_facebook(summary, page_url, config):
    url = f"https://graph.facebook.com/{config['facebook_page_id']}/feed"
    payload = {
        "message": f"{summary}\n{page_url} {' '.join(config['hashtags'])}",
        "access_token": config["facebook_token"]
    }
    data = urllib.parse.urlencode(payload).encode()
    try:
        req = urllib.request.Request(url, data=data)
        with urllib.request.urlopen(req, timeout=5) as response:
            result = json.loads(response.read())
            if "id" in result:
                log_event("facebook", "Post successful")
                return {"status": "success", "id": result["id"]}
            return {"status": "failure", "error": result}
    except Exception as e:
        log_event("error", f"Facebook post failed: {str(e)}")
        return {"status": "failure", "error": str(e)}

def fetch_zambian_articles():
    config = load_config()
    articles = []
    for category in config["categories"]:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": category,
            "srlimit": 10,
            "format": "json"
        }
        url = config["wikipedia_api"] + "?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": "WikipediaBot/1.0"}
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read())
                for result in data.get("query", {}).get("search", []):
                    title = result["title"]
                    articles.append({
                        "title": title,
                        "url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                    })
        except Exception as e:
            log_event("error", f"Article fetch failed: {str(e)}")
    return articles 