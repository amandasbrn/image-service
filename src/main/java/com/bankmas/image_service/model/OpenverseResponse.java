package com.bankmas.image_service.model;

import java.util.List;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

@JsonIgnoreProperties(ignoreUnknown = true)
public record OpenverseResponse(
    List<ImageInfo> results
) {}