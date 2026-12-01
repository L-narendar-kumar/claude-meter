import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from claude_meter import sessions, usage

NOW = datetime(2026, 12, 1, 16, 0, tzinfo=timezone.utc)


class UsageTest(unittest.TestCase):
    def setUp(self):
        usage._state.update(data=None, error=None, next=0.0, wait=usage.INTERVAL)

    def test_caches_between_polls_and_backs_off_keeping_last_data(self):
        calls, t = [], [1000.0]
        good = {"five_hour": {"utilization": 40.0}}

        def fetch():
            calls.append(t[0])
            if len(calls) > 1:
                raise OSError("HTTP Error 429")
            return good

        clock = lambda: t[0]  # noqa: E731
        self.assertEqual(usage.summary(fetch, NOW, clock)[0], "5h 40%")
        t[0] += 60
        usage.summary(fetch, NOW, clock)
        self.assertEqual(len(calls), 1)  # cached, no second request within INTERVAL
        t[0] += usage.INTERVAL
        title, lines = usage.summary(fetch, NOW, clock)
        self.assertEqual(title, "5h 40%")  # last good data survives the 429
        self.assertIn("429", lines[-1])
        self.assertEqual(usage._state["wait"], usage.INTERVAL * 2)

    def test_summary(self):
        data = {
            "five_hour": {"utilization": 23.4, "resets_at": "2026-12-01T18:40:00.49+00:00"},
            "seven_day": {"utilization": 5.0, "resets_at": "2026-12-07T22:00:00+00:00"},
        }
        title, lines = usage.summary(fetch=lambda: data, now=NOW)
        self.assertEqual(title, "5h 23%")
        self.assertIn("23% used", lines[0])
        self.assertIn("(in 2h 40m)", lines[0])
        self.assertIn("(in 6d 6h)", lines[1])

    def test_missing_window(self):
        title, lines = usage.summary(fetch=lambda: {"five_hour": None}, now=NOW)
        self.assertEqual((title, lines), ("5h -", ["5-hour limit: no data", "Weekly limit: no data"]))

    def test_errors(self):
        def auth():
            raise usage.AuthError("Login expired")

        def net():
            raise OSError("offline")

        self.assertEqual(usage.summary(fetch=auth), ("5h ?", ["Login expired"]))
        self.setUp()
        self.assertIn("offline", usage.summary(fetch=net)[1][0])

    def test_reset_in_past_clamps_to_zero(self):
        self.assertIn("(in 0h 0m)", usage.fmt_reset(datetime(2026, 12, 1, tzinfo=timezone.utc), NOW))


class SessionsTest(unittest.TestCase):
    def test_app_bundle_is_outermost(self):
        exe = "/Applications/Visual Studio Code.app/Contents/Frameworks/Code Helper.app/Contents/MacOS/Code Helper"
        self.assertEqual(sessions.app_bundle(exe), "/Applications/Visual Studio Code.app")
        self.assertIsNone(sessions.app_bundle("/usr/bin/tmux"))

    def test_owner_is_top_ancestor_below_init(self):
        p = lambda pid, name: SimpleNamespace(pid=pid, name=lambda: name)  # noqa: E731
        chain = [p(5, "bash"), p(4, "code"), p(3, "code"), p(2, "systemd"), p(1, "systemd")]
        self.assertEqual(sessions._owner(chain).pid, 3)

    def test_is_editor(self):
        s = lambda app, path: sessions.Session(1, "x", "/x", app, path, [])  # noqa: E731
        self.assertTrue(sessions._is_editor(s("Visual Studio Code", "/Applications/Visual Studio Code.app")))
        self.assertTrue(sessions._is_editor(s("IntelliJ IDEA", "/Applications/IntelliJ IDEA.app")))
        self.assertTrue(sessions._is_editor(s("code", "/usr/share/code/code")))
        self.assertFalse(sessions._is_editor(s("Terminal", "/System/Applications/Utilities/Terminal.app")))
        self.assertFalse(sessions._is_editor(s("ptyxis", "/usr/bin/ptyxis")))

    def test_list_sessions_runs(self):
        self.assertIsInstance(sessions.list_sessions(), list)


if __name__ == "__main__":
    unittest.main()
