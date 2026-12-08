package com.bankmas.image_service.service;

import com.bankmas.image_service.model.ImageInfo;
import com.bankmas.image_service.model.TagInfo;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DatasetManifestTests {

    @TempDir
    Path tempDirectory;

    @Test
    void preventsDuplicateAssociationsButAllowsMultipleClasses() throws IOException {
        Path imagePath = tempDirectory.resolve("image-1.jpg");
        Files.write(imagePath, new byte[] {1, 2, 3});
        DatasetManifest manifest = new DatasetManifest(tempDirectory);
        ImageInfo image = image("image-1");

        assertTrue(manifest.recordSuccessfulDownload(
            image, "Elephant", imagePath, "abc123"
        ));
        assertFalse(manifest.recordSuccessfulDownload(
            image, "elephant", imagePath, "abc123"
        ));
        assertTrue(manifest.recordSuccessfulDownload(
            image, "Cat", imagePath, "abc123"
        ));

        List<String> lines = Files.readAllLines(tempDirectory.resolve("manifest.csv"));
        assertEquals(3, lines.size());
        assertTrue(lines.get(1).contains("\"A title, with a comma\""));

        DatasetManifest reloadedManifest = new DatasetManifest(tempDirectory);
        assertFalse(reloadedManifest.recordSuccessfulDownload(
            image, "Elephant", imagePath, "abc123"
        ));

        assertFalse(reloadedManifest.recordSuccessfulDownload(
            image, "Elephant", imagePath, "new-hash"
        ));
        List<String> updated = Files.readAllLines(tempDirectory.resolve("manifest.csv"));
        assertEquals(3, updated.size());
        assertTrue(updated.get(1).endsWith(",new-hash"));
    }

    @Test
    void refusesToRecordMissingOrEmptyFiles() throws IOException {
        DatasetManifest manifest = new DatasetManifest(tempDirectory);
        Path missing = tempDirectory.resolve("missing.jpg");
        Path empty = tempDirectory.resolve("empty.jpg");
        Files.createFile(empty);

        assertThrows(IOException.class, () -> manifest.recordSuccessfulDownload(
            image("missing"), "Cat", missing, "abc123"
        ));
        assertThrows(IOException.class, () -> manifest.recordSuccessfulDownload(
            image("empty"), "Cat", empty, "abc123"
        ));
        assertFalse(Files.exists(tempDirectory.resolve("manifest.csv")));
    }

    private ImageInfo image(String id) {
        return new ImageInfo(
            id,
            "https://example.test/image.jpg",
            "A title, with a comma",
            List.of(new TagInfo("animal"), new TagInfo("wildlife")),
            "Example Creator",
            "by",
            "https://example.test/source",
            640,
            480
        );
    }
}
