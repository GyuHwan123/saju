package com.saju.dto;

import java.text.Normalizer;
import java.util.regex.Pattern;

public record NameInput(String hangul) {
    private static final Pattern SYLLABLES = Pattern.compile("[가-힣]{1,10}");

    public NameInput {
        if (hangul != null && hangul.length() <= 30) {
            hangul = Normalizer.normalize(hangul, Normalizer.Form.NFC);
        }
    }

    public boolean valid() {
        return hangul != null && SYLLABLES.matcher(hangul).matches();
    }

    @Override
    public String toString() {
        return "NameInput[redacted]";
    }
}
