import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

from src.evaluate import split_local_dataset, download_one_random_image, download_batch_online_images, get_random_test_image, evaluate_test_set
from src.predict import predict_single_image
from src.data_loader import get_data_generators
from src.train import train_model

def show_menu():
    print("\n" + "="*50)
    print("      🐱🐶 CNN猫狗图像分类系统 - 主菜单")
    print("="*50)
    print("1. 划分本地数据集")
    print("2. 训练CNN模型")
    print("3. 模型测试集评估")
    print("4. 随机本地图片预测")
    print("5. 网络下载随机猫狗图并预测")
    print("6. 批量下载网络猫狗图")
    print("0. 退出系统")
    print("="*50)

if __name__ == "__main__":
    while True:
        show_menu()
        choice = input("请输入功能序号(0-6)：")

        if choice == "1":
            split_local_dataset()
        elif choice == "2":
            train_model()
        elif choice == "3":
            _, _, test_gen = get_data_generators()
            evaluate_test_set(test_gen)
        elif choice == "4":
            img_path = get_random_test_image()
            predict_single_image(img_path)
        elif choice == "5":
            img_path, _, _ = download_one_random_image()
            predict_single_image(img_path)
        elif choice == "6":
            num = int(input("请输入下载图片数量："))
            download_batch_online_images(total=num)
        elif choice == "0":
            print("👋 系统退出，感谢使用！")
            break
        else:
            print("❌ 输入错误，请重新选择！")