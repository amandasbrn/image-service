package com.bankmas.image_service.model;

public record DownloadResult(
    String requestedClass,
    int requestedCount,
    int resultsFound,
    int downloaded,
    int failed,
    int existing,
    int associationsAdded,
    int associationsAlreadyPresent
) {}
