package com.saju.controller;

import com.saju.dto.BirthInput;
import com.saju.dto.AnalysisV2;
import com.saju.dto.Reading;
import com.saju.dto.NameAnalysis;
import java.util.List;
import com.saju.dto.Chart;
import com.saju.service.CalculationClient;
import com.saju.service.CalculationClient.CalculationException;
import com.saju.service.CalculationClient.Failure;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class AnalysisController {
    private final CalculationClient client;
    private final Clock clock;

    public AnalysisController(CalculationClient client, Clock clock) {
        this.client = client;
        this.clock = clock;
    }

    record Analysis(String analysisId, String analysisToken, Instant expiresAt, Chart chart,
                    boolean aiAvailable, int remainingQuestions) {}
    record Error(String code, String message) {}

    record ResponseV2(String analysisId, String analysisToken, Instant expiresAt, Chart chart,
                      AnalysisV2.Summary timeAnalysis, boolean aiAvailable, int remainingQuestions,
                      List<Reading.Fact> facts, List<Reading.Month> months,
                      Reading.Cycles cycleAnalysis, List<Reading.Section> sections, NameAnalysis nameAnalysis,
                      List<AnalysisV2.Interest> interests) {}

    @PostMapping(value = "/api/v2/analyses", consumes = "application/json")
    ResponseEntity<ResponseV2> analyzeV2(@RequestBody AnalysisV2.Request request) {
        var input = request.input();
        if (!request.validInterests()) {
            throw new CalculationException(Failure.INVALID_INTERESTS);
        }
        var interests = request.selected();
        if (request.name != null && !request.name.valid()) {
            throw new CalculationException(Failure.INVALID_NAME);
        }
        Instant now = clock.instant().truncatedTo(ChronoUnit.SECONDS);
        if (!input.validOn(now.atZone(ZoneId.of("Asia/Seoul")).toLocalDate())) {
            throw new CalculationException(Failure.INVALID_BIRTH);
        }
        var result = client.calculate(input, now, request.name);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(
                new ResponseV2(null, null, null, result.chart(), result.timeAnalysis(), false, 0,
                        result.facts(), result.months(), result.cycleAnalysis(), result.sections(interests),
                        result.nameAnalysis(), interests));
    }

    @PostMapping(value = "/api/v1/analyses", consumes = "application/json")
    ResponseEntity<Analysis> analyze(@RequestBody BirthInput birth) {
        Instant now = clock.instant().truncatedTo(ChronoUnit.SECONDS);
        if (!birth.validOn(now.atZone(ZoneId.of("Asia/Seoul")).toLocalDate())) {
            throw new CalculationException(Failure.INVALID_BIRTH);
        }
        var result = new Analysis(null, null, null, client.calculate(birth, now), false, 0);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(result);
    }

    @ExceptionHandler(CalculationException.class)
    ResponseEntity<Error> failure(CalculationException ex) {
        return ResponseEntity.status(ex.failure.status).cacheControl(CacheControl.noStore())
                .body(new Error(ex.failure.name(), ex.failure.message));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    ResponseEntity<Error> malformed() {
        return ResponseEntity.badRequest().cacheControl(CacheControl.noStore())
                .body(new Error("INVALID_REQUEST", "필수 항목과 입력 형식을 확인해 주세요."));
    }
}
