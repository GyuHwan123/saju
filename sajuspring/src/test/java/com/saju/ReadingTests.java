package com.saju;

import com.saju.dto.Reading;
import com.saju.dto.AnalysisV2.Interest;
import com.saju.dto.Reading.Fact;
import com.saju.dto.Reading.Rule;
import com.saju.dto.Reading.Status;
import java.util.List;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

class ReadingTests {
    @Test
    void orderingPreservesAllSectionsAndPinsOverview() {
        var reading = new Reading(null, null, List.of(), null, null, null);
        for (var first : Interest.values()) {
            for (var second : Interest.values()) {
                if (first == second) continue;
                var ordered = reading.sections(List.of(first, second));
                assertThat(ordered).containsExactlyInAnyOrderElementsOf(reading.sections());
                var expected = java.util.stream.Stream.of("OVERVIEW", first.topic, second.topic).distinct().toList();
                assertThat(ordered.subList(0, expected.size())).extracting(Reading.Section::topic)
                        .containsExactlyElementsOf(expected);
            }
        }
    }
    @Test
    void topicsUseExistingIdsAndPreserveMissingStates() {
        var facts = List.of(new Fact(0, Rule.MAIN, "day", "진무", "편재", Status.COMMON),
                new Fact(1, Rule.CLASH, "day/hour", "진술", null, Status.CONDITIONAL),
                new Fact(2, Rule.UNAVAILABLE, "annual", "", null, Status.UNKNOWN),
                new Fact(3, Rule.UNAVAILABLE, "cycle", "", null, Status.OMITTED));
        var sections = new Reading(null, null, facts, null, null, null).sections();
        assertThat(sections).hasSize(11);
        assertThat(sections.get(5).factIds()).containsExactly(0, 1);
        assertThat(sections.get(7).factIds()).containsExactly(2);
        assertThat(sections.get(9).factIds()).containsExactly(3);
        assertThat(sections.stream().flatMap(s -> s.factIds().stream()))
                .allMatch(i -> i >= 0 && i < facts.size());
    }
}
