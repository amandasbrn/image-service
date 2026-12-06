package com.bankmas.image_service.service;

import org.springframework.stereotype.Service;

@Service
public class ImageService {

    public String getStatus() {
        return "Image service is running";
    }
}