package com.bankmas.image_service.service;

import com.bankmas.image_service.model.ImageInfo;
import com.bankmas.image_service.model.TagInfo;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

@Service
public class DatasetManifest {

    static final String HEADER = String.join(",",
        "openverse_id",
        "relative_image_path",
        "requested_collection_class",
        "title",
        "tags",
        "creator",
        "license",
        "source_url",
        "image_sha256"
    );

    private final Path downloadDirectory;
    private final Path manifestPath;
    private final Set<String> associationKeys = new HashSet<>();

    @Autowired
    public DatasetManifest(
        @Value("${dataset.download-directory:downloads}") String downloadDirectory
    ) throws IOException {
        this(Path.of(downloadDirectory));
    }

    DatasetManifest(Path downloadDirectory) throws IOException {
        this.downloadDirectory = downloadDirectory.toAbsolutePath().normalize();
        this.manifestPath = this.downloadDirectory.resolve("manifest.csv");
        loadExistingAssociations();
    }

    public Path downloadDirectory() {
        return downloadDirectory;
    }

    public synchronized boolean recordSuccessfulDownload(
        ImageInfo image,
        String requestedClass,
        Path imagePath,
        String imageSha256
    ) throws IOException {
        Path normalizedImagePath = imagePath.toAbsolutePath().normalize();
        if (!normalizedImagePath.getParent().equals(downloadDirectory)
            || !Files.isRegularFile(normalizedImagePath)
            || Files.size(normalizedImagePath) == 0) {
            throw new IOException(
                "Manifest entries require a non-empty image in " + downloadDirectory
            );
        }

        String key = associationKey(image.id(), requestedClass);
        if (associationKeys.contains(key)) {
            refreshHash(key, imageSha256);
            return false;
        }

        Files.createDirectories(downloadDirectory);
        boolean needsHeader = !Files.exists(manifestPath)
            || Files.size(manifestPath) == 0;

        try (BufferedWriter writer = Files.newBufferedWriter(
            manifestPath,
            StandardCharsets.UTF_8,
            StandardOpenOption.CREATE,
            StandardOpenOption.APPEND
        )) {
            if (needsHeader) {
                writer.write(HEADER);
                writer.newLine();
            }

            writer.write(toCsvRow(List.of(
                value(image.id()),
                value(normalizedImagePath.getFileName().toString()),
                value(requestedClass),
                value(image.title()),
                tagNames(image.tags()),
                value(image.creator()),
                value(image.license()),
                sourceUrl(image),
                value(imageSha256)
            )));
            writer.newLine();
        }

        associationKeys.add(key);
        return true;
    }

    private void loadExistingAssociations() throws IOException {
        if (!Files.isRegularFile(manifestPath)) {
            return;
        }

        List<String> lines = Files.readAllLines(manifestPath, StandardCharsets.UTF_8);
        for (int index = 1; index < lines.size(); index++) {
            List<String> columns = parseCsvLine(lines.get(index));
            if (columns.size() >= 3) {
                associationKeys.add(associationKey(columns.get(0), columns.get(2)));
            }
        }
    }

    private void refreshHash(String key, String imageSha256) throws IOException {
        List<String> lines = Files.readAllLines(manifestPath, StandardCharsets.UTF_8);
        boolean changed = false;
        for (int index = 1; index < lines.size(); index++) {
            List<String> columns = parseCsvLine(lines.get(index));
            if (columns.size() == 9
                && associationKey(columns.get(0), columns.get(2)).equals(key)
                && !columns.get(8).equals(imageSha256)) {
                columns.set(8, imageSha256);
                lines.set(index, toCsvRow(columns));
                changed = true;
            }
        }
        if (changed) {
            Path temporary = Files.createTempFile(downloadDirectory, "manifest-", ".tmp");
            try {
                Files.write(temporary, lines, StandardCharsets.UTF_8);
                Files.move(temporary, manifestPath, StandardCopyOption.REPLACE_EXISTING);
            } finally {
                Files.deleteIfExists(temporary);
            }
        }
    }

    private String associationKey(String imageId, String requestedClass) {
        return value(imageId).trim() + "\u0000"
            + value(requestedClass).trim().toLowerCase(Locale.ROOT);
    }

    private String sourceUrl(ImageInfo image) {
        if (image.foreignLandingUrl() != null && !image.foreignLandingUrl().isBlank()) {
            return image.foreignLandingUrl();
        }
        return value(image.url());
    }

    private String tagNames(List<TagInfo> tags) {
        if (tags == null) {
            return "";
        }

        return tags.stream()
            .filter(tag -> tag != null && tag.name() != null && !tag.name().isBlank())
            .map(TagInfo::name)
            .distinct()
            .sorted(String.CASE_INSENSITIVE_ORDER)
            .reduce((left, right) -> left + " | " + right)
            .orElse("");
    }

    private String toCsvRow(List<String> values) {
        return values.stream()
            .map(this::escapeCsv)
            .reduce((left, right) -> left + "," + right)
            .orElse("");
    }

    private String escapeCsv(String rawValue) {
        String sanitized = value(rawValue)
            .replace("\r", " ")
            .replace("\n", " ");
        if (sanitized.contains(",") || sanitized.contains("\"") || sanitized.contains(" ")) {
            return "\"" + sanitized.replace("\"", "\"\"") + "\"";
        }
        return sanitized;
    }

    private List<String> parseCsvLine(String line) {
        List<String> values = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        boolean quoted = false;

        for (int index = 0; index < line.length(); index++) {
            char character = line.charAt(index);
            if (character == '"') {
                if (quoted && index + 1 < line.length() && line.charAt(index + 1) == '"') {
                    current.append('"');
                    index++;
                } else {
                    quoted = !quoted;
                }
            } else if (character == ',' && !quoted) {
                values.add(current.toString());
                current.setLength(0);
            } else {
                current.append(character);
            }
        }
        values.add(current.toString());
        return values;
    }

    private String value(String value) {
        return value == null ? "" : value;
    }
}
