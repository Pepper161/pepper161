import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch
from generate_extras import habits, snake, skyline, main, MYT


class Charts(unittest.TestCase):
    def test_full_year_and_wrap(self):
        for offset in range(7):
            days = {date(2026, 1, 1)+timedelta(days=i+offset): i%12 for i in range(365)}
            self.assertEqual(skyline(days, "dark").count("<title>"), 366)
            still = snake(days, "light", False)
            self.assertEqual(still.count("<rect "), 366)
            self.assertNotIn("<animate", still)
            self.assertEqual(snake(days, "dark", True).count("<animateMotion"), 9)

    def test_commit_chart(self):
        times = [datetime(2026, 1, 1, 22, tzinfo=MYT)]*100
        chart = habits(times, "light")
        self.assertIn(">100</text>", chart)
        self.assertEqual(chart.count("<rect "), 25)

    @patch("generate_extras.commit_times", side_effect=TimeoutError)
    @patch("generate_extras.save")
    def test_search_failure_preserves_habits(self, save, search):
        with patch("builtins.print") as log:
            main()
        log.assert_called_once()
        self.assertIn("Keeping previous commit charts", log.call_args.args[0])
        self.assertEqual(save.call_count, 6)
        self.assertFalse(any(call.args[0] == "habits" for call in save.call_args_list))
