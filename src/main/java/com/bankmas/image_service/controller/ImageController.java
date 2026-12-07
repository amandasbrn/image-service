package com.bankmas.image_service.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

import com.bankmas.image_service.service.ImageService;
import com.bankmas.image_service.model.OpenverseResponse;

import java.nio.file.Files;
import java.nio.file.Path;
import java.io.IOException;
import org.springframework.web.bind.annotation.PostMapping;

import com.bankmas.image_service.model.ImageInfo;
import org.springframework.http.client.SimpleClientHttpRequestFactory;

import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.client.ResourceAccessException;

import org.springframework.web.client.RestClientException;

@RestController
public class ImageController {

    private final ImageService service;

    public ImageController(ImageService service) {
        this.service = service;
    }

    @GetMapping("/status")
    public String status() {
        return service.getStatus();
    }

    @GetMapping("/preview")
    public String preview(
        @RequestParam String query,
        @RequestParam(defaultValue = "10") int limit
    ) {
        return "Searching for " + limit + " " + query + " images";
    }

    @GetMapping("/test-openverse")
    public OpenverseResponse testOpenverse(
        @RequestParam String query,
        @RequestParam(defaultValue = "10") int limit
    ) {

        // 1. Construct URL
        String url = "https://api.openverse.org/v1/images/?q="
            + query + "&page_size=" + limit;

        // 2. Create HTTP client
        RestClient client = RestClient.create();

        // 3. Send request and deserialize response
        OpenverseResponse response = client.get()
            .uri(url)
            .retrieve()
            .body(OpenverseResponse.class);

        // 4. Return Java object
        return response;
    }

    @PostMapping("/test-download")
    public String testDownload(
        @RequestParam String query,
        @RequestParam(defaultValue = "5") int limit
    ) throws IOException {

        // 1. Construct the search URL
        String url = "https://api.openverse.org/v1/images/?q=" + query + "&page_size=" + limit;

        // 2. Create an HTTP client
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();

        factory.setConnectTimeout(5000);
        factory.setReadTimeout(10000);

        RestClient client = RestClient.builder()
        .requestFactory(factory)
        .build();

        // 3. Search and deserialize the response
        // OpenverseResponse response = client.get()
        // .uri(url)
        // .retrieve()
        // .body(OpenverseResponse.class);
        OpenverseResponse response = fetchWithRetry(
        client, url, OpenverseResponse.class
        );

        Files.createDirectories(Path.of("downloads"));

        // 4. Extract image URL and ID
        int downloaded = 0;
        int failed = 0;

        for (ImageInfo image : response.results()) {

            try {
            
                String imageUrl = image.url();
                String imageId = image.id();

                // 5. Retrieve the actual image bytes
                // byte[] imageBytes = client.get()
                // .uri(imageUrl)
                // .retrieve()
                // .body(byte[].class);
                byte[] imageBytes = fetchWithRetry(
                client, imageUrl, byte[].class
                );

                // 6. Create the filename and folder
                String filename = imageId + ".jpg";

                // 7. Save the image
                Files.write(Path.of("downloads/" + filename), imageBytes);
                downloaded++;

            } catch (RestClientException | IOException e) {

                failed++;
                System.out.println("Failed image " + image.id() + ": " + e.getMessage());

            }
            
        }

        return "Successfully downloaded " + downloaded + " images, failed " + failed + " images";
    }

    private <T> T fetchWithRetry(
    RestClient client,
    String url,
    Class<T> responseType
    ) {

        for (int attempt = 1; attempt <= 3; attempt++) {

            try {
                return client.get()
                    .uri(url)
                    .retrieve()
                    .body(responseType);

            } catch (RestClientResponseException e) {

                int status = e.getStatusCode().value();

                boolean retryable =
                    status == 429 ||
                    status == 500 ||
                    status == 502 ||
                    status == 503 ||
                    status == 504;

                if (!retryable || attempt == 3) {
                    throw e;
                }

                // Backoff will go here
                long delay = calculateRetryDelay(attempt, e);

                if (delay > 30000) {
                    throw e;
                }

                waitBeforeRetry(delay);

            } catch (ResourceAccessException e) {

                if (attempt == 3) {
                    throw e;
                }

                long delay = 1000L * (1L << (attempt - 1));
                waitBeforeRetry(delay);
            }

        }

        throw new IllegalStateException("Retry loop exhausted");
    }

    private void waitBeforeRetry(long delay) {

        try {

            // Q1: Wait for the specified delay
            Thread.sleep(delay);

        } catch (InterruptedException e) {

            // Q2: Restore the interruption signal
            Thread.currentThread().interrupt();

            // Q3: Stop the operation
            throw new IllegalStateException(
                "Download interrupted", e
            );
        }
    }
    private long calculateRetryDelay(
    int attempt,
    RestClientResponseException e
    ) {

        long delay = 1000L * (1L << (attempt - 1));

        if (e.getResponseHeaders() != null) {

            String retryAfter = e.getResponseHeaders()
                .getFirst("Retry-After");

            if (retryAfter != null) {

                try {

                    // Q1: Convert seconds to milliseconds
                    long serverDelay = Long.parseLong(retryAfter) * 1000;

                    // Q2: Choose the longer waiting time
                    delay = Math.max(delay, serverDelay);

                } catch (NumberFormatException ex) {

                    // Keep default exponential backoff
                }
            }
        }

        return delay;
    }

    
 }