package com.saju;

import javax.sql.DataSource;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class SajuspringApplicationTests {
    @Test
    void startsWithoutDatabase(@Autowired ApplicationContext context) {
        assertThat(context.getBeansOfType(DataSource.class)).isEmpty();
    }

    @Test
    void retiredRoutesAreUnmappedAndDenied(@Autowired MockMvc mvc,
            @Autowired RequestMappingHandlerMapping requestMappingHandlerMapping) throws Exception {
        assertThat(requestMappingHandlerMapping.getHandlerMethods().keySet())
            .allMatch(mapping -> !mapping.getPatternValues().contains("/users")
                    && !mapping.getPatternValues().contains("/test"));
        mvc.perform(get("/users")).andExpect(status().isForbidden());
        mvc.perform(get("/test")).andExpect(status().isForbidden());
        mvc.perform(get("/api/v1/analyses")).andExpect(status().isForbidden());
    }
}
