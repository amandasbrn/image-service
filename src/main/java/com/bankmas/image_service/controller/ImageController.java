package com.bankmas.image_service.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.RestClient;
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
        OpenverseResponse response = client.get()
        .uri(url)
        .retrieve()
        .body(OpenverseResponse.class);

        Files.createDirectories(Path.of("downloads"));

        // 4. Extract the first image URL and ID
        int downloaded = 0;
        int failed = 0;

        for (ImageInfo image : response.results()) {

            try {
            
                String imageUrl = image.url();
                String imageId = image.id();

                // 5. Retrieve the actual image bytes
                byte[] imageBytes = client.get()
                .uri(imageUrl)
                .retrieve()
                .body(byte[].class);

                // 6. Create the filename and folder
                String filename = imageId + ".jpg";

                // 7. Save the image
                Files.write(Path.of("downloads/" + filename), imageBytes);
                downloaded += 1;

            } catch (Exception e) {

                failed += 1;
                System.out.println("Failed image " + image.id() + ": " + e.getMessage());

            }
            
        }

        return "Successfully downloaded " + downloaded + " images, failed " + failed + " images";
    }
}