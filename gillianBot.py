# --- Web server and bot runner --- #

def simple_app(environ, start_response):
    if environ['PATH_INFO'] == '/':
        html = """
        <html>
        <head><title>ZAMBIAN WIKIPEDIA</title></head>
        <body style="font-family:sans-serif;">
        <h2 style="color:green;">ZAMBIAN WIKIPEDIA</h2>
        <button onclick="runBot()" style="padding:10px 20px;font-size:16px;">Run Bot</button>
        <div id="result" style="margin-top:20px;"></div>
        <script>
        function runBot() {
            fetch('/run-bot')
                .then(r => r.text())
                .then(data => document.getElementById('result').innerHTML = data)
                .catch(e => document.getElementById('result').innerHTML = 'Error running bot!');
        }
        </script>
        </body>
        </html>
        """
        start_response('200 OK', [('Content-type', 'text/html; charset=utf-8')])
        return [html.encode('utf-8')]

    elif environ['PATH_INFO'] == '/run-bot':
        try:
            run_bot()
            start_response('200 OK', [('Content-type', 'text/plain; charset=utf-8')])
            return [b'Bot run completed. Check logs for details.']
        except Exception as e:
            start_response('500 Internal Server Error', [('Content-type', 'text/plain; charset=utf-8')])
            return [f"Error: {str(e)}".encode('utf-8')]

    else:
        start_response('404 Not Found', [('Content-type', 'text/plain; charset=utf-8')])
        return [b'Not Found']

# --- Main bot logic --- #
def run_bot():
    config = load_config()
    last_ts = load_last_timestamp()
    revisions = fetch_wikipedia_changes(last_ts)
    filtered = filter_minor_edits(revisions)
    for rev in filtered:
        diff = get_textual_diff(rev["old"], rev["new"])
        summary = summarize_diff(diff)
        if summary:
            post_to_facebook(summary, rev["url"], config)
        save_last_timestamp(rev["timestamp"])
    articles = fetch_zambian_articles()
    for art in articles:
        post_to_facebook(f"Learn about {art['title']} on Wikipedia!", art["url"], config)

# --- Run server --- #
if _name_ == "_main_":
    print("Serving on port 5000...")
    with make_server('', 5000, simple_app) as httpd:
        httpd.serve_forever()