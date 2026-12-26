"""Exercise completion and deadline handling without dispatching a real agent."""
import unittest
from unittest.mock import patch

from sequencer import goal_runner


class PollTests(unittest.TestCase):
    def simulate(self, end, interval=goal_runner.DEFAULT_POLL_SECONDS):
        elapsed = 0

        def advance(seconds):
            nonlocal elapsed
            elapsed += seconds

        with patch.object(goal_runner, "time") as clock, patch.object(
            goal_runner.subprocess, "run"
        ) as probe:
            clock.monotonic.side_effect = lambda: elapsed
            clock.sleep.side_effect = advance
            probe.side_effect = lambda *a, **kw: goal_runner.subprocess.CompletedProcess(
                a[0], int(elapsed >= end)
            )
            result = goal_runner._poll_tmux_done("example", 1, interval)
            probe.assert_called_with(
                ["tmux", "has-session", "-t", "example"], capture_output=True
            )
            return result, elapsed

    def test_ends_between_polls(self):
        self.assertEqual(self.simulate(0), ((True, "session_ended"), 0))
        self.assertEqual(self.simulate(0.1), ((True, "session_ended"), 2))
        self.assertEqual(self.simulate(0.1, 30), ((True, "session_ended"), 30))

    def test_long_interval_cannot_oversleep_deadline(self):
        self.assertEqual(self.simulate(90, 45), ((False, "timeout"), 60))

    def test_invalid_interval_rejected_before_launch(self):
        with self.assertRaises(SystemExit) as error:
            goal_runner.main(["example", "--live-dispatch", "--poll-interval-seconds", "0"])
        self.assertEqual(error.exception.code, 2)
