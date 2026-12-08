package com.bankmas.image_service.controller;

import com.bankmas.image_service.model.DownloadResult;
import com.bankmas.image_service.service.ImageService;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.server.ResponseStatusException;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ImageControllerTests {
    @Test
    void returnsStructuredJson() throws Exception {
        ImageService service = mock(ImageService.class);
        when(service.download("Golden retriever", 3)).thenReturn(
            new DownloadResult("Golden retriever", 3, 2, 1, 1, 0, 1, 0));
        MockMvc mvc = MockMvcBuilders.standaloneSetup(new ImageController(service)).build();
        mvc.perform(post("/images/download").param("query", "Golden retriever").param("limit", "3"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.requestedClass").value("Golden retriever"))
            .andExpect(jsonPath("$.downloaded").value(1))
            .andExpect(jsonPath("$.failed").value(1));
    }

    @Test
    void rejectsInvalidInputWithBadRequest() throws Exception {
        ImageService service = mock(ImageService.class);
        when(service.download(" ", 5)).thenThrow(
            new ResponseStatusException(HttpStatus.BAD_REQUEST, "query must not be empty"));
        MockMvc mvc = MockMvcBuilders.standaloneSetup(new ImageController(service)).build();
        mvc.perform(post("/images/download").param("query", " "))
            .andExpect(status().isBadRequest());
    }
}
