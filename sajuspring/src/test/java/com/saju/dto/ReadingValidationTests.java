package com.saju.dto;

import java.util.List;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

class ReadingValidationTests {
    @Test
    void rejectsBrokenAndCrossSourceLinks() {
        var facts = List.of(
                new Reading.Fact(0, Reading.Rule.TRANSIT, "monthly", "을축", "겁재", Reading.Status.COMMON),
                new Reading.Fact(1, Reading.Rule.CLASH, "day/monthly", "미축", null, Reading.Status.CONDITIONAL),
                new Reading.Fact(2, Reading.Rule.BOUNDARY, "monthly", "", null, Reading.Status.UNKNOWN));
        var r = new Reading(null, null, facts, null, null, null);
        assertThat(r.linked(List.of(0, 1), "monthly")).isTrue();
        assertThat(r.linked(List.of(0, 3), "monthly")).isFalse();
        assertThat(r.linked(List.of(0), "cycle")).isFalse();
        assertThat(r.linked(List.of(2, 1), "monthly")).isFalse();
        assertThat(r.linked(List.of(1), "monthly")).isFalse();
        assertThat(new Reading.Fact(0, Reading.Rule.BOUNDARY, "monthly", "", null,
                Reading.Status.COMMON).valid()).isFalse();
    }
}
