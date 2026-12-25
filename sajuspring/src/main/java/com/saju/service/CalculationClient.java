package com.saju.service;

import com.saju.dto.BirthInput;
import com.saju.dto.AnalysisV2;
import com.saju.dto.Reading;
import com.saju.dto.NameInput;
import com.saju.dto.Chart;
import java.net.SocketTimeoutException;
import java.time.Instant;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Service
public class CalculationClient {
    private final RestClient client;
    record Calculation(BirthInput birth, Instant asOf, String rulesVersion) {}

    public enum Failure {
        INVALID_INTERESTS(422, "관심 분야는 서로 다른 항목으로 최대 두 개까지 선택해 주세요."),
        INVALID_NAME(422, "이름은 띄어쓰기 없이 한글 1~10음절로 입력하거나 비워 주세요."),
        INVALID_BIRTH(422, "출생일, 윤달 여부와 출생 시각을 확인해 주세요."),
        INVALID_RESPONSE(502, "계산 결과를 확인할 수 없습니다. 다시 시도해 주세요."),
        UNAVAILABLE(503, "계산 서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요."),
        TIMEOUT(504, "계산 시간이 초과되었습니다. 잠시 후 다시 시도해 주세요.");

        public final int status;
        public final String message;
        Failure(int status, String message) {
            this.status = status;
            this.message = message;
        }
    }

    public static class CalculationException extends RuntimeException {
        public final Failure failure;
        public CalculationException(Failure failure) {
            super(failure.name());
            this.failure = failure;
        }
    }

    public CalculationClient(RestClient.Builder builder, @Value("${python.api-url}") String url,
                             @Value("${python.read-timeout-ms:5000}") int timeout) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(1000);
        factory.setReadTimeout(timeout);
        client = builder.baseUrl(url).requestFactory(factory).build();
    }

    public Chart calculate(BirthInput birth, Instant asOf) {
        Chart chart = post("/internal/v1/calculate", new Calculation(birth, asOf, "v1"), Chart.class);
        if (!chart.matches(asOf)) throw new CalculationException(Failure.INVALID_RESPONSE);
        return chart;
    }

    public Reading calculate(AnalysisV2 input, Instant asOf, NameInput name) {
        var request = new AnalysisV2.Calculation(input.birth(), input.timeMode(), input.timeBand(), asOf, "v1", name);
        var result = post("/internal/v2/details", request, Reading.class);
        var analysis = result.nameAnalysis();
        if (!result.matches(input, asOf) || (name == null) != (analysis == null)
                || analysis != null && !analysis.matches(name, result)) {
            throw new CalculationException(Failure.INVALID_RESPONSE);
        }
        return result;
    }

    private <T> T post(String path, Object request, Class<T> type) {
        try {
            T chart = client.post().uri(path)
                    .body(request)
                    .retrieve()
                    .onStatus(status -> status.value() != 200, (req, res) -> {
                        throw new CalculationException(switch (res.getStatusCode().value()) {
                            case 422 -> Failure.INVALID_BIRTH;
                            case 503 -> Failure.UNAVAILABLE;
                            case 504 -> Failure.TIMEOUT;
                            default -> Failure.INVALID_RESPONSE;
                        });
                    }).body(type);
            if (chart == null) {
                throw new CalculationException(Failure.INVALID_RESPONSE);
            }
            return chart;
        } catch (ResourceAccessException ex) {
            throw new CalculationException(ex.contains(SocketTimeoutException.class)
                    ? Failure.TIMEOUT : Failure.UNAVAILABLE);
        } catch (RestClientException ex) {
            throw new CalculationException(ex.contains(SocketTimeoutException.class)
                    ? Failure.TIMEOUT : Failure.INVALID_RESPONSE);
        }
    }
}
