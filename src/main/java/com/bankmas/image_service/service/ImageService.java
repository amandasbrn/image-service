package com.bankmas.image_service.service;

import com.bankmas.image_service.model.DownloadResult;
import com.bankmas.image_service.model.ImageInfo;
import com.bankmas.image_service.model.OpenverseResponse;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.util.UriComponentsBuilder;

import javax.imageio.ImageIO;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;

@Service
public class ImageService {
    private final DatasetManifest manifest;
    private final RestClient client;
    private final String openverseBaseUrl;

    @Autowired
    public ImageService(
        DatasetManifest manifest,
        @Value("${openverse.base-url:https://api.openverse.org/v1/images/}") String openverseBaseUrl
    ) {
        this(manifest, openverseBaseUrl, createClient());
    }

    ImageService(DatasetManifest manifest, String openverseBaseUrl, RestClient client) {
        this.manifest = manifest;
        this.openverseBaseUrl = openverseBaseUrl;
        this.client = client;
    }

    private static RestClient createClient() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5000);
        factory.setReadTimeout(30000);
        return RestClient.builder().requestFactory(factory).build();
    }

    public String getStatus() {
        return "Image service is running";
    }

    public OpenverseResponse search(String query, int limit) {
        String keyword = validate(query, limit);
        URI uri = UriComponentsBuilder.fromUriString(openverseBaseUrl)
            .queryParam("q", "{keyword}")
            .queryParam("page_size", limit)
            .encode()
            .buildAndExpand(keyword)
            .toUri();
        OpenverseResponse response = fetchWithRetry(uri, OpenverseResponse.class);
        if (response == null || response.results() == null) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Openverse returned an invalid search response");
        }
        return response;
    }

    public synchronized DownloadResult download(String query, int limit) {
        String keyword = validate(query, limit);
        List<ImageInfo> results = search(keyword, limit).results();
        int downloaded = 0;
        int failed = 0;
        int existing = 0;
        int added = 0;
        int present = 0;

        try {
            Files.createDirectories(manifest.downloadDirectory());
        } catch (IOException error) {
            throw new IllegalStateException("Cannot create downloads directory", error);
        }

        for (ImageInfo image : results) {
            Path imagePath = null;
            boolean savedNew = false;
            try {
                if (image == null || image.id() == null || image.id().isBlank()) {
                    throw new IOException("Openverse image has no ID");
                }
                imagePath = manifest.downloadDirectory().resolve(safeFilename(image.id()) + ".jpg");
                boolean reused = Files.isRegularFile(imagePath)
                    && isValidImage(Files.readAllBytes(imagePath));
                if (!reused) {
                    if (image.url() == null || image.url().isBlank()) {
                        throw new IOException("Openverse image has no URL");
                    }
                    byte[] bytes = fetchWithRetry(URI.create(image.url()), byte[].class);
                    if (!isValidImage(bytes)) {
                        throw new IOException("Download did not contain a valid image");
                    }
                    writeImage(imagePath, bytes);
                    savedNew = true;
                }
                if (manifest.recordSuccessfulDownload(image, keyword, imagePath, sha256(imagePath))) {
                    added++;
                } else {
                    present++;
                }
                if (reused) {
                    existing++;
                } else {
                    downloaded++;
                }
            } catch (RestClientException | IOException | IllegalArgumentException error) {
                failed++;
                if (savedNew) {
                    try {
                        Files.deleteIfExists(imagePath);
                    } catch (IOException cleanupError) {
                        error.addSuppressed(cleanupError);
                    }
                }
                System.err.println("Failed image " + (image == null ? "(unknown)" : image.id()) + ": " + error.getMessage());
            }
        }
        return new DownloadResult(keyword, limit, results.size(), downloaded, failed, existing, added, present);
    }

    private String validate(String query, int limit) {
        if (query == null || query.isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "query must not be empty");
        }
        if (limit < 1 || limit > 20) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "limit must be between 1 and 20");
        }
        return query.trim();
    }

    private boolean isValidImage(byte[] bytes) {
        if (bytes == null || bytes.length == 0) {
            return false;
        }
        try {
            return ImageIO.read(new ByteArrayInputStream(bytes)) != null;
        } catch (IOException error) {
            return false;
        }
    }

    private void writeImage(Path imagePath, byte[] bytes) throws IOException {
        Path temporary = Files.createTempFile(manifest.downloadDirectory(), "image-", ".tmp");
        try {
            Files.write(temporary, bytes);
            Files.move(temporary, imagePath, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(temporary);
        }
    }

    private String safeFilename(String imageId) {
        return imageId.replaceAll("[^A-Za-z0-9_-]", "_");
    }

    private String sha256(Path imagePath) throws IOException {
        try {
            return HexFormat.of().formatHex(
                MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(imagePath))
            );
        } catch (NoSuchAlgorithmException error) {
            throw new IllegalStateException("SHA-256 is unavailable", error);
        }
    }

    private <T> T fetchWithRetry(URI uri, Class<T> responseType) {
        for (int attempt = 1; attempt <= 3; attempt++) {
            try {
                return client.get().uri(uri).retrieve().body(responseType);
            } catch (RestClientResponseException error) {
                int status = error.getStatusCode().value();
                boolean retryable = status == 429 || status == 500 || status == 502 || status == 503 || status == 504;
                if (!retryable || attempt == 3) {
                    throw error;
                }
                long delay = calculateRetryDelay(attempt, error);
                if (delay > 30000) {
                    throw error;
                }
                waitBeforeRetry(delay);
            } catch (ResourceAccessException error) {
                if (attempt == 3) {
                    throw error;
                }
                waitBeforeRetry(1000L * (1L << (attempt - 1)));
            }
        }
        throw new IllegalStateException("Retry loop exhausted");
    }

    private void waitBeforeRetry(long delay) {
        try {
            Thread.sleep(delay);
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Download interrupted", error);
        }
    }

    private long calculateRetryDelay(int attempt, RestClientResponseException error) {
        long delay = 1000L * (1L << (attempt - 1));
        if (error.getResponseHeaders() != null) {
            String retryAfter = error.getResponseHeaders().getFirst("Retry-After");
            if (retryAfter != null) {
                try {
                    delay = Math.max(delay, Long.parseLong(retryAfter) * 1000);
                } catch (NumberFormatException ignored) {
                    // Use exponential backoff when Retry-After is not a number of seconds.
                }
            }
        }
        return delay;
    }
}
