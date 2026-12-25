package com.saju.dto;

import java.time.Instant;
import java.util.List;
import java.util.stream.Stream;

public record Chart(String rulesVersion, Instant asOf, Pillars pillars, Elements elements,
                    Pillars tenGods, List<Luck> luckCycles, Annual annualLuck, List<Warning> warnings) {
    public enum Warning { UNKNOWN_TIME, TERM_AMBIGUOUS, DIRECTION_OMITTED, LUCK_AMBIGUOUS, ANNUAL_AMBIGUOUS }
    public record Pair(String stem, String branch) {
        boolean complete() {
            return stem != null && !stem.isBlank() && branch != null && !branch.isBlank();
        }
    }
    public record Pillars(Pair year, Pair month, Pair day, Pair hour) {
        List<Boolean> presence() {
            return Stream.of(year, month, day, hour).map(p -> p != null).toList();
        }
        boolean complete() {
            return day != null && Stream.of(year, month, day, hour).allMatch(p -> p == null || p.complete());
        }
    }
    public record Elements(int wood, int fire, int earth, int metal, int water, int total) {
        boolean valid(long count) {
            return total == 2 * count && wood >= 0 && fire >= 0 && earth >= 0 && metal >= 0 && water >= 0
                    && (long) wood + fire + earth + metal + water == total;
        }
    }
    public record Luck(int startAgeMonths, int endAgeMonthsExclusive, String stem, String branch) {
        boolean valid() {
            return startAgeMonths >= 0 && endAgeMonthsExclusive - startAgeMonths == 120
                    && new Pair(stem, branch).complete();
        }
    }
    public record Annual(int year, String stem, String branch, String tenGod) {}

    public boolean matches(Instant requested) {
        return "v1".equals(rulesVersion) && requested.equals(asOf)
                && pillars != null && pillars.complete() && tenGods != null && tenGods.complete()
                && pillars.presence().equals(tenGods.presence())
                && elements != null && elements.valid(pillars.presence().stream().filter(Boolean::booleanValue).count())
                && warnings != null && !warnings.contains(null)
                && (pillars.hour == null) == warnings.contains(Warning.UNKNOWN_TIME)
                && (pillars.month == null) == warnings.contains(Warning.TERM_AMBIGUOUS)
                && (annualLuck == null) == warnings.contains(Warning.ANNUAL_AMBIGUOUS)
                && (annualLuck == null || (annualLuck.tenGod != null && new Pair(annualLuck.stem, annualLuck.branch).complete()))
                && luckCycles != null && (luckCycles.isEmpty() || luckCycles.size() == 8)
                && luckCycles.stream().allMatch(l -> l != null && l.valid());
    }
}
