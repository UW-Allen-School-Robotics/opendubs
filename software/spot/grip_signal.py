"""Spot's grip confirmation, pushed to the OpenDubs dashboard (decision 231).

When Spot's jaw holds the candy cane, the player POSTs one JSON message to the dashboard and sends it
again until the dashboard answers 2xx. Santa opens its hand only on that confirmation; with none it
keeps the cane, so a lost message never drops it. The player sends nothing when the grasp fails.

Both robots stop at the same point on the show clock, the task's confirm_by_s, which the message
carries. If Spot has no acknowledgement by then, it opens its jaw and backs away, and Santa keeps the
cane. Santa ignores a confirmation that reaches it after confirm_by_s. So the two never pull on the cane
together. The one case left is a message that arrives in time with its answer lost: Santa opens, Spot
opens too, and the cane falls.

The dashboard's endpoint is POST /api/choreo/signal/spot_grip (the Arms lane's spot_signal.py). It
answers 200 to Spot's address only, and counts resends that carry the same "id" once.

The dashboard's URL is a per-robot value, so it is not in the repo: --grip-url, else the file
~/.opendubs-spot/grip-url on the Orin. With neither, the player logs the confirmation, sends nothing,
and treats it as unacknowledged.
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request

URL_FILE = os.path.expanduser("~/.opendubs-spot/grip-url")
RETRY_S = 0.1


def configured_url(flag=None):
    if flag:
        return flag
    try:
        return open(URL_FILE).read().strip() or None
    except OSError:
        return None


def message(hand_off_id, task_id, show, show_s, confirm_by_s, jaw_open_pct):
    """show_s and confirm_by_s are on the show's clock, in seconds from its start, as the plan has them.
    hand_off_id is the same in every resend of one hand-off, so the dashboard counts it once."""
    return {"id": hand_off_id, "from": "spot", "event": "grip", "task": task_id, "show": show, "holding": True,
            "show_s": round(show_s, 3), "confirm_by_s": round(confirm_by_s, 3),
            "jaw_open_pct": round(jaw_open_pct, 1)}


class GripSignal:
    """One confirmation, sent on its own thread every RETRY_S until a 2xx answer or the deadline."""

    def __init__(self, url, log, retry_s=RETRY_S):
        self.url, self.log, self.retry_s = url, log, retry_s
        self.acked = threading.Event()
        self.tries = 0
        self.answer = None

    def send(self, body, deadline_wall):
        if not self.url:
            self.answer = "no url"
            self.log(f"grip confirmed ({body['task']}); no --grip-url, so nothing went to OpenDubs")
            return
        threading.Thread(target=self._run, args=(body, deadline_wall), daemon=True).start()

    def wait(self, deadline_wall):
        """True once acknowledged; False when deadline_wall (time.time()) passes first."""
        return self.acked.wait(max(0.0, deadline_wall - time.time()))

    def _run(self, body, deadline_wall):
        data = json.dumps(body).encode()
        while time.time() < deadline_wall:
            self.tries += 1
            try:
                req = urllib.request.Request(self.url, data=data, method="POST",
                                             headers={"content-type": "application/json"})
                timeout = max(0.05, min(1.0, deadline_wall - time.time()))
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    self.answer = r.status
                    if 200 <= r.status < 300:
                        self.acked.set()
                        self.log(f"OpenDubs acknowledged the grip ({body['task']}) after {self.tries} tries")
                        return
            except urllib.error.HTTPError as e:
                self.answer = e.code
            except (urllib.error.URLError, OSError) as e:
                self.answer = str(getattr(e, "reason", e))
            time.sleep(min(self.retry_s, max(0.0, deadline_wall - time.time())))
        self.log(f"OpenDubs did not acknowledge the grip by its deadline ({self.tries} tries, last answer "
                 f"{self.answer})")
