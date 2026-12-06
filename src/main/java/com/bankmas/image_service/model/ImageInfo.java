package com.bankmas.image_service.model;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

@JsonIgnoreProperties(ignoreUnknown = true)
public record ImageInfo(
    String id,
    String url,
    int width,
    int height
) {}