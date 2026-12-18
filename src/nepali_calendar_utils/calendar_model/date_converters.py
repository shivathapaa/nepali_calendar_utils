from typing import List, Optional, Tuple
from nepali_calendar_utils.calendar_model.nepali_calendar_defaults import *
from nepali_calendar_utils.data.nepali_year_month_map import *
from nepali_calendar_utils.data.calendar_system import CalendarSystem
from nepali_calendar_utils.data.custom_calendar import *
from nepali_calendar_utils.data.month_calendar import MonthCalendar
from datetime import date, timedelta

class DateConverters:
    min_nepali_year = NepaliCalendarDefaults.NepaliYearRange[0]
    max_nepali_year = NepaliCalendarDefaults.NepaliYearRange[-1]
    min_english_year = NepaliCalendarDefaults.EnglishYearRange[0]
    max_english_year = NepaliCalendarDefaults.EnglishYearRange[-1]

    # Days from Baisakh 1 of min_nepali_year to Baisakh 1 of each later supported year,
    # indexed by ``year - min_nepali_year``.
    _cumulative_days_at_year_start = []

    # Index 0 is unused so a month number indexes directly.
    _english_days_in_month = (0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    _english_days_in_month_of_leap_year = (0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

    @staticmethod
    def _nepali_days_in_month_array(year: int):
        """Return the [0, m1..m12] day-count array for ``year``, raising a clear
        ValueError (rather than leaking a KeyError) when the year is out of table."""
        days = days_in_month_map.get(year)
        if days is None:
            raise ValueError(
                f"Out of Range: Nepali year {year} is out of the supported range "
                f"{DateConverters.min_nepali_year}..{DateConverters.max_nepali_year}."
            )
        return days

    @staticmethod
    def _supported_nepali_days_in_month_array(year: int):
        """Day counts for ``year`` as [0, m1..m12], so a month number indexes directly.

        Raises ValueError when ``year`` falls outside NepaliCalendarDefaults.NepaliYearRange.
        """
        if not (DateConverters.min_nepali_year <= year <= DateConverters.max_nepali_year):
            raise ValueError(
                f"Out of Range: Nepali year {year} is out of the supported range "
                f"{DateConverters.min_nepali_year}..{DateConverters.max_nepali_year}."
            )
        return DateConverters._nepali_days_in_month_array(year)

    @staticmethod
    def get_total_days_in_nepali_month(nepaliYYYY: int, nepaliMM: int) -> int:
        if not (1 <= nepaliMM <= 12):
            raise ValueError(f"Invalid month: {nepaliMM}. Must be between 1 and 12.")
        return DateConverters._nepali_days_in_month_array(nepaliYYYY)[nepaliMM]

    @staticmethod
    def convert_to_nepali_calendar(englishYYYY: int, englishMM: int, englishDD: int) -> CustomCalendar:
        if not DateConverters.is_english_date_in_conversion_range(englishYYYY, englishMM, englishDD):
            raise ValueError(f"Out of Range: English year {englishYYYY} is out of range to convert.")

        starting_english_date, starting_nepali_calendar = DateConverters.initialize_starting_dates(
            englishYYYY, False
        )

        english_base_date = date(
            year=starting_english_date.year,
            month=starting_english_date.month,
            day=starting_english_date.day_of_month
        )

        target_english_date = date(
            year=englishYYYY,
            month=englishMM,
            day=englishDD
        )

        total_days_difference = (target_english_date - english_base_date).days

        nepaliYYYY, nepaliMM, nepaliDD = (
            starting_nepali_calendar.year,
            starting_nepali_calendar.month,
            starting_nepali_calendar.day_of_month
        )
        day_of_week = starting_nepali_calendar.day_of_week

        day_of_year = starting_nepali_calendar.day_of_year
        week_of_year = starting_nepali_calendar.week_of_year
        week_of_month = starting_nepali_calendar.week_of_month

        first_day_of_month = starting_nepali_calendar.first_day_of_month
        last_day_of_month = starting_nepali_calendar.last_day_of_month

        total_days_in_month = DateConverters._nepali_days_in_month_array(nepaliYYYY)[nepaliMM]

        for _ in range(total_days_difference):
            nepaliDD += 1
            day_of_year += 1
            day_of_week += 1
            
            if day_of_week > 7:
                day_of_week = 1
                week_of_year += 1
                week_of_month += 1

            if nepaliDD > total_days_in_month:
                nepaliMM += 1
                nepaliDD = 1

                if nepaliMM > 12:
                    nepaliYYYY += 1
                    nepaliMM = 1
                    day_of_year = 1
                    week_of_year = 1

                week_of_month = 1
                total_days_in_month = DateConverters._nepali_days_in_month_array(nepaliYYYY)[nepaliMM]
                first_day_of_month = day_of_week

            remaining_days = total_days_in_month - nepaliDD
            last_day_of_month = (day_of_week + remaining_days) % 7 or 7

        return CustomCalendar(
            year=nepaliYYYY,
            month=nepaliMM,
            day_of_month=nepaliDD,
            day_of_week_in_month=(nepaliDD - 1) // 7 + 1,
            day_of_week=day_of_week,
            week_of_year=week_of_year,
            week_of_month=week_of_month,
            day_of_year=day_of_year,
            first_day_of_month=first_day_of_month,
            last_day_of_month=last_day_of_month,
            total_days_in_month=total_days_in_month,
            era=2
        )
        
    @staticmethod
    def convert_to_english_calendar(nepali_yyyy: int, nepali_mm: int, nepali_dd: int) -> CustomCalendar:
        if not DateConverters.is_nepali_calendar_in_conversion_range(nepali_yyyy, nepali_mm, nepali_dd):
            raise ValueError(f"Out of Range: Nepali year {nepali_yyyy} is out of range to convert.")

        starting_english_date, starting_nepali_calendar = DateConverters.initialize_starting_dates(nepali_yyyy, True)

        total_nep_days_count = DateConverters.calculate_total_nepali_days_count(
            starting_nepali_calendar, nepali_yyyy, nepali_mm, nepali_dd
        )

        english_yyyy, english_mm, english_dd = (
            starting_english_date.year,
            starting_english_date.month,
            starting_english_date.day_of_month,
        )

        day_of_week = starting_english_date.day_of_week
        day_of_year = starting_english_date.day_of_year
        week_of_year = starting_english_date.week_of_year
        week_of_month = starting_english_date.week_of_month

        first_day_of_month = starting_english_date.first_day_of_month
        last_day_of_month = starting_english_date.last_day_of_month

        total_days_in_month = DateConverters.get_total_days_in_english_month(english_yyyy, english_mm)

        for _ in range(total_nep_days_count):
            english_dd += 1
            day_of_week += 1
            day_of_year += 1

            if day_of_week > 7:
                day_of_week = 1
                week_of_year += 1
                week_of_month += 1

            if english_dd > total_days_in_month:
                english_mm += 1
                english_dd = 1
                week_of_month = 1

                if english_mm > 12:
                    english_yyyy += 1
                    english_mm = 1
                    day_of_year = 1
                    week_of_year = 1

                total_days_in_month = DateConverters.get_total_days_in_english_month(english_yyyy, english_mm)
                first_day_of_month = day_of_week

            remaining_days_of_the_month = total_days_in_month - english_dd
            last_day_of_month = (day_of_week + remaining_days_of_the_month) % 7

            if last_day_of_month == 0:
                last_day_of_month = 7

        return CustomCalendar(
            year=english_yyyy,
            month=english_mm,
            day_of_month=english_dd,
            first_day_of_month=first_day_of_month,
            last_day_of_month=last_day_of_month,
            day_of_week=day_of_week,
            day_of_week_in_month=(english_dd - 1) // 7 + 1,
            day_of_year=day_of_year,
            week_of_month=week_of_month,
            week_of_year=week_of_year,
            total_days_in_month=total_days_in_month,
            era=1,  # For English Date, the era is always 1 (for this library)
        )

     
    @staticmethod   
    def initialize_starting_dates(target_year: int, is_nepali_date: bool) -> tuple:
        """The English and Bikram Sambat pair a conversion counts forward from, taken one year
        before ``target_year``.

        Every supported year carries its own anchor, so a corrected month length in
        days_in_month_map changes dates in that year and the one after it, and no year beyond.
        """
        reference_date = (
            nepali_date_map.get(target_year - 1)
            if is_nepali_date
            else english_date_map.get(target_year - 1)
        )

        starting_english_date = (
            reference_date.englishDate
            if reference_date and reference_date.englishDate
            else NepaliCalendarDefaults.startingEnglishCalendar
        )
        starting_nepali_calendar = (
            reference_date.nepaliDate
            if reference_date and reference_date.nepaliDate
            else NepaliCalendarDefaults.startingNepaliCalendar
        )

        return starting_english_date, starting_nepali_calendar

    @staticmethod
    def calculate_english_days_difference(starting_date: date, target_date: date) -> int:
        return (target_date - starting_date).days
    

    @staticmethod
    def calculate_total_nepali_days_count(
        starting_nepali_calendar: CustomCalendar, nepali_yyyy: int, nepali_mm: int, nepali_dd: int
    ) -> int:
        total_nep_days_count = 0

        for year in range(starting_nepali_calendar.year, nepali_yyyy):
            days_in_year = DateConverters._nepali_days_in_month_array(year)
            for month in range(1, 13):
                total_nep_days_count += days_in_year[month]

        days_in_target_year = DateConverters._nepali_days_in_month_array(nepali_yyyy)
        for month in range(starting_nepali_calendar.month, nepali_mm):
            total_nep_days_count += days_in_target_year[month]

        total_nep_days_count += nepali_dd - starting_nepali_calendar.day_of_month

        return total_nep_days_count

    @staticmethod
    def get_nepali_month(nepali_year: int, nepali_month: int, added_months_count: int) -> NepaliMonthCalendar:
        new_year, new_month = DateConverters.adjust_year_and_month(nepali_year, nepali_month + added_months_count)

        return DateConverters.calculate_nepali_month_details(new_year, new_month)

    @staticmethod
    def get_nepali_calendar(simple_nepali_date: SimpleDate) -> CustomCalendar:
        return DateConverters.get_custom_calendar_using_day_month_year(
            day_of_month=simple_nepali_date.day_of_month,
            month=simple_nepali_date.month,
            year=simple_nepali_date.year,
            adjust_month=False
        )
        
    @staticmethod
    def nepali_days_in_between(start_date: SimpleDate, end_date: SimpleDate) -> int:
        if start_date.year > end_date.year:
            return -DateConverters.nepali_days_in_between(end_date, start_date)

        if not (
            DateConverters._is_existing_nepali_date(start_date)
            and DateConverters._is_existing_nepali_date(end_date)
        ):
            raise ValueError(
                f"Out of range: {start_date} or {end_date} is not a date in the supported "
                f"Bikram Sambat calendar."
            )

        start_offset = DateConverters.calculate_day_offset(start_date.year, start_date.year, start_date.month) + start_date.day_of_month
        end_offset = DateConverters.calculate_day_offset(start_date.year, end_date.year, end_date.month) + end_date.day_of_month

        return end_offset - start_offset

    @staticmethod
    def _is_existing_nepali_date(date: SimpleDate) -> bool:
        # A Bikram Sambat month runs 29 to 32 days depending on the year, so the day is held to
        # the table's length for that month rather than to the 32 any month could have.
        if not DateConverters.is_nepali_calendar_in_conversion_range(date.year, date.month, date.day_of_month):
            return False
        return date.day_of_month <= DateConverters._supported_nepali_days_in_month_array(date.year)[date.month]

    @staticmethod
    def get_custom_calendar_using_day_month_year(year: int, month: int, day_of_month: int, adjust_month: bool) -> CustomCalendar:
        month_details = DateConverters.calculate_nepali_month_details(year, month)

        if adjust_month:
            new_day_of_month = max(1, min(day_of_month, month_details.total_days_in_month))
        else:
            if not (1 <= day_of_month <= month_details.total_days_in_month):
                raise ValueError(f"Day {day_of_month} is out of range for month {month}.")
            new_day_of_month = day_of_month

        normalized_day_of_week = 7 if (month_details.first_day_of_month + new_day_of_month - 1) % 7 == 0 else (month_details.first_day_of_month + new_day_of_month - 1) % 7
        total_day_of_year = DateConverters.calculate_day_of_year(year, month, new_day_of_month)

        return CustomCalendar(
            year=year,
            month=month,
            day_of_month=new_day_of_month,
            total_days_in_month=month_details.total_days_in_month,
            first_day_of_month=month_details.first_day_of_month,
            last_day_of_month=month_details.last_day_of_month,
            day_of_week_in_month=(new_day_of_month - 1) // 7 + 1,
            day_of_week=normalized_day_of_week,
            era=2,
            day_of_year=total_day_of_year,
            week_of_month=DateConverters.calculate_week_of_month(
                day_of_month=new_day_of_month,
                first_day_of_month=month_details.first_day_of_month,
            ),
            week_of_year=DateConverters.calculate_week_of_year(
                total_day_of_year,
                DateConverters.calculate_nepali_month_details(year, 1).first_day_of_month,
            )
        )

    @staticmethod
    def adjust_nepali_date_for_day_adjustments(year: int, month: int, day_of_month: int, days_to_adjust: int) -> CustomCalendar:
        total_days_in_current_month = (
            days_in_month_map.get(year, [None])[month]
            if 1 <= month < len(days_in_month_map.get(year, [None]))
            else None
        )
        if total_days_in_current_month is None:
            raise ValueError(f"Invalid year {year} or month {month}.")

        if 1 <= day_of_month + days_to_adjust <= total_days_in_current_month:
            new_day = day_of_month + days_to_adjust
            return DateConverters.get_custom_calendar_using_day_month_year(year, month, new_day, True)

        if days_to_adjust > 0:
            remaining_days = days_to_adjust - (total_days_in_current_month - day_of_month + 1)
            new_month = month + 1
            new_year = year + 1 if new_month > 12 else year
            return DateConverters.adjust_nepali_date_for_day_adjustments(
                new_year, 1 if new_month > 12 else new_month, 1, remaining_days
            )
        else:
            new_month = month - 1
            new_year = year - 1 if new_month < 1 else year
            previous_month_days = days_in_month_map.get(new_year, [])[12 if new_month < 1 else new_month]

            if previous_month_days == 0:
                raise ValueError(f"Invalid year {new_year} or month {new_month}.")

            return DateConverters.adjust_nepali_date_for_day_adjustments(
                new_year,
                12 if new_month < 1 else new_month,
                previous_month_days,
                days_to_adjust + day_of_month,
            )
    
    @staticmethod
    def adjust_year_and_month(year: int, month: int) -> Tuple[int, int]:
        adjusted_year = year
        adjusted_month = month

        # Handle month overflow
        while adjusted_month > 12:
            adjusted_month -= 12
            adjusted_year += 1

        # Handle month underflow
        while adjusted_month < 1:
            adjusted_month += 12
            adjusted_year -= 1

        return adjusted_year, adjusted_month

    @staticmethod
    def calculate_nepali_month_details(nepali_year: int, nepali_month: int) -> NepaliMonthCalendar:
        """Return the grid geometry of a Bikram Sambat month: how many days it holds and the
        weekday its first and last day fall on, counting Sunday as 1.

        Raises ValueError when ``nepali_month`` is outside 1..12 or ``nepali_year`` falls outside
        NepaliCalendarDefaults.NepaliYearRange.
        """
        if nepali_month not in range(1, 13):
            raise ValueError(f"Invalid month: {nepali_month}. Must be between 1 and 12.")

        days_in_month = DateConverters._supported_nepali_days_in_month_array(nepali_year)
        total_days_in_month = days_in_month[nepali_month]

        starting_nepali_calendar = (
            nepali_date_map.get(nepali_year - 1, {}).nepaliDate
            if nepali_date_map.get(nepali_year - 1) else NepaliCalendarDefaults.startingNepaliCalendar
        )

        day_offset = DateConverters.calculate_day_offset(
            starting_nepali_calendar.year, nepali_year, nepali_month, days_in_month
        )

        first_day_of_month = (starting_nepali_calendar.first_day_of_month + day_offset) % 7
        normalized_first_day_of_month = 7 if first_day_of_month == 0 else first_day_of_month

        normalized_last_day_of_month = ((normalized_first_day_of_month + total_days_in_month - 1) % 7)
        normalized_last_day_of_month = 7 if normalized_last_day_of_month == 0 else normalized_last_day_of_month

        return NepaliMonthCalendar(
            year=nepali_year,
            month=nepali_month,
            first_day_of_month=normalized_first_day_of_month,
            total_days_in_month=total_days_in_month,
            last_day_of_month=normalized_last_day_of_month
        )

    @staticmethod
    def calculate_day_offset(
        starting_year: int, target_year: int, target_month: int, target_year_days_in_month=None
    ) -> int:
        """Days from Baisakh 1 of ``starting_year`` to the first of ``target_month`` in
        ``target_year``. Both years must already be inside
        NepaliCalendarDefaults.NepaliYearRange.
        """
        cumulative = DateConverters._cumulative_days_at_year_start
        year_offset = (
            cumulative[target_year - DateConverters.min_nepali_year]
            - cumulative[starting_year - DateConverters.min_nepali_year]
        )

        target_days = (
            target_year_days_in_month
            if target_year_days_in_month is not None
            else DateConverters._supported_nepali_days_in_month_array(target_year)
        )
        month_offset = sum(target_days[1:target_month])

        return year_offset + month_offset

    @staticmethod
    def calculate_day_of_year(year: int, month: int, day_of_month: int) -> int:
        if year not in days_in_month_map:
            raise ValueError(f"Year {year} is not present in the days_in_month_map.")
        
        days_in_year = days_in_month_map[year]
        month_offset = sum(days_in_year[1:month])

        return month_offset + day_of_month

    @staticmethod
    def calculate_week_of_month(day_of_month: int, first_day_of_month: int) -> int:
        days_before = (day_of_month - 1) + (first_day_of_month - 1)
        return (days_before // 7) + 1

    @staticmethod
    def calculate_week_of_year(day_of_year: int, first_day_of_year: int) -> int:
        total_days_passed = day_of_year + (first_day_of_year - 1)
        return (total_days_passed // 7) + (1 if total_days_passed % 7 != 0 else 0)
    
    @staticmethod
    def get_total_days_in_english_month(year: int, month: int) -> int:
        if not (1 <= month <= 12):
            raise ValueError(f"Invalid month: {month}. Month must be between 1 and 12.")
        
        if DateConverters.is_english_leap_year(year):
            return DateConverters._english_days_in_month_of_leap_year[month]
        return DateConverters._english_days_in_month[month]

    @staticmethod
    def _weekday_of(target: date) -> int:
        """The weekday of ``target`` numbered from Sunday as 1, which is how this library counts
        weekdays in both calendars."""
        return target.isoweekday() % 7 + 1

    @staticmethod
    def calculate_english_month_details(english_yyyy: int, english_mm: int) -> Tuple[int, int, int]:
        """The grid geometry of a Gregorian month as ``(total_days, first_weekday, last_weekday)``,
        counting Sunday as 1."""
        total_days_in_month = DateConverters.get_total_days_in_english_month(english_yyyy, english_mm)
        first_day_of_month = DateConverters._weekday_of(date(english_yyyy, english_mm, 1))
        last_day_of_month = (first_day_of_month + total_days_in_month - 1) % 7
        last_day_of_month = 7 if last_day_of_month == 0 else last_day_of_month
        return total_days_in_month, first_day_of_month, last_day_of_month

    @staticmethod
    def english_day_of_year(year: int, month: int, day_of_month: int) -> int:
        return sum(
            DateConverters.get_total_days_in_english_month(year, preceding)
            for preceding in range(1, month)
        ) + day_of_month

    @staticmethod
    def get_english_calendar(english_yyyy: int, english_mm: int, english_dd: int) -> CustomCalendar:
        """A fully populated Gregorian CustomCalendar read straight from a Gregorian date.

        Unlike convert_nepali_to_english this needs no Bikram Sambat anchor, so it answers for any
        year the Gregorian calendar has. The derived fields use the same helpers as the Bikram
        Sambat side, so day_of_week, week_of_month and week_of_year mean the same in both calendars.

        Raises ValueError when ``english_dd`` is not a day of that month.
        """
        total_days_in_month, first_day_of_month, last_day_of_month = (
            DateConverters.calculate_english_month_details(english_yyyy, english_mm)
        )
        if not (1 <= english_dd <= total_days_in_month):
            raise ValueError(
                f"Day of Month {english_dd} is out of bound. "
                f"There is no {english_dd} in {english_mm} month."
            )

        day_of_year = DateConverters.english_day_of_year(english_yyyy, english_mm, english_dd)
        day_of_week = (first_day_of_month + english_dd - 1) % 7
        day_of_week = 7 if day_of_week == 0 else day_of_week

        return CustomCalendar(
            year=english_yyyy,
            month=english_mm,
            day_of_month=english_dd,
            era=1,
            first_day_of_month=first_day_of_month,
            last_day_of_month=last_day_of_month,
            total_days_in_month=total_days_in_month,
            day_of_week_in_month=(english_dd - 1) // 7 + 1,
            day_of_week=day_of_week,
            day_of_year=day_of_year,
            week_of_month=DateConverters.calculate_week_of_month(english_dd, first_day_of_month),
            week_of_year=DateConverters.calculate_week_of_year(
                day_of_year, DateConverters._weekday_of(date(english_yyyy, 1, 1))
            ),
        )

    @staticmethod
    def _next_nepali_date(simple_nepali_date: SimpleDate) -> SimpleDate:
        """The Bikram Sambat day after ``simple_nepali_date``, rolling month and year."""
        return DateConverters.adjust_nepali_date_for_day_adjustments(
            simple_nepali_date.year, simple_nepali_date.month, simple_nepali_date.day_of_month, 1
        ).to_simple_date()

    @staticmethod
    def _next_english_date(simple_english_date: SimpleDate) -> SimpleDate:
        """The Gregorian day after ``simple_english_date``, rolling month and year."""
        following = date(
            simple_english_date.year, simple_english_date.month, simple_english_date.day_of_month
        ) + timedelta(days=1)
        return SimpleDate(following.year, following.month, following.day)

    @staticmethod
    def english_month_calendar(english_yyyy: int, english_mm: int) -> MonthCalendar:
        """The grid geometry of a Gregorian month, tagged as Gregorian."""
        total_days_in_month, first_day_of_month, last_day_of_month = (
            DateConverters.calculate_english_month_details(english_yyyy, english_mm)
        )
        return MonthCalendar(
            calendar_system=CalendarSystem.GREGORIAN,
            year=english_yyyy,
            month=english_mm,
            total_days_in_month=total_days_in_month,
            first_day_of_month=first_day_of_month,
            last_day_of_month=last_day_of_month,
        )

    @staticmethod
    def english_calendars_in_month(english_yyyy: int, english_mm: int) -> List[CustomCalendar]:
        """Every day of a Gregorian month as a CustomCalendar, in day order."""
        total_days_in_month = DateConverters.get_total_days_in_english_month(english_yyyy, english_mm)
        return [
            DateConverters.get_english_calendar(english_yyyy, english_mm, day_of_month)
            for day_of_month in range(1, total_days_in_month + 1)
        ]

    @staticmethod
    def nepali_calendars_in_english_month(
        english_yyyy: int, english_mm: int
    ) -> List[Optional[CustomCalendar]]:
        """The Bikram Sambat equivalent of every day of a Gregorian month, in day order, with
        ``None`` for days that predate the conversion anchor (English 1913-04-13).

        Converts the month in one pass: the day walk is paid once, for the month's first
        convertible day, then each following day advances by one. Calling
        convert_to_nepali_calendar per day would pay that walk 28 to 31 times.
        """
        total_days_in_month = DateConverters.get_total_days_in_english_month(english_yyyy, english_mm)
        calendars: List[Optional[CustomCalendar]] = []

        nepali_date: Optional[SimpleDate] = None
        for day_of_month in range(1, total_days_in_month + 1):
            if nepali_date is not None:
                nepali_date = DateConverters._next_nepali_date(nepali_date)
            elif DateConverters.is_english_date_in_conversion_range(english_yyyy, english_mm, day_of_month):
                nepali_date = DateConverters.convert_to_nepali_calendar(
                    english_yyyy, english_mm, day_of_month
                ).to_simple_date()
            calendars.append(
                DateConverters.get_nepali_calendar(nepali_date) if nepali_date is not None else None
            )
        return calendars

    @staticmethod
    def english_calendars_in_nepali_month(nepali_yyyy: int, nepali_mm: int) -> List[CustomCalendar]:
        """The Gregorian equivalent of every day of a Bikram Sambat month, in day order.

        The mirror of nepali_calendars_in_english_month, and the same one-walk-then-advance
        shape: a dual-date grid needs all 29 to 32 Gregorian days of a Bikram Sambat month, and
        convert_to_english_calendar would walk from the year anchor for each one.
        """
        total_days_in_month = DateConverters.get_total_days_in_nepali_month(nepali_yyyy, nepali_mm)
        calendars: List[CustomCalendar] = []

        english_date = DateConverters.convert_to_english_calendar(
            nepali_yyyy, nepali_mm, 1
        ).to_simple_date()
        for day_of_month in range(1, total_days_in_month + 1):
            if day_of_month > 1:
                english_date = DateConverters._next_english_date(english_date)
            calendars.append(
                DateConverters.get_english_calendar(
                    english_date.year, english_date.month, english_date.day_of_month
                )
            )
        return calendars

    @staticmethod
    def is_nepali_calendar_in_conversion_range(nepali_yyyy: int, nepali_mm: int, nepali_dd: int) -> bool:
        return (
            DateConverters.min_nepali_year <= nepali_yyyy <= DateConverters.max_nepali_year
            and 1 <= nepali_mm <= 12
            and 1 <= nepali_dd <= 32
        )
        
    @staticmethod
    def is_english_date_in_conversion_range(english_yyyy: int, english_mm: int, english_dd: int) -> bool:
        if not (DateConverters.min_english_year <= english_yyyy <= DateConverters.max_english_year):
            return False
        if not (1 <= english_mm <= 12) or not (1 <= english_dd <= 31):
            return False

        # Reject English dates before the earliest convertible anchor
        # (English 1913-04-13 == Nepali 1970-01-01). Without this guard, dates in
        # 1913-01-01..1913-04-12 pass the year check, then the day-walk runs zero
        # times and silently returns the anchor (Nepali 1970-01-01) - a wrong
        # result with no error.
        start = NepaliCalendarDefaults.startingEnglishCalendar
        if english_yyyy == start.year and (
            english_mm < start.month
            or (english_mm == start.month and english_dd < start.day_of_month)
        ):
            return False

        return True

    @staticmethod
    def is_english_leap_year(year: int) -> bool:
        return (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)


def _build_cumulative_day_table():
    """Build the cumulative-day table DateConverters.calculate_day_offset reads. Runs once at
    import."""
    cumulative = []
    running = 0
    for year in range(DateConverters.min_nepali_year, DateConverters.max_nepali_year + 1):
        cumulative.append(running)
        running += sum(days_in_month_map[year])
    DateConverters._cumulative_days_at_year_start = cumulative


_build_cumulative_day_table()
