import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
from src.config import *

def predict_single_image(img_path):
    """单张图片预测猫狗"""
    model = load_model(MODEL_PATH)
    img = image.load_img(img_path, target_size=IMAGE_SIZE)
    x = image.img_to_array(img) / 255.0
    x = np.expand_dims(x, axis=0)

    pred = model.predict(x, verbose=0)[0][0]
    label = "狗" if pred > 0.5 else "猫"
    conf = float(pred if pred > 0.5 else 1 - pred)

    print(f"\n🔍 预测结果：{label}，置信度：{conf:.4f}")
    return label, conf