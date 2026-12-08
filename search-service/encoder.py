import torch
import torch.nn.functional as F
from transformers import CLIPModel, CLIPProcessor

MODEL_NAME = "openai/clip-vit-base-patch32"

def load_model():
    # Load CLIP model and processor
    # Return model and processor

    model = CLIPModel.from_pretrained(MODEL_NAME)
    processor = CLIPProcessor.from_pretrained(MODEL_NAME)

    model.eval()

    return model, processor

def encode_text(query, model, processor):
    # Preprocess text
    # Generate text embedding
    # Return text embedding

    text_inputs = processor(
    text=query,
    return_tensors="pt",
    padding=True,
    truncation=True
    )

    with torch.no_grad():
        text_features = model.get_text_features(**text_inputs)
        if not isinstance(text_features, torch.Tensor):
            text_features = text_features.pooler_output

    return text_features

def encode_images(images, model, processor):
    # Reuse your existing batch image encoding code
    # Return image features
    image_inputs = processor(
    images=images,
    return_tensors="pt"
    )

    with torch.no_grad():
        image_features = model.get_image_features(**image_inputs)
        if not isinstance(image_features, torch.Tensor):
            image_features = image_features.pooler_output

    return image_features