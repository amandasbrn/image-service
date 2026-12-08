package com.bankmas.image_service.service;

import com.bankmas.image_service.model.DownloadResult;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.http.HttpStatus;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.*;

class ImageServiceTests {
    @TempDir Path directory;

    @Test
    void downloadsValidImageAndCountsInvalidBodyIndividually() throws Exception {
        AtomicReference<String> query = new AtomicReference<>();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/images/", exchange -> {
            query.set(exchange.getRequestURI().getRawQuery());
            String base = "http://127.0.0.1:" + server.getAddress().getPort();
            respond(exchange, 200, ("{\"results\":["
                + "{\"id\":\"good\",\"url\":\"" + base + "/good\"},"
                + "{\"id\":\"bad\",\"url\":\"" + base + "/bad\"}]}"
            ).getBytes(StandardCharsets.UTF_8), "application/json");
        });
        server.createContext("/good", exchange -> respond(exchange, 200, png(), "image/png"));
        server.createContext("/bad", exchange -> respond(exchange, 200, "not an image".getBytes(StandardCharsets.UTF_8), "text/plain"));
        server.start();
        try {
            ImageService service = service(server);
            DownloadResult first = service.download("Golden retriever", 2);
            assertEquals("q=Golden%20retriever&page_size=2", query.get());
            assertEquals(1, first.downloaded());
            assertEquals(1, first.failed());
            assertEquals(0, first.existing());
            assertEquals(1, first.associationsAdded());
            assertTrue(Files.isRegularFile(directory.resolve("good.jpg")));
            assertFalse(Files.exists(directory.resolve("bad.jpg")));
            assertEquals(2, Files.readAllLines(directory.resolve("manifest.csv")).size());

            DownloadResult second = service.download("Cat", 2);
            assertEquals("q=Cat&page_size=2", query.get());
            assertEquals(1, second.existing());
            assertEquals(0, second.downloaded());
            assertEquals(1, second.failed());
        } finally {
            server.stop(0);
        }
    }

    @Test
    void encodesSpecialCharactersAndRejectsInvalidInput() throws Exception {
        AtomicReference<String> query = new AtomicReference<>();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/images/", exchange -> {
            query.set(exchange.getRequestURI().getRawQuery());
            respond(exchange, 200, "{\"results\":[]}".getBytes(StandardCharsets.UTF_8), "application/json");
        });
        server.start();
        try {
            ImageService service = service(server);
            assertEquals(0, service.download("C++ & cats", 1).resultsFound());
            assertEquals("q=C%2B%2B%20%26%20cats&page_size=1", query.get());
            service.download("50% #1 / dog", 1);
            assertEquals("q=50%25%20%231%20%2F%20dog&page_size=1", query.get());
            ResponseStatusException empty = assertThrows(ResponseStatusException.class,
                () -> service.download("  ", 1));
            assertEquals(HttpStatus.BAD_REQUEST, empty.getStatusCode());
            assertTrue(empty.getReason().contains("query"));
            ResponseStatusException limit = assertThrows(ResponseStatusException.class,
                () -> service.download("Cat", 21));
            assertEquals(HttpStatus.BAD_REQUEST, limit.getStatusCode());
            assertTrue(limit.getReason().contains("limit"));
        } finally {
            server.stop(0);
        }
    }

    private ImageService service(HttpServer server) throws IOException {
        return new ImageService(new DatasetManifest(directory),
            "http://127.0.0.1:" + server.getAddress().getPort() + "/images/",
            RestClient.create());
    }

    private static byte[] png() throws IOException {
        BufferedImage image = new BufferedImage(2, 2, BufferedImage.TYPE_INT_RGB);
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        ImageIO.write(image, "png", output);
        return output.toByteArray();
    }

    private static void respond(com.sun.net.httpserver.HttpExchange exchange, int status, byte[] bytes, String type) throws IOException {
        exchange.getResponseHeaders().set("Content-Type", type);
        exchange.sendResponseHeaders(status, bytes.length);
        exchange.getResponseBody().write(bytes);
        exchange.close();
    }
}
