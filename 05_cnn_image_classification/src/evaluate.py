import os
import random
import requests
from PIL import Image
from io import BytesIO
from tensorflow.keras.models import load_model
from src.config import *

# ====================== 网络下载：单张随机猫狗图 ======================
def download_one_random_image(save_dir="./online_download", cat_id=0, dog_id=0):
    os.makedirs(save_dir, exist_ok=True)
    print("\n🌍 从网络下载随机猫狗图片...")

    is_cat = random.choice([True, False])
    url = RANDOM_CAT_URL if is_cat else RANDOM_DOG_URL

    try:
        resp = requests.get(url, timeout=10)
        img = Image.open(BytesIO(resp.content)).convert("RGB")
        img = img.resize(IMAGE_SIZE)

        if is_cat:
            filename = f"cat.{cat_id}.jpg"
            cat_id += 1
        else:
            filename = f"dog.{dog_id}.jpg"
            dog_id += 1

        save_path = os.path.join(save_dir, filename)
        img.save(save_path)
        print(f"✅ 已保存：{save_path}")
        return save_path, cat_id, dog_id

    except Exception as e:
        print(f"❌ 下载失败，重试... {e}")
        return download_one_random_image(save_dir, cat_id, dog_id)

# ====================== 网络下载：批量下载 ======================
def download_batch_online_images(total=100, save_dir="./online_download"):
    os.makedirs(save_dir, exist_ok=True)
    print(f"🌍 批量下载 {total} 张随机猫狗图 → 按 label.id.jpg 命名")

    cat_id = 0
    dog_id = 0

    for _ in range(total):
        is_cat = random.choice([True, False])
        url = RANDOM_CAT_URL if is_cat else RANDOM_DOG_URL

        try:
            resp = requests.get(url, timeout=8)
            img = Image.open(BytesIO(resp.content)).convert("RGB")
            img = img.resize(IMAGE_SIZE)

            if is_cat:
                filename = f"cat.{cat_id}.jpg"
                cat_id += 1
            else:
                filename = f"dog.{dog_id}.jpg"
                dog_id += 1

            save_path = os.path.join(save_dir, filename)
            img.save(save_path)
        except:
            continue

    print(f"\n✅ 批量下载完成！共 {cat_id} 猫 {dog_id} 狗")
    print(f"📂 保存路径：{save_dir}")

# ====================== 本地数据集划分（适配 train_set） ======================
def split_local_dataset():
    print("\n📂 从本地 training_set 划分数据集...")

    # 这是你真实的路径！！！
    cat_dir = "./dataset/training_set/training_set/cats"
    dog_dir = "./dataset/training_set/training_set/dogs"

    # 读取图片
    cat_files = [f for f in os.listdir(cat_dir) if f.endswith(".jpg")]
    dog_files = [f for f in os.listdir(dog_dir) if f.endswith(".jpg")]

    print(f"找到：猫 {len(cat_files)} 张，狗 {len(dog_files)} 张")

    use_num = min(len(cat_files), len(dog_files), 750)
    if use_num < 1:
        print("❌ 没有找到足够的猫狗图片！")
        return

    selected_cats = cat_files[:use_num]
    selected_dogs = dog_files[:use_num]

    train_num = 500
    val_num = 250
    test_num = 250

    # 移动猫
    for f in selected_cats[:train_num]:
        os.rename(os.path.join(cat_dir, f), os.path.join(TRAIN_CAT, f))
    for f in selected_cats[train_num:train_num+val_num]:
        os.rename(os.path.join(cat_dir, f), os.path.join(VAL_CAT, f))
    for f in selected_cats[train_num+val_num:]:
        os.rename(os.path.join(cat_dir, f), os.path.join(TEST_CAT, f))

    # 移动狗
    for f in selected_dogs[:train_num]:
        os.rename(os.path.join(dog_dir, f), os.path.join(TRAIN_DOG, f))
    for f in selected_dogs[train_num:train_num+val_num]:
        os.rename(os.path.join(dog_dir, f), os.path.join(VAL_DOG, f))
    for f in selected_dogs[train_num+val_num:]:
        os.rename(os.path.join(dog_dir, f), os.path.join(TEST_DOG, f))

    print("✅ 数据集划分完成！")

# ====================== 随机取一张测试集图片 ======================
def get_random_test_image():
    all_cat = os.listdir(TEST_CAT)
    all_dog = os.listdir(TEST_DOG)
    if random.random() > 0.5:
        return os.path.join(TEST_CAT, random.choice(all_cat))
    else:
        return os.path.join(TEST_DOG, random.choice(all_dog))

# ====================== 模型评估 ======================
def evaluate_test_set(test_generator):
    model = load_model(MODEL_PATH)
    loss, acc = model.evaluate(test_generator)
    print(f"\n📊 测试集准确率：{acc:.4f}")
    return loss, acc