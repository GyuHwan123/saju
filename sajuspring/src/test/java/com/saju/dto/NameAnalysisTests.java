package com.saju.dto;

import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static com.saju.dto.NameAnalysis.Element.*;
import static org.assertj.core.api.Assertions.assertThat;

class NameAnalysisTests {
    @Test
    void validatesDayAndNameReferences() {
        var input = new NameInput("가");
        var chart = new Chart("v1", null, new Chart.Pillars(null, null,
                new Chart.Pair("갑", "진"), null), null, null, null, null, null);
        var fact = new Reading.Fact(0, Reading.Rule.PILLAR, "day", "갑진", null, Reading.Status.COMMON);
        var reading = new Reading(chart, null, List.of(fact), null, null, null);
        var sounds = List.of(new NameAnalysis.Sound("N1", "ㄱ", wood));
        var counts = Map.of(wood, 1, fire, 0, earth, 0, metal, 0, water, 0);
        var good = new NameAnalysis.Link("S0", "N1", NameAnalysis.Relation.SAME);
        for (var link : List.of(good, new NameAnalysis.Link("S1", "N1", good.relation()),
                new NameAnalysis.Link("S0", "N2", good.relation()),
                new NameAnalysis.Link("S0", "N1", NameAnalysis.Relation.CONTROLS))) {
            var result = new NameAnalysis("sound-v1", sounds, counts, List.of(), 0, wood, List.of(link));
            assertThat(result.matches(input, reading)).isEqualTo(link.equals(good));
            assertThat(result.matches(new NameInput("나"), reading)).isFalse();
        }
        assertThat(input.toString()).doesNotContain("가");
    }
}
