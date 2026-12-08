package com.bankmas.image_service.model;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

@JsonIgnoreProperties(ignoreUnknown = true)
public record ImageInfo(
    String id,
    String url,
    String title,
    List<TagInfo> tags,
    String creator,
    String license,
    @JsonProperty("foreign_landing_url") String foreignLandingUrl,
    Integer width,
    Integer height
) {}
