package com.saju.dto;

import java.time.DateTimeException;
import java.time.LocalDate;

public record BirthInput(Calendar calendar, DateParts date, Boolean leapMonth,
                         String birthTime, String timeZone, Direction directionBasis) {
    public enum Calendar { SOLAR, LUNAR }
    public enum Direction { MALE, FEMALE, OMIT }
    public record DateParts(int year, int month, int day) {}

    public boolean validOn(LocalDate today) {
        if (calendar == null || date == null || leapMonth == null || directionBasis == null
                || !"Asia/Seoul".equals(timeZone)
                || (birthTime != null && !birthTime.matches("([01][0-9]|2[0-3]):[0-5][0-9]"))) {
            return false;
        }
        if (calendar == Calendar.LUNAR) {
            // Early 1901 can map to lunar 1900. Python verifies the actual leap month.
            return date.year >= 1900 && date.year <= today.getYear()
                    && date.month >= 1 && date.month <= 12 && date.day >= 1 && date.day <= 30;
        }
        try {
            return !leapMonth && date.year >= 1901
                    && !LocalDate.of(date.year, date.month, date.day).isAfter(today);
        } catch (DateTimeException ex) {
            return false;
        }
    }
}
