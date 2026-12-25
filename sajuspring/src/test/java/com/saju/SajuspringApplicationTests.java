package com.saju;

import javax.sql.DataSource;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;
import com.saju.service.PythonClient;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
class SajuspringApplicationTests {
    @MockitoBean
    PythonClient python;

    @Test
    void startsWithoutDatabase(@Autowired ApplicationContext context) {
        assertThat(context.getBeansOfType(DataSource.class)).isEmpty();
    }

    @Test
    void anonymousProbe(@Autowired MockMvc mvc) throws Exception {
        when(python.calculateSaju()).thenReturn("hello python");
        mvc.perform(get("/test")).andExpect(status().isOk())
            .andExpect(content().string("hello python"));
    }

    @Test
    void usersRemovedAndBlocked(@Autowired MockMvc mvc,
            @Autowired RequestMappingHandlerMapping requestMappingHandlerMapping) throws Exception {
        assertThat(requestMappingHandlerMapping.getHandlerMethods().keySet())
            .allMatch(mapping -> !mapping.getPatternValues().contains("/users"));
        mvc.perform(get("/users")).andExpect(status().isForbidden());
    }
}
