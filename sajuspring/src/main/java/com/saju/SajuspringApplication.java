package com.saju;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(exclude = UserDetailsServiceAutoConfiguration.class)
public class SajuspringApplication {

	public static void main(String[] args) {
		SpringApplication.run(SajuspringApplication.class, args);
	}

}
