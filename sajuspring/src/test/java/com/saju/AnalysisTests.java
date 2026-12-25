package com.saju;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.nullValue;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties = "python.read-timeout-ms=400")
@AutoConfigureMockMvc
@ExtendWith(OutputCaptureExtension.class)
class AnalysisTests {
    private static final String INPUT = """
        {"date":{"year":2024,"month":2,"day":4},"calendar":"SOLAR","leapMonth":false,
         "birthTime":null,"timeZone":"Asia/Seoul","directionBasis":"OMIT"}
        """;
    private static final String CHART = """
        {"rulesVersion":"v1","asOf":"2024-02-04T08:27:07Z",
         "pillars":{"year":null,"month":null,"day":{"stem":"무","branch":"술"},"hour":null},
         "elements":{"wood":0,"fire":0,"earth":2,"metal":0,"water":0,"total":2},
         "tenGods":{"year":null,"month":null,"day":{"stem":"일원","branch":"비견"},"hour":null},
         "luckCycles":[],"annualLuck":null,
         "warnings":["UNKNOWN_TIME","TERM_AMBIGUOUS","DIRECTION_OMITTED","ANNUAL_AMBIGUOUS"]}
        """;
    private static HttpServer server;
    private static final AtomicInteger calls = new AtomicInteger();
    private static volatile String received;
    private static volatile int responseStatus;
    private static volatile String body;
    private static volatile int delay;

    @Autowired MockMvc mvc;
    @Autowired ObjectMapper mapper;
    @MockitoBean Clock clock;

    @DynamicPropertySource
    static void setup(DynamicPropertyRegistry registry) throws IOException {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        com.sun.net.httpserver.HttpHandler handler = exchange -> {
            try (exchange) {
                calls.incrementAndGet();
                received = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
                byte[] json = body.getBytes(StandardCharsets.UTF_8);
                try {
                    Thread.sleep(delay);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    return;
                }
                exchange.getResponseHeaders().set("Content-Type", "application/json");
                exchange.sendResponseHeaders(responseStatus, json.length);
                exchange.getResponseBody().write(json);
            }
        };
        server.createContext("/internal/v1/calculate", handler);
        server.createContext("/internal/v2/calculate", handler);
        server.createContext("/internal/v2/details", handler);
        server.setExecutor(java.util.concurrent.ForkJoinPool.commonPool());
        server.start();
        registry.add("python.api-url", () -> "http://127.0.0.1:" + server.getAddress().getPort());
    }

    @AfterAll
    static void stop() {
        server.stop(0);
    }

    @BeforeEach
    void reset() {
        when(clock.instant()).thenReturn(Instant.parse("2024-02-04T08:27:07.321Z"));
        calls.set(0);
        responseStatus = 200;
        delay = 0;
        body = CHART;
    }

    ResultActions analyze(String input) throws Exception {
        return mvc.perform(post("/api/v1/analyses").contentType("application/json").content(input));
    }

    @Test
    void checksTimeModesAndRejectsIncompleteSummary() throws Exception {
        String input = "{\"birth\":" + INPUT + ",\"timeMode\":\"RANGE\",\"timeBand\":\"DAWN\"}";
        String path = "/api/v2/analyses";
        for (String mode : new String[]{"EXACT", "UNKNOWN"}) {
            mvc.perform(post(path).contentType("application/json").content(input.replace("RANGE", mode)))
                    .andExpect(status().isUnprocessableEntity());
        }
        mvc.perform(post(path).contentType("application/json").content(input.replace("DAWN", "OTHER")))
                .andExpect(status().isBadRequest());
        assertThat(calls.get()).isZero();
        body = "{\"chart\":" + CHART + ",\"timeAnalysis\":null}";
        mvc.perform(post(path).contentType("application/json").content(input))
                .andExpect(status().isBadGateway());
        assertThat(mapper.readTree(received).get("timeBand").asText()).isEqualTo("DAWN");
        analyze(input).andExpect(status().isBadRequest());
    }

    @Test
    void optionalNameValidationAndPrivacy(CapturedOutput output) throws Exception {
        String prefix = "{\"birth\":" + INPUT + ",\"timeMode\":\"UNKNOWN\",\"timeBand\":null";
        String path = "/api/v2/analyses";
        for (String value : new String[]{"", "ㄱ", "김 민수", "김민수A", "金", "가".repeat(11)}) {
            mvc.perform(post(path).contentType("application/json")
                            .content(prefix + ",\"name\":{\"hangul\":\"" + value + "\"}}"))
                    .andExpect(status().isUnprocessableEntity())
                    .andExpect(jsonPath("$.code").value("INVALID_NAME"));
        }
        for (String invalid : new String[]{"{}", "\"김민수\"", "{\"hangul\":\"김민수\",\"hanja\":true}"}) {
            mvc.perform(post(path).contentType("application/json").content(prefix + ",\"name\":" + invalid + "}"))
                    .andExpect(status().isBadRequest());
        }
        assertThat(calls.get()).isZero();
        String nfd = java.text.Normalizer.normalize("김민수", java.text.Normalizer.Form.NFD);
        responseStatus = 503;
        body = "김민수";
        for (String suffix : new String[]{"}", ",\"name\":null}", ",\"name\":{\"hangul\":\"" + nfd + "\"}}"}) {
            var response = mvc.perform(post(path).contentType("application/json").content(prefix + suffix))
                    .andExpect(status().isServiceUnavailable()).andReturn().getResponse();
            assertThat(response.getContentAsString(StandardCharsets.UTF_8)).doesNotContain(body, nfd);
        }
        assertThat(mapper.readTree(received).at("/name/hangul").asText()).isEqualTo("김민수");
        assertThat(output.getAll()).doesNotContain("김민수", nfd);
    }

    @Test
    void interestsArePublicOnlyAndValidatedBeforeCalculation() throws Exception {
        var path = "/api/v2/analyses";
        var input = "{\"birth\":" + INPUT + ",\"timeMode\":\"UNKNOWN\",\"timeBand\":null,\"interests\":";
        for (String invalid : new String[]{"null", "[null]", "[\"LOVE\",\"LOVE\"]",
                "[\"YEAR\",\"CAREER\",\"GROWTH\"]"}) {
            mvc.perform(post(path).contentType("application/json").content(input + invalid + "}"))
                    .andExpect(status().isUnprocessableEntity()).andExpect(jsonPath("$.code").value("INVALID_INTERESTS"));
        }
        for (String invalid : new String[]{"[0]", "\"YEAR\"", "[\"INVALID\"]"}) {
            mvc.perform(post(path).contentType("application/json").content(input + invalid + "}"))
                    .andExpect(status().isBadRequest());
        }
        assertThat(calls.get()).isZero();
        responseStatus = 503;
        for (String valid : new String[]{"[]", "[\"GROWTH\",\"YEAR\"]"}) {
            mvc.perform(post(path).contentType("application/json").content(input + valid + "}"))
                    .andExpect(status().isServiceUnavailable());
            assertThat(received).doesNotContain("interests", "GROWTH", "YEAR");
        }
    }

    @Test
    void forwardsAuthoritativeTimeAndPreservesNulls() throws Exception {
        analyze(INPUT).andExpect(status().isOk())
                .andExpect(header().string("Cache-Control", containsString("no-store")))
                .andExpect(jsonPath("$.chart.annualLuck").value(nullValue()))
                .andExpect(jsonPath("$.chart.pillars.month").value(nullValue()))
                .andExpect(jsonPath("$.chart.warnings[3]").value("ANNUAL_AMBIGUOUS"))
                .andExpect(jsonPath("$.chart.luckCycles").isEmpty())
                .andExpect(jsonPath("$.analysisToken").value(nullValue()))
                .andExpect(jsonPath("$.aiAvailable").value(false))
                .andExpect(jsonPath("$.remainingQuestions").value(0));
        var request = mapper.readTree(received);
        assertThat(request.get("birth")).isEqualTo(mapper.readTree(INPUT));
        assertThat(request.get("asOf").asText()).isEqualTo("2024-02-04T08:27:07Z");
        assertThat(request.get("rulesVersion").asText()).isEqualTo("v1");
    }

    @Test
    void malformedAndInvalidDoNotReachPython(CapturedOutput output) throws Exception {
        analyze(INPUT.replace("null", "\"24:00\"")).andExpect(status().isUnprocessableEntity());
        analyze(INPUT.replace("null", "\"sensitive-input\"")).andExpect(status().isUnprocessableEntity());
        analyze(INPUT.replace("\"birthTime\":null,", "")).andExpect(status().isBadRequest());
        analyze(INPUT.replace("2024", "\"2024\"")).andExpect(status().isBadRequest());
        analyze(INPUT.replace("\"calendar\"", "\"asOf\":\"sensitive-input\",\"calendar\""))
                .andExpect(status().isBadRequest());
        assertThat(calls.get()).isZero();
        assertThat(output.getAll()).doesNotContain("sensitive-input");
    }

    @Test
    void errorsNeverRelayUpstreamBody(CapturedOutput output) throws Exception {
        body = "sensitive-upstream";
        for (int code : new int[]{422, 503, 504, 500, 200}) {
            responseStatus = code;
            var r = analyze(INPUT).andExpect(status().is(code == 500 || code == 200 ? 502 : code));
            assertThat(r.andReturn().getResponse().getContentAsString()).doesNotContain(body);
        }
        assertThat(output.getAll()).doesNotContain(body);
        body = "{}";
        analyze(INPUT).andExpect(status().isBadGateway());
    }

    @Test
    void slowServerTimesOut() throws Exception {
        delay = 900;
        analyze(INPUT).andExpect(status().isGatewayTimeout());
    }
}
