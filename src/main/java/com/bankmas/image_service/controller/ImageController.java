package com.bankmas.image_service.controller;

import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

import com.bankmas.image_service.service.ImageService;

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
}