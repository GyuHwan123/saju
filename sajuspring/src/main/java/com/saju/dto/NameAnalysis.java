package com.saju.dto;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

public record NameAnalysis(String ruleVersion, List<Sound> syllables, Map<Element, Integer> elements,
                           List<Link> adjacent, int dayFactId, Element dayElement, List<Link> dayLinks) {
    public enum Element { wood, fire, earth, metal, water }
    public enum Relation { SAME, GENERATES, CONTROLS, CONTROLLED_BY, GENERATED_BY }
    public record Sound(String id, String initial, Element element) {}
    public record Link(String left, String right, Relation relation) {}

    private static final String INITIALS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
    private static final String STEMS = "갑을병정무기경신임계";
    private static final Element[] CYCLE = Element.values();
    private static final Relation[] RELATIONS = Relation.values();

    private static boolean matchesLink(Link link, String from, Element source, Sound target) {
        int delta = Math.floorMod(target.element.ordinal() - source.ordinal(), 5);
        return link != null && from.equals(link.left) && target.id.equals(link.right)
                && link.relation == RELATIONS[delta];
    }

    public boolean matches(NameInput name, Reading reading) {
        if (name == null || !name.valid() || !"sound-v1".equals(ruleVersion)
                || dayFactId < 0 || dayFactId >= reading.facts().size()) return false;
        var day = reading.facts().get(dayFactId);
        var pair = reading.chart().pillars().day();
        int stem = STEMS.indexOf(pair.stem());
        if (day.rule() != Reading.Rule.PILLAR || !"day".equals(day.source())
                || day.status() != Reading.Status.COMMON || !day.value().equals(pair.stem() + pair.branch())
                || stem < 0 || dayElement != CYCLE[stem / 2]) return false;

        int n = name.hangul().length();
        if (syllables == null || syllables.size() != n || adjacent == null || adjacent.size() != n - 1
                || dayLinks == null || dayLinks.size() != n || elements == null) return false;
        var counts = new EnumMap<Element, Integer>(Element.class);
        for (var e : CYCLE) counts.put(e, 0);
        for (int i = 0; i < n; i++) {
            var sound = syllables.get(i);
            char letter = INITIALS.charAt((name.hangul().charAt(i) - '가') / 588);
            Element expected = switch (letter) {
                case 'ㄱ', 'ㄲ', 'ㅋ' -> Element.wood;
                case 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅌ' -> Element.fire;
                case 'ㅇ', 'ㅎ' -> Element.earth;
                case 'ㅅ', 'ㅆ', 'ㅈ', 'ㅉ', 'ㅊ' -> Element.metal;
                default -> Element.water;
            };
            if (sound == null || !("N" + (i + 1)).equals(sound.id)
                    || !String.valueOf(letter).equals(sound.initial) || sound.element != expected
                    || !matchesLink(dayLinks.get(i), "S" + dayFactId, dayElement, sound)) return false;
            if (i > 0) {
                var prev = syllables.get(i - 1);
                if (!matchesLink(adjacent.get(i - 1), prev.id, prev.element, sound)) return false;
            }
            counts.merge(expected, 1, Integer::sum);
        }
        return counts.equals(elements);
    }
}
