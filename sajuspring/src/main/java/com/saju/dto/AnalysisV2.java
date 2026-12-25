package com.saju.dto;

import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.time.Instant;
import java.time.LocalDate;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public record AnalysisV2(BirthInput birth, Mode timeMode, Band timeBand) {
    public enum Mode { EXACT, RANGE, UNKNOWN }
    public enum Band { DAWN, MORNING, AFTERNOON, EVENING }
    public enum Direction { FORWARD, REVERSE }
    public enum Coverage { GAP, OVERLAP, PARTIAL_DAY }
    public enum Reason { TERM_BOUNDARY, LUCK_START, LUCK_DIRECTION, ANNUAL_AMBIGUOUS, DIRECTION_OMITTED }

    public boolean validOn(LocalDate date) {
        return birth != null && birth.validOn(date) && timeMode != null
                && (timeMode == Mode.EXACT) == (birth.birthTime() != null)
                && (timeMode == Mode.RANGE) == (timeBand != null);
    }

    public enum Interest {
        LIFE("OVERVIEW"), CAREER("CAREER"), MONEY("MONEY"), LOVE("LOVE"),
        SOCIAL("SOCIAL"), GROWTH("STRENGTHS"), YEAR("YEAR");

        public final String topic;
        Interest(String topic) { this.topic = topic; }
    }

    // Optional fields stay outside the required creator properties.
    public static final class Request {
        private final AnalysisV2 input;
        public NameInput name;
        public List<Interest> interests = List.of();

        public boolean validInterests() {
            return interests != null && interests.size() <= 2
                    && interests.stream().noneMatch(java.util.Objects::isNull)
                    && new HashSet<>(interests).size() == interests.size();
        }

        public List<Interest> selected() {
            return interests.isEmpty() ? List.of(Interest.LIFE) : List.copyOf(interests);
        }

        @JsonCreator
        public Request(@JsonProperty("birth") BirthInput birth, @JsonProperty("timeMode") Mode mode,
                       @JsonProperty("timeBand") Band band) {
            input = new AnalysisV2(birth, mode, band);
        }

        public AnalysisV2 input() { return input; }
    }

    public record Calculation(BirthInput birth, Mode timeMode, Band timeBand,
                              Instant asOf, String rulesVersion, NameInput name) {}

    public record Result(Chart chart, Summary timeAnalysis) {
        public boolean matches(AnalysisV2 request, Instant now) {
            if (chart == null || !chart.matches(now)) return false;
            if (request.timeMode == Mode.EXACT) {
                return timeAnalysis == null && chart.pillars().hour() != null;
            }
            return chart.pillars().hour() == null && timeAnalysis != null
                    && timeAnalysis.matches(request)
                    && chart.pillars().day().equals(timeAnalysis.common.get("day").pillar);
        }
    }

    public record Window(String start, String end, int offsetSeconds) {}
    public record Bounds(int min, int max) {}
    public record Fact(Chart.Pair pillar, Chart.Pair tenGods) {
        boolean valid() {
            return pillar != null && pillar.complete() && tenGods != null && tenGods.complete();
        }
    }
    public record Option(Chart.Pair pillar, Chart.Pair tenGods, List<Window> windows) {
        boolean valid() {
            return new Fact(pillar, tenGods).valid() && windows != null && !windows.isEmpty()
                    && windows.stream().allMatch(w -> w != null && w.start != null && w.end != null
                        && w.start.compareTo(w.end) < 0);
        }
    }

    public record Summary(Mode mode, Band band, List<Coverage> coverageWarnings,
                          Map<String, Fact> common, Map<String, List<Option>> conditional,
                          List<Reason> unresolved, Map<String, Bounds> elementsByType,
                          List<Direction> directions, List<Integer> startAgeMonthsOptions) {
        boolean matches(AnalysisV2 request) {
            if (mode != request.timeMode || band != request.timeBand || common == null
                    || conditional == null || !common.containsKey("day")) return false;
            var keys = new HashSet<>(common.keySet());
            keys.addAll(conditional.keySet());
            boolean omit = request.birth.directionBasis() == BirthInput.Direction.OMIT;
            return keys.equals(Set.of("year", "month", "day", "hour"))
                    && common.size() + conditional.size() == 4
                    && common.values().stream().allMatch(f -> f != null && f.valid())
                    && conditional.values().stream().allMatch(list -> list != null && list.size() >= 2
                        && list.stream().allMatch(o -> o != null && o.valid()))
                    && elementsByType != null && elementsByType.keySet().equals(
                            Set.of("wood", "fire", "earth", "metal", "water"))
                    && elementsByType.values().stream().allMatch(b -> b != null
                        && b.min >= 0 && b.max >= b.min && b.max <= 8)
                    && coverageWarnings != null && !coverageWarnings.contains(null)
                    && unresolved != null && !unresolved.contains(null)
                    && directions != null && !directions.contains(null) && directions.isEmpty() == omit
                    && startAgeMonthsOptions != null && startAgeMonthsOptions.isEmpty() == omit
                    && startAgeMonthsOptions.stream().allMatch(n -> n != null && n >= 0);
        }
    }
}
