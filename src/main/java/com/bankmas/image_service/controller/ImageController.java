package com.bankmas.image_service.controller;

import com.bankmas.image_service.model.DownloadResult;
import com.bankmas.image_service.model.OpenverseResponse;
import com.bankmas.image_service.service.ImageService;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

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
        try {
            return service.search(query, limit);
        } catch (RestClientResponseException error) {
            throw upstreamError(error);
        } catch (ResourceAccessException error) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Openverse could not be reached", error);
        } catch (RestClientException error) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Openverse returned an invalid response", error);
        }
    }

    @PostMapping("/images/download")
    public DownloadResult download(
        @RequestParam String query,
        @RequestParam(defaultValue = "5") int limit
    ) {
        try {
            return service.download(query, limit);
        } catch (RestClientResponseException error) {
            throw upstreamError(error);
        } catch (ResourceAccessException error) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Openverse could not be reached", error);
        } catch (RestClientException error) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Openverse returned an invalid response", error);
        }
    }

    private ResponseStatusException upstreamError(RestClientResponseException error) {
        return new ResponseStatusException(
            HttpStatus.BAD_GATEWAY,
            "Openverse returned HTTP " + error.getStatusCode().value(),
            error
        );
    }
}
