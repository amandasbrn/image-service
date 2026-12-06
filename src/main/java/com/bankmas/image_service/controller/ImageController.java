package com.bankmas.image_service.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.RestClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

import com.bankmas.image_service.service.ImageService;
import com.bankmas.image_service.model.OpenverseResponse;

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
}