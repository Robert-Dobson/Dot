import pandas as pd
import pytest

from dot_bot.services.step_processor import StepProcessor


def example_data():
    # Taken from a real example from StepUp app, but with some unneccessary columns removed
    return {
        "Total Steps": [2351258, 1436028, 879134],
        "Avg Daily Steps": [11304, 6326, 5860],
        "2026-12-05": [16732, 0, 9874],
        "2026-12-06": [4236, 18921, 11247],
        "2026-12-07": [20987, 14563, 305],
        "2026-12-08": [15620, 9871, 7742],
        "2026-12-09": [9248, 17104, 13420],
        "2026-12-10": [18376, 6218, 0],
        "2026-12-11": [10792, 15439, 8926],
        "2026-12-12": [22140, 11583, 4751],
        "2026-12-13": [6319, 20754, 18368],
        "2026-12-14": [14187, 8942, 12305],
        "2026-12-15": [17654, 2389, 0],
        "2026-12-16": [5287, 13268, 15982],
        "2026-12-17": [19431, 10172, 6724],
        "2026-12-18": [19584, 6362, 60],
        "2026-12-19": [13716, 1075, 124],
    }


def test_step_processor_values():
    df = pd.DataFrame(example_data())
    processor = StepProcessor(df, now=pd.Timestamp("2026-12-20"))

    assert processor.total_steps == 4666420
    assert pytest.approx(processor.average_steps, abs=1e-3) == 7830.0

    assert processor.current_week.total_steps == 212703
    assert pytest.approx(processor.current_week.average_steps, abs=1e-3) == 10128.71429
    assert processor.current_week.num_of_missing_data == 0
    assert processor.current_week.num_of_people_missing == 0

    assert processor.previous_week.total_steps == 241489
    assert pytest.approx(processor.previous_week.average_steps, abs=1e-3) == 11499.47619
    assert processor.previous_week.num_of_missing_data == 0
    assert processor.previous_week.num_of_people_missing == 0


def test_step_processor_missing_data():
    data = example_data()
    # Introduce some missing data
    data["2026-12-18"][1] = None
    data["2026-12-17"][1] = None
    data["2026-12-17"][2] = None
    df = pd.DataFrame(data)
    processor = StepProcessor(df, now=pd.Timestamp("2026-12-20"))

    assert processor.current_week.total_steps == 189445
    assert pytest.approx(processor.current_week.average_steps, abs=1e-3) == 10524.72222
    assert processor.current_week.num_of_missing_data == 3
    assert processor.current_week.num_of_people_missing == 2


def test_step_processor_report_format():
    df = pd.DataFrame(example_data())
    processor = StepProcessor(df, now=pd.Timestamp("2026-12-20"))
    report = processor.get_report()

    assert "Walking Report (2026-12-13 to 2026-12-19):" in report
    assert "- 212703 total steps (-28786 steps)" in report
    assert "- This is 162.08 kilometers!" in report
    assert "- 10128.71 average steps per person per day (-1370.76 steps)" in report
    assert "- This is an average of 7.72 kilometers a day!" in report
    assert "Therefore, as of 2026-12-19:" in report
    assert "- Total step count: 4666420" in report
    assert "- Total distance (km): 3555.81" in report
    assert "- Average step count: 7830.0" in report


def test_step_processor_report_with_missing_data():
    data = example_data()
    # Introduce some missing data
    data["2026-12-18"][1] = None
    data["2026-12-17"][1] = None
    data["2026-12-17"][2] = None
    df = pd.DataFrame(data)
    processor = StepProcessor(df, now=pd.Timestamp("2026-12-20"))
    report = processor.get_report()

    assert "Note: There are 3 entries missing across 2 people" in report


def test_step_processor_throws_on_invalid_csv():
    # Create a DataFrame with missing required columns
    data = {
        "Some Other Column": [1, 2, 3],
        "Another Column": [4, 5, 6],
    }
    df = pd.DataFrame(data)

    with pytest.raises(KeyError):
        StepProcessor(df, now=pd.Timestamp("2026-12-20"))
