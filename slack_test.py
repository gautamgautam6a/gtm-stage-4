"""Send the Stage 4 simulator through a temporary signed HTTP receiver."""
import os
import secrets
import threading
import aha_alert as app

if __name__ == "__main__":
    url = os.environ["SLACK_WEBHOOK_URL"]
    if not url.startswith("https://hooks.slack.com/services/T0CSXG34T2M/"):
        raise SystemExit("Expected the TranscribeAI webhook")
    key = secrets.token_bytes(32)
    with app.server(app.ROOT / "slack_test.db", key, 0, url) as receiver:
        thread = threading.Thread(target=receiver.serve_forever, daemon=True)
        thread.start()
        try:
            result = app.simulate(key, receiver.server_port)
            if result["pending"]:
                raise SystemExit("Delivery unconfirmed. Check Slack before retrying.")
        finally:
            receiver.shutdown()
            thread.join()
