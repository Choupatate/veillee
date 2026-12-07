import os

from waitress import serve

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5011))
    # Waitress refuses bodies over 1 GiB by default, which is exactly a video
    # at F74's limit plus the form around it: a little headroom.
    serve(app, host="0.0.0.0", port=port, max_request_body_size=1100 * 1024 * 1024)
