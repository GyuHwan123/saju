package com.saju;

import com.saju.dto.BirthInput;
import com.saju.dto.BirthInput.Calendar;
import com.saju.dto.BirthInput.DateParts;
import com.saju.dto.BirthInput.Direction;
import java.time.LocalDate;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

class BirthInputTests {
    private static final LocalDate TODAY = LocalDate.of(2026, 12, 25);

    private boolean valid(Calendar calendar, DateParts day, boolean leap, String time) {
        return new BirthInput(calendar, day, leap, time, "Asia/Seoul", Direction.OMIT).validOn(TODAY);
    }

    @Test
    void solarBoundaries() {
        assertThat(valid(Calendar.SOLAR, new DateParts(2000, 2, 29), false, "00:00")).isTrue();
        assertThat(valid(Calendar.SOLAR, new DateParts(2025, 2, 29), false, null)).isFalse();
        assertThat(valid(Calendar.SOLAR, new DateParts(2026, 12, 26), false, null)).isFalse();
        assertThat(valid(Calendar.SOLAR, new DateParts(1900, 12, 31), false, null)).isFalse();
        assertThat(valid(Calendar.SOLAR, new DateParts(1901, 1, 1), true, null)).isFalse();
    }

    @Test
    void lunarDoesNotUseSolarDateParser() {
        assertThat(valid(Calendar.LUNAR, new DateParts(2023, 2, 30), false, null)).isTrue();
        assertThat(valid(Calendar.LUNAR, new DateParts(1900, 11, 11), false, "23:59")).isTrue();
        assertThat(valid(Calendar.LUNAR, new DateParts(2023, 2, 31), false, null)).isFalse();
        assertThat(valid(Calendar.LUNAR, new DateParts(2023, 2, 1), true, "24:00")).isFalse();
    }
}
