package com.saju.dto;

import java.time.Instant;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.function.Predicate;
import java.util.regex.Pattern;

public record Reading(Chart chart, AnalysisV2.Summary timeAnalysis, List<Fact> facts,
                      List<Month> months, Cycles cycleAnalysis, NameAnalysis nameAnalysis) {
    public enum Status { COMMON, CONDITIONAL, UNKNOWN, OMITTED }
    public enum Rule { PILLAR, MAIN, HIDDEN, STEM_JOIN, BRANCH_JOIN, CLASH, TRANSIT, BOUNDARY, UNAVAILABLE }
    public record Fact(int id, Rule rule, String source, String value, String tenGod, Status status) {
        boolean valid() {
            if (rule == null || source == null || status == null || value == null) return false;
            boolean missing = rule == Rule.UNAVAILABLE || rule == Rule.BOUNDARY;
            if (missing) return value.isEmpty() && tenGod == null
                    && (rule == Rule.BOUNDARY ? source.equals("monthly")
                            : POSITIONS.contains(source) || source.equals("annual") || source.equals("cycle"))
                    && (status == Status.UNKNOWN || (status == Status.OMITTED && source.equals("cycle")));
            if (status == Status.UNKNOWN || status == Status.OMITTED || value.length() != 2) return false;
            boolean needsGod = rule == Rule.TRANSIT || rule == Rule.HIDDEN || rule == Rule.MAIN
                    || (rule == Rule.PILLAR && !source.equals("day"));
            if (needsGod ? tenGod == null || !GODS.contains(tenGod) : tenGod != null) return false;
            return switch (rule) {
                case PILLAR, MAIN, HIDDEN -> POSITIONS.contains(source);
                case TRANSIT -> Set.of("annual", "monthly", "cycle").contains(source);
                default -> LINK.matcher(source).matches();
            };
        }
    }
    public record Month(int month, List<Segment> segments) {}
    public record Segment(Instant start, Instant end, List<Integer> factIds) {}
    public record Route(String monthPillar, AnalysisV2.Direction direction,
                        List<Integer> starts, List<List<Integer>> periods) {}
    public record Cycles(Status status, List<Route> routes, List<Integer> factIds) {}
    public record Section(String topic, List<Integer> factIds) {}

    public List<Section> sections(List<AnalysisV2.Interest> interests) {
        var priorities = interests.stream().map(i -> i.topic).toList();
        var ordered = sections();
        ordered.sort(java.util.Comparator.comparingInt(section -> {
            if (section.topic.equals("OVERVIEW")) return -1;
            int index = priorities.indexOf(section.topic);
            return index < 0 ? priorities.size() : index;
        }));
        return ordered;
    }

    private static final Set<String> POSITIONS = Set.of("year", "month", "day", "hour");
    private static final Set<String> GODS = Set.of("비견","겁재","식신","상관","편재","정재","편관","정관","편인","정인");
    private static final ZoneId SEOUL = ZoneId.of("Asia/Seoul");
    private static final Pattern LINK = Pattern.compile("(year|month|day|hour)/(year|month|day|hour|annual|monthly|cycle)");
    private static final Pattern NATAL = Pattern.compile("(year|month|day|hour)/(year|month|day|hour)");

    boolean linked(List<Integer> ids, String source) {
        if (ids == null || ids.isEmpty()) return false;
        for (int i = 0; i < ids.size(); i++) {
            Integer id = ids.get(i);
            if (id == null || id < 0 || id >= facts.size()) return false;
            Fact f = facts.get(id);
            if (i == 0) {
                if (!f.source.equals(source) || !(f.rule == Rule.TRANSIT
                        || source.equals("monthly") && f.rule == Rule.BOUNDARY)) return false;
                if (f.rule == Rule.BOUNDARY && ids.size() != 1) return false;
            } else if (!f.source.endsWith("/" + source)) return false;
        }
        return true;
    }

    public boolean matches(AnalysisV2 request, Instant now) {
        if (!new AnalysisV2.Result(chart, timeAnalysis).matches(request, now)
                || facts == null || months == null || months.size() != 12 || cycleAnalysis == null) return false;
        for (int i = 0; i < facts.size(); i++) {
            var f = facts.get(i);
            if (f == null || f.id != i || !f.valid()) return false;
        }
        if (facts.stream().noneMatch(f -> f.source.equals("day") && f.rule == Rule.MAIN
                && f.status == Status.COMMON && f.value.startsWith(chart.pillars().day().branch())
                && f.tenGod.equals(chart.tenGods().day().branch()))) return false;
        var annual = chart.annualLuck();
        if (facts.stream().noneMatch(f -> f.source.equals("annual") && (annual == null
                ? f.status == Status.UNKNOWN : f.rule == Rule.TRANSIT && f.status == Status.COMMON
                && f.value.equals(annual.stem() + annual.branch()) && f.tenGod.equals(annual.tenGod())))) return false;
        int year = now.atZone(SEOUL).getYear();
        Instant last = null;
        for (int i = 1; i <= 12; i++) {
            Month month = months.get(i - 1);
            if (month == null || month.month != i || month.segments == null) return false;
            for (var s : month.segments) {
                if (s == null || s.start == null || s.end == null || !s.start.isBefore(s.end)
                        || last != null && !s.start.equals(last) || s.start.atZone(SEOUL).getYear() != year
                        || s.start.atZone(SEOUL).getMonthValue() != i
                        || s.end.minusNanos(1).atZone(SEOUL).getMonthValue() != i
                        || !linked(s.factIds, "monthly")) return false;
                last = s.end;
            }
        }
        return validCycles(request);
    }

    private boolean validCycles(AnalysisV2 request) {
        Cycles c = cycleAnalysis;
        if (c.routes == null || c.status == null || c.factIds == null) return false;
        boolean omit = request.birth().directionBasis() == BirthInput.Direction.OMIT;
        if (c.routes.isEmpty()) {
            return (omit || timeAnalysis == null && chart.luckCycles().isEmpty())
                    && c.status == (omit ? Status.OMITTED : Status.UNKNOWN)
                    && c.factIds.size() == 1 && facts.stream().anyMatch(f -> f.source.equals("cycle")
                    && f.status == c.status && Integer.valueOf(f.id).equals(c.factIds.get(0)));
        }
        if (omit || !c.factIds.isEmpty()) return false;
        var ages = new HashSet<Integer>();
        var dirs = new HashSet<AnalysisV2.Direction>();
        int paths = 0;
        for (Route r : c.routes) {
            if (r == null || r.direction == null || r.monthPillar == null || r.starts == null
                    || r.starts.isEmpty() || r.starts.stream().anyMatch(a -> a == null || a < 0)
                    || r.periods == null || r.periods.size() != 8
                    || !r.periods.stream().allMatch(ids -> linked(ids, "cycle"))
                    || facts.stream().noneMatch(f -> f.rule == Rule.PILLAR && f.source.equals("month")
                    && f.value.equals(r.monthPillar))) return false;
            ages.addAll(r.starts);
            dirs.add(r.direction);
            paths += r.starts.size();
        }
        if (c.status != (paths == 1 ? Status.COMMON : Status.CONDITIONAL)) return false;
        if (timeAnalysis == null) return paths == 1 && !chart.luckCycles().isEmpty()
                && ages.contains(chart.luckCycles().get(0).startAgeMonths());
        return ages.equals(new HashSet<>(timeAnalysis.startAgeMonthsOptions()))
                && dirs.equals(new HashSet<>(timeAnalysis.directions()));
    }

    private Section section(String topic, Predicate<Fact> include) {
        return new Section(topic, facts.stream().filter(include).map(Fact::id).toList());
    }

    public List<Section> sections() {
        Predicate<Fact> natal = f -> POSITIONS.contains(f.source);
        Predicate<Fact> day = f -> f.source.equals("day") && (f.rule == Rule.MAIN || f.rule == Rule.HIDDEN);
        Predicate<Fact> links = f -> NATAL.matcher(f.source).matches();
        var result = new ArrayList<Section>();
        result.add(section("OVERVIEW", natal.and(f -> f.rule != Rule.HIDDEN).or(day)));
        result.add(section("PERSONALITY", day.or(f -> f.source.equals("month"))));
        result.add(section("STRENGTHS", day.or(links)));
        result.add(section("CAREER", day.or(f -> f.source.equals("month") || f.source.equals("year"))));
        result.add(section("MONEY", day.or(natal.and(f -> "정재".equals(f.tenGod) || "편재".equals(f.tenGod)))));
        result.add(section("LOVE", day.or(links.and(f -> f.source.contains("day")))));
        result.add(section("SOCIAL", day.or(links).or(f -> f.source.equals("hour"))));
        result.add(section("YEAR", f -> f.source.endsWith("annual")));
        result.add(section("MONTHS", f -> f.source.endsWith("monthly")));
        result.add(section("CYCLES", f -> f.source.endsWith("cycle")));
        result.add(section("PRACTICE", day));
        return result;
    }
}
