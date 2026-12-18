import datetime as dt
from dataclasses import dataclass

import pandas as pd


def _steps_to_km(steps: int, stride_length_m: float = 0.762) -> float:
    distance_km = (steps * stride_length_m) / 1000
    return round(distance_km, 2)


def _get_formatted_date(now, days_offset):
    date = now - dt.timedelta(days=days_offset)
    return date.strftime("%Y-%m-%d")


class StepProcessor:
    def __init__(self, data_frame: pd.DataFrame, now=dt.datetime.now()):
        """Processes a dataframe containing step data"""
        self.data_frame = data_frame
        self.total_steps = self.data_frame["Total Steps"].sum(numeric_only=True)
        self.average_steps = self.data_frame["Avg Daily Steps"].mean(numeric_only=True)

        self.current_week_start, self.current_week_end = _get_formatted_date(now, 7), _get_formatted_date(now, 1)
        self.current_week = self._calculate_week(self.current_week_start, self.current_week_end)
        self.previous_week = self._calculate_week(_get_formatted_date(now, 14), _get_formatted_date(now, 8))

    @dataclass
    class WeekResult:
        total_steps: int
        average_steps: float
        num_of_missing_data: int
        num_of_people_missing: int

    def _calculate_week(self, from_time: str, to_time: str) -> WeekResult:
        """Calculates the total and average steps for a given week, as well as the number of missing data points and the number of people with missing data."""
        # Both are formated as "YYYY-MM-DD"
        slice = self.data_frame.loc[:, from_time:to_time]
        total_steps = slice.sum(axis=None, numeric_only=True)
        average_steps = slice.mean(axis=None, numeric_only=True)
        num_of_missing_data = slice.isnull().values.ravel().sum()
        num_of_people_missing = slice.isnull().any(axis=1).sum()

        return self.WeekResult(total_steps, average_steps, num_of_missing_data, num_of_people_missing)

    def get_report(self) -> str:
        report = f"""Walking Report ({self.current_week_start} to {self.current_week_end}):
- {int(self.current_week.total_steps)} total steps ({int(self.current_week.total_steps - self.previous_week.total_steps):+} steps)
- This is {_steps_to_km(self.current_week.total_steps)} kilometers!
- {self.current_week.average_steps.round(2)} average steps per person per day ({(self.current_week.average_steps - self.previous_week.average_steps).round(2):+} steps)
- This is an average of {_steps_to_km(self.current_week.average_steps)} kilometers a day!"""

        if self.current_week.num_of_missing_data != 0:
            report += f"""
- Note: There are {self.current_week.num_of_missing_data} entries missing across {self.current_week.num_of_people_missing} people"""

        report += f""" 

Therefore, as of {self.current_week_end}:
- Total step count: {int(self.total_steps)}
- Total distance (km): {_steps_to_km(self.total_steps)}
- Average step count: {self.average_steps.round(2)}"""

        return report
